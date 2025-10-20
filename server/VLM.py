# 视频内容识别模型，使用Video-LLaMA3模型构建，占18~24GB显存
import logging
from contextlib import asynccontextmanager
import asyncio
from asyncio import Queue
import math

from fastapi import FastAPI
from pydantic import BaseModel
import ffmpeg
import torch
from transformers import AutoModelForCausalLM, AutoProcessor

from .utils import http_response


load_completed = asyncio.Event()
logger = logging.getLogger(__name__)
MODEL_PATH = "DAMO-NLP-SG/VideoLLaMA3-7B"
SYSTEM_PROMPT = "你是一个视频总结AI，在回答用户的问题时，要尽可能详尽地总结视频内容，主要分析画面中的人物、动作、关系、情绪等。"
QUESTION = "这个视频的画面呈现了什么内容？按照系统提示词的要求回答。"
FPS = 1


async def queue_worker():
    while True:
        _, path, future = await app.state.task_queue.get()
        try:
            result = infer(path)
            future.set_result(http_response(200, result))
        except Exception as e:
            future.set_result(http_response(-1, e))
        finally:
            app.state.task_queue.task_done()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting VLM...")
    task_queue = Queue()
    worker_task = asyncio.create_task(queue_worker())
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        trust_remote_code=True,
        device_map="auto",
        dtype=torch.bfloat16,
        attn_implementation="flash_attention_2",
    )
    processor = AutoProcessor.from_pretrained(MODEL_PATH, trust_remote_code=True)
    app.state.task_queue = task_queue
    app.state.worker_task = worker_task
    app.state.model = model
    app.state.processor = processor
    logger.info("VLM is ready.")
    load_completed.set()
    yield
    worker_task.cancel()
    del model
    del processor
    torch.cuda.empty_cache()


app = FastAPI(title="VideoLLaMA3 VLM Service", lifespan=lifespan)


@torch.inference_mode()
def infer(path: str):
    model = app.state.model
    processor = app.state.processor
    probe = ffmpeg.probe(path)
    duration: int = math.floor(float(probe["format"]["duration"]))
    conversation = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "video",
                    "video": {
                        "video_path": path,
                        "fps": FPS,
                        "max_frames": FPS * duration,
                    },
                },
                {"type": "text", "text": QUESTION},
            ],
        },
    ]
    inputs = processor(
        conversation=conversation,
        add_system_prompt=True,
        add_generation_prompt=True,
        return_tensors="pt",
    )
    inputs = {
        k: v.cuda() if isinstance(v, torch.Tensor) else v for k, v in inputs.items()
    }
    if "pixel_values" in inputs:
        inputs["pixel_values"] = inputs["pixel_values"].to(torch.bfloat16)
    output_ids = model.generate(**inputs, max_new_tokens=1024)
    response: str = processor.batch_decode(output_ids, skip_special_tokens=True)[0].strip()
    response = response.replace('\\\\n', '\\n')
    return {"description": response}

class VLMRequest(BaseModel):
    path: str

@app.post("/infer")
async def infer_endpoint(request: VLMRequest):
    path = request.path
    task_id = id(path)
    future = asyncio.get_event_loop().create_future()
    await app.state.task_queue.put((task_id, path, future))
    result = await future
    return result


# Video conversation
# conversation = [
#     {"role": "system", "content": "你是一个视频总结AI，在回答用户的问题时，语气尽可能模仿人类，回答的语言应当与用户提问的语言一致。"},
#     {
#         "role": "user",
#         "content": [
#             {"type": "video", "video": {"video_path": "/mnt/hdd/data/Others/genshin example.mp4", "fps": 10, "max_frames": 1140}},
#             {"type": "text", "text": "这个视频的画面呈现了哪些内容？"},
#         ]
#     },
# ]
# print(infer(conversation))

# # Image conversation
# conversation = [
#     {
#         "role": "user",
#         "content": [
#             {"type": "image", "image": {"image_path": "./assets/sora.png"}},
#             {"type": "text", "text": "Please describe the model?"},
#         ]
#     }
# ]
# print(infer(conversation))

# # Mixed conversation
# conversation = [
#     {
#         "role": "user",
#         "content": [
#             {"type": "video", "video": {"video_path": "./assets/cat_and_chicken.mp4", "fps": 1, "max_frames": 180}},
#             {"type": "text", "text": "What is the relationship between the video and the following image?"},
#             {"type": "image", "image": {"image_path": "./assets/sora.png"}},
#         ]
#     }
# ]
# print(infer(conversation))

# # Plain text conversation
# conversation = [
#     {
#         "role": "user",
#         "content": "What is the color of bananas?",
#     }
# ]
# print(infer(conversation))
