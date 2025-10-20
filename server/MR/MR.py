# 音乐识别服务，调用网易云音乐API识别音乐，返回匹配结果
import logging
from contextlib import asynccontextmanager
import asyncio
from asyncio import Queue
from collections import defaultdict

from fastapi import FastAPI
from pydantic import BaseModel
import ffmpeg
import numpy as np
from numpy.typing import NDArray
from pyncm.apis.track import GetMatchTrackByFP
import requests

from ..utils import format_time, PORT_MAPPING, http_response


load_completed = asyncio.Event()
logger = logging.getLogger(__name__)
SAMPLE_RATE = 8000
DURATION = 6
SAMPLE_COUNT = SAMPLE_RATE * DURATION
afp_port = PORT_MAPPING["afp"]


async def queue_worker():
    while True:
        _, path, future = await app.state.task_queue.get()
        try:
            result = await infer(path)
            future.set_result(http_response(200, result))
        except Exception as e:
            future.set_result(http_response(-1, e))
        finally:
            app.state.task_queue.task_done()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting MR...")
    task_queue = Queue()
    worker_task = asyncio.create_task(queue_worker())
    app.state.task_queue = task_queue
    app.state.worker_task = worker_task
    logger.info("MR is ready.")
    load_completed.set()
    yield
    worker_task.cancel()


app = FastAPI(title="Netease-Cloud-Music MR Service", lifespan=lifespan)


async def infer(path: str):
    def decode_and_segment(path: str):
        """读取音频，降采样至8kHz，单通道，然后分割成5s的段
        Args:
            path (str): 音频文件路径

        Raises:
            RuntimeError: ffmpeg解码错误

        Returns:
            segments: list[np.ndarray]
        """
        process = (
            ffmpeg.input(path)
            .output(
                "pipe:",
                format="f32le",
                acodec="pcm_f32le",
                ac=1,
                ar=SAMPLE_RATE,
            )
            .run_async(pipe_stdout=True, pipe_stderr=True)
        )
        out, err = process.communicate()
        if process.returncode != 0:
            raise RuntimeError(f"ffmpeg error: {err.decode('utf-8')}")
        audio = np.frombuffer(out, np.float32)
        total_segments = len(audio) // SAMPLE_COUNT
        if total_segments == 0:
            return []
        segments = np.split(audio[: total_segments * SAMPLE_COUNT], total_segments)
        return segments

    def generate_fps(segments: list[NDArray]) -> str:
        """生成指纹"""
        payload = {"samples": [s.tolist() for s in segments]}
        resp = requests.post(
            f"http://localhost:{afp_port}/generate_fp", json=payload, timeout=60
        )
        resp.raise_for_status()
        return resp.json()["data"]

    def merge_results(_afp_results: list[dict]):
        """将识别结果合并"""
        if not _afp_results:
            return []
        tuples = []
        for result in _afp_results:
            try:
                info = result["data"]["result"][0]
                song_id: int = info["song"]["id"]
                song_name: str = info["song"]["name"]
                song_artists: str = ";".join(
                    [item["name"] for item in info["song"]["artists"]]
                )
                song_album: str = info["song"]["album"]["name"]
                tuples.append((song_id, song_name, song_artists, song_album))
            except Exception:
                continue
        id_map = {id_: (name, artists, album) for id_, name, artists, album in tuples}
        song_ids: dict[int, list[int]] = defaultdict(list)
        for idx, t in enumerate(tuples):
            song_id = t[0]
            song_ids[song_id].append(idx)
        # merge result: [(id, name, artists, album, time)]
        merged_result: list[tuple[int, str, str, str, str]] = []
        for song_id, indices in song_ids.items():
            indices = sorted(indices)
            ranges = []
            start = indices[0]
            end = start
            for idx in indices[1:]:
                if idx == end + 1:
                    end = idx
                else:
                    ranges.append((start, end))
                    start = end = idx
            ranges.append((start, end))
            ranges_str = []
            for start, end in ranges:
                start_time = format_time(start * DURATION)
                end_time = format_time((end + 1) * DURATION)
                ranges_str.append(f"{start_time} -> {end_time}")
            merged_result.append(
                (
                    song_id,
                    id_map[song_id][0],
                    id_map[song_id][1],
                    id_map[song_id][2],
                    ";".join(ranges_str),
                )
            )
        return merged_result

    segments = decode_and_segment(path)
    fingerprints = generate_fps(segments)
    print(f"Generated {len(fingerprints)} fingerprints")
    afp_results = [GetMatchTrackByFP(fp, DURATION) for fp in fingerprints]
    merged_results = merge_results(afp_results)
    return merged_results

class MRRequest(BaseModel):
    path: str

@app.post("/infer")
async def infer_endpoint(request: MRRequest):
    path = request.path
    task_id = id(path)
    future = asyncio.get_event_loop().create_future()
    await app.state.task_queue.put((task_id, path, future))
    result = await future
    return result
