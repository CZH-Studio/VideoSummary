# 大语言模型，使用Qwen3-30B-A3B-Instruct-2507模型构建
import logging
from contextlib import asynccontextmanager
import asyncio
from asyncio import Queue
from typing import Any, Callable
import json

from fastapi import FastAPI
from pydantic import BaseModel
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

from .utils import http_response


load_completed = asyncio.Event()
logger = logging.getLogger("uvicorn.error")
MODEL_PATH = "Qwen/Qwen3-30B-A3B-Instruct-2507"
PROMPT_CORRECT = """
你是一名文字修正助手。我将给你一段按照时间顺序的语音转文字结果，你需要更正其中出现的错误。
用户的输入以Json格式给出，每一句话的格式为: [起始时间（秒）, 终止时间（秒）, 句子内容]
例如: [0.0, 5.0, '敬爱的老师，亲爱的同学们，大家上午好！']
注意，在用户的输入中可能存在人为导致的发音错误，或者模型识别问题导致的错误，你需要根据上下文语境自动判断某些词汇是否存在问题。
例如：很多人习惯把“发酵”发音成“发笑”，对于这类词汇需要使用其正确形式。
你需要做的工作是：
保持时间不变，更正这些词汇以及标点符号，并按照Json格式返回输出结果。
例如：
输入：[[0.0, 5.0, '敬爱的老师，亲爱的同学们，大家上午好！'], [5.0, 10.0, '面团发笑之后就可以准备烤面包了。']]
输出：[[0.0, 5.0, '敬爱的老师，亲爱的同学们，大家上午好！'], [5.0, 10.0, '面团发酵之后就可以准备烤面包了。']]
"""
PROMPT_IS_LOGICAL = """
你是一名逻辑判断助手。我将给你一段按照时间顺序的语音转文字结果，你需要判断该段文本是否逻辑连贯。
用户的输入以Json格式给出，每一句话的格式为: [起始时间（秒）, 终止时间（秒）, 句子内容]
例如: [0.0, 5.0, '敬爱的老师，亲爱的同学们，大家上午好！']
你需要做的工作是：
判断文本是否逻辑连贯，这里要求的“逻辑连贯”限制比较宽松，符合人类正常语言即可。做这项工作的目的是排除一些从语音识别到的不合理的文本。
输出：字符串true或false，表示文本是否逻辑连贯。
"""
PROMPT_SUMMARY = """
你是一名文字总结助手。我将给你一段按照时间顺序的语音转文字结果，你需要对其进行总结。
用户的输入以Json格式给出，每一句话的格式为: [起始时间（秒）, 终止时间（秒）, 句子内容]
例如: [0.0, 5.0, '敬爱的老师，亲爱的同学们，大家上午好！']
你需要做的工作是：
1. 按照时间顺序总结文本，严格使用markdown语法书写，大纲级别至多3级，在总结时要详细，但不能过于繁琐；
2. 存在某些要点时，给出其时刻，取该段文本开始的时间即可
这里对于“要点”的定义是：最低级别大纲开始的时刻，或者讲述的文本中出现某些解释性词汇，比如某个名字的定义，或者提出某些观点；
3. 总结文本的关键词
4. 按照下面规定的Json格式返回输出结果，总结部分放在summary字段，要点放在key_points字段，关键词放在key_words字段。
输出格式：
{
    "summary": "...",
    "key_points": [
        1.0,
        10.0,
        ...
    ],
    "key_words": [
        "关键词1",
        "关键词2",
        ...
    ]
}
"""


async def queue_worker():
    while True:
        _, param, content, future = await app.state.task_queue.get()
        try:
            func: Callable[[Any], Any] | None = MAPPING.get(param, None)
            if not func:
                raise ValueError(f"Invalid param: {param}")
            result = func(content)
            future.set_result(http_response(200, result))
        except Exception as e:
            future.set_result(http_response(-1, e))
        finally:
            app.state.task_queue.task_done()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting LLM...")
    task_queue = Queue()
    worker_task = asyncio.create_task(queue_worker())
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        device_map="auto",
        dtype="auto",
        attn_implementation="flash_attention_2",
    )
    app.state.task_queue = task_queue
    app.state.worker_task = worker_task
    app.state.tokenizer = tokenizer
    app.state.model = model
    logger.info("LLM is ready.")
    load_completed.set()
    yield
    worker_task.cancel()
    del model
    del tokenizer
    torch.cuda.empty_cache()


app = FastAPI(
    title="Qwen3-30B-A3B-Instruct-2507 Language Model Service", lifespan=lifespan
)


@torch.inference_mode()
def generate(prompt: str, text: str) -> str:
    model = app.state.model
    tokenizer = app.state.tokenizer
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": text},
    ]
    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)
    outputs = model.generate(**inputs, max_new_tokens=4096)
    decoded: str = tokenizer.decode(outputs[0][inputs["input_ids"].shape[-1] :])
    decoded = decoded.replace("<|im_end|>", "")
    # logger.info(f"generate result: {decoded}")
    return decoded


def correct(asr_segments: list) -> list:
    logger.info("start correct")
    text = json.dumps(asr_segments, ensure_ascii=False)
    result = generate(PROMPT_CORRECT, text)
    if result.startswith("```json") and result.endswith("```"):
        result = result[7:-3].strip()
    return json.loads(result)


def is_logical(asr_segments: list) -> bool:
    logger.info("start is_logical")
    text = json.dumps(asr_segments, ensure_ascii=False)
    result = generate(PROMPT_IS_LOGICAL, text)
    return result.strip().lower() == "true"


def summary(asr_segments: list) -> dict:
    logger.info("start summary")
    text = json.dumps(asr_segments, ensure_ascii=False)
    result = generate(PROMPT_SUMMARY, text)
    if result.startswith("```json") and result.endswith("```"):
        result = result[7:-3].strip()
    return json.loads(result)


MAPPING: dict[str, Callable[[Any], Any]] = {
    "correct": correct,
    "summary": summary,
    "isLogical": is_logical,
}

class LLMRequest(BaseModel):
    content: Any

@app.post("/{param:path}")
async def infer(param: str, request: LLMRequest):
    content = request.content
    if not content:
        return http_response(-1, "发送的内容为空。")
    task_id = id(content)
    future = asyncio.get_event_loop().create_future()
    await app.state.task_queue.put((task_id, param, content, future))
    result = await future
    return result
