# 语音转文字系统，基于Faster-Whisper构建，占用显存约5GB
import logging
from contextlib import asynccontextmanager
import asyncio
from asyncio import Queue

from fastapi import FastAPI
from pydantic import BaseModel
import torch
from faster_whisper import WhisperModel

from .utils import http_response


load_completed = asyncio.Event()
logger = logging.getLogger(__name__)
MODEL_PATH = "large-v3"


async def queue_worker():
    while True:
        _, path, future = await app.state.task_queue.get()
        path: str
        future: asyncio.Future
        try:
            result = infer(path)
            future.set_result(http_response(200, result))
        except Exception as e:
            future.set_result(http_response(-1, e))
        finally:
            app.state.task_queue.task_done()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting ASR...")
    task_queue = Queue()
    worker_task = asyncio.create_task(queue_worker())
    model = WhisperModel(MODEL_PATH, compute_type="float16")
    app.state.task_queue = task_queue
    app.state.worker_task = worker_task
    app.state.model = model
    logger.info("ASR is ready.")
    load_completed.set()
    yield
    worker_task.cancel()
    del model
    torch.cuda.empty_cache()


app = FastAPI(title="Faster-Whisper ASR Service", lifespan=lifespan)


def infer(path: str):
    model = app.state.model
    segments, info = model.transcribe(path, beam_size=5, vad_filter=True)
    result = []
    for s in segments:
        result.append((s.start, s.end, s.text))
    # segment.start, segment.end, segment.text
    return {
        "language": info.language,
        "probablity": info.language_probability,
        "result": result,
    }

class ASRRequest(BaseModel):
    path: str

@app.post("/infer")
async def infer_endpoint(request: ASRRequest):
    path = request.path
    task_id = id(path)
    future = asyncio.get_event_loop().create_future()
    await app.state.task_queue.put((task_id, path, future))
    result = await future
    return result
