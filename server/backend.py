import logging
from contextlib import asynccontextmanager
import asyncio
from pathlib import Path
from typing import Any, Literal
import shutil
import json
import base64
import aiofiles

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import ffmpeg
import httpx

from .utils import PORT_MAPPING, http_response


load_completed = asyncio.Event()
logger = logging.getLogger('uvicorn.error')
UPLOAD_DIR = Path("/mnt/hdd/data/Others/VideoSummary/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_FILE = "video.{ext}"
AUDIO_FILE = "audio.mp3"
COVER_FILE = "cover.jpg"
ASR_FILE = "asr.json"
SUMMARY_FILE = "summary.json"
MR_FILE = "mr.json"
VLM_FILE = "vlm.json"
TIMEOUT = httpx.Timeout(
    connect=5.0,
    read=600.0,
    write=60.0,
    pool=10.0
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting backend...")
    logger.info("backend is ready.")
    load_completed.set()
    yield


app = FastAPI(title="Server backend", lifespan=lifespan)
origins = [
    "http://localhost:9000"
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def find_file(folder_dir: Path, pattern: str) -> Path | None:
    """根据给定的文件模式，在指定路径下寻找文件是否存在，若存在则返回文件路径，不存在返回None

    Args:
        folder_dir (Path): 文件夹
        pattern (str): 文件名模式

    Returns:
        _type_: Path | None
    """
    return next(folder_dir.glob(f"{pattern.split('.')[0]}*"), None)

async def ws_update(ws: WebSocket | None, result: str) -> None:
    """websocket发送更新状态消息

    Args:
        ws (WebSocket | None): websocket
        result (str): 发送的消息
    """
    if ws is not None:
        await ws.send_json(http_response(200, {"done": False, "result": result}))
        
async def ws_done(ws: WebSocket | None, code: int, result: Any) -> None:
    """websocket发送结束消息，该函数只能由路由函数调用

    Args:
        ws (WebSocket | None): websocket
        code (int): 状态码
        result (Any): 结果
    """
    if ws is not None:
        await ws.send_json(http_response(code, {"done": True, "result": result}))
        await ws.close()


@app.get("/ls")
async def ls_endpoint():
    results = []
    for folder_dir in UPLOAD_DIR.iterdir():
        if folder_dir.is_dir():
            cover_path = folder_dir / COVER_FILE
            if cover_path.exists():
                with open(cover_path, "rb") as f:
                    cover_data = base64.b64encode(f.read()).decode("utf-8")
                results.append({"name": folder_dir.name, "cover": cover_data})
    return http_response(200, results)

class BackendPostRequest(BaseModel):
    name: str

@app.post("/delete")
async def delete_endpoint(request: BackendPostRequest):
    name = request.name
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return http_response(-1, f"视频 {name} 不存在。")
    shutil.rmtree(folder_dir)
    return http_response(200, True)

@app.post("/info")
async def info_endpoint(request: BackendPostRequest):
    name = request.name
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return http_response(-1, f"视频 {name} 不存在。")
    video = True if find_file(folder_dir, VIDEO_FILE) else False
    audio = True if find_file(folder_dir, AUDIO_FILE) else False
    if cover_file := find_file(folder_dir, COVER_FILE):
        with open(cover_file, "rb") as f:
            cover = base64.b64encode(f.read()).decode("utf-8")
    else:
        cover = None
    if asr_file := find_file(folder_dir, ASR_FILE):
        with open(asr_file, "r", encoding="utf-8") as f:
            asr = json.load(f)
    else:
        asr = None
    if summary_file := find_file(folder_dir, SUMMARY_FILE):
        with open(summary_file, "r", encoding="utf-8") as f:
            summary = json.load(f)
    else:
        summary = None
    if mr_file := find_file(folder_dir, MR_FILE):
        with open(mr_file, "r", encoding="utf-8") as f:
            mr = json.load(f)
    else:
        mr = None
    if vlm_file := find_file(folder_dir, VLM_FILE):
        with open(vlm_file, "r", encoding="utf-8") as f:
            vlm = json.load(f)
    else:
        vlm = None
    return http_response(
        200, 
        {
            "video": video,
            "audio": audio,
            "cover": cover,
            "asr": asr,
            "summary": summary,
            "mr": mr,
            "vlm": vlm,
        }
    )


async def step_extract_audio(ws: WebSocket | None, name: str, force: bool = False) -> Literal[True] | Exception:
    await ws_update(ws, "正在提取音频...")
    await asyncio.sleep(0)
    # 判断路径是否存在
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 读取视频文件
    video_path = find_file(folder_dir, VIDEO_FILE)
    if not video_path:
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 运行ffmpeg提取音频
    audio_path = folder_dir / AUDIO_FILE
    if audio_path.exists() and not force:
        return True
    try:
        (
            ffmpeg.input(str(video_path))
            .output(str(audio_path), acodec="libmp3lame", audio_bitrate='192k', vn=None)
            .overwrite_output()
            .run()
        )
    except Exception as e:
        return e
    return True

async def step_extract_cover(ws: WebSocket | None, name: str, force: bool = False) -> Literal[True] | Exception:
    await ws_update(ws, "正在提取封面...")
    await asyncio.sleep(0)
    # 判断路径是否存在
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 读取视频文件
    video_path = find_file(folder_dir, VIDEO_FILE)
    if not video_path:
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 运行ffmpeg提取视频封面
    cover_path = folder_dir / COVER_FILE
    if cover_path.exists() and not force:
        return True
    try:
        (
            ffmpeg.input(str(video_path), ss=1)
            .output(str(cover_path), vframes=1)
            .run(overwrite_output=True)
        )
    except Exception as e:
        return e
    return True

async def step_asr(ws: WebSocket | None, name: str, force: bool = False) -> list | Exception:
    await ws_update(ws, "正在进行语音识别...")
    await asyncio.sleep(0)
    # 判断路径是否存在
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 读取文件
    asr_path = folder_dir / ASR_FILE
    if asr_path.exists() and not force:
        # 如果存在且不强制更新，则直接返回文本内容
        asr_data: list = json.load(open(asr_path, "r", encoding="utf-8"))
    else:
        # 如果asr不存在，首先判断音频是否存在
        audio_path = folder_dir / AUDIO_FILE
        # 如果音频文件不存在，则运行视频提取音频函数
        if not audio_path.exists():
            success = await step_extract_audio(ws, name)
            if isinstance(success, Exception):
                return success
        # 音频存在，运行asr
        await ws_update(ws, "正在进行语音识别...")
        await asyncio.sleep(0)
        url = f"http://localhost:{PORT_MAPPING['asr']}/infer"
        request_data = {'path': str(audio_path)}
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(url, json=request_data)
            asr_data = response.json()['data']
        # 运行更正程序
        logger.info(asr_data)
        await ws_update(ws, "正在更正...")
        await asyncio.sleep(0)
        url = f"http://localhost:{PORT_MAPPING['llm']}/correct"
        request_data = {'content': asr_data}
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(url, json=request_data)
            asr_data = response.json()['data']
        # 保存asr数据
        with open(asr_path, "w", encoding="utf-8") as f:
            json.dump(asr_data, f, ensure_ascii=False, indent=4)
    return asr_data

async def step_mr(ws: WebSocket | None, name: str, force: bool = False) -> dict | Exception:
    await ws_update(ws, "正在进行听歌识曲...")
    await asyncio.sleep(0)
    # 判断路径是否存在
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 读取文件
    mr_path = folder_dir / MR_FILE
    if mr_path.exists() and not force:
        mr_data: dict = json.load(open(mr_path, "r", encoding="utf-8"))
    else:
        # 读取音频文件
        audio_path = folder_dir / AUDIO_FILE
        if not audio_path.exists():
            success = await step_extract_audio(ws, name)
            if isinstance(success, Exception):
                return success
        # 运行听歌识曲
        url = f"http://localhost:{PORT_MAPPING['mr']}/infer"
        request_data = {'path': str(audio_path)}
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(url, json=request_data)
            mr_data = response.json()['data']
        # 保存mr数据
        with open(mr_path, "w", encoding="utf-8") as f:
            json.dump(mr_data, f, ensure_ascii=False, indent=4)
    return mr_data

async def step_summary(ws: WebSocket | None, name: str, force: bool = False) -> dict | Exception:
    await ws_update(ws, "正在生成摘要...")
    await asyncio.sleep(0)
    # 判断路径是否存在
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 读取文件
    summary_path = folder_dir / SUMMARY_FILE
    if summary_path.exists() and not force:
        summary_data: dict = json.load(open(summary_path, "r", encoding="utf-8"))
    else:
        # 读取asr文件
        asr_path = folder_dir / ASR_FILE
        if not asr_path.exists():
            success = await step_asr(ws, name)
            if isinstance(success, Exception):
                return success
        asr_data = json.load(open(asr_path, "r", encoding="utf-8"))
        # 运行摘要生成
        url = f"http://localhost:{PORT_MAPPING['llm']}/summary"
        request_data = {'content': asr_data}
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(url, json=request_data)
            summary_data = response.json()['data']
        # 保存摘要数据
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary_data, f, ensure_ascii=False, indent=4)
    return summary_data

async def step_vlm(ws: WebSocket | None, name: str, force: bool = False) -> dict | Exception:
    await ws_update(ws, "正在通过vlm模型理解视频...")
    await asyncio.sleep(0)
    # 判断路径是否存在
    folder_dir = UPLOAD_DIR / name
    if not folder_dir.exists():
        return FileNotFoundError(f"视频 {name} 不存在。")
    # 读取文件
    vlm_path = folder_dir / VLM_FILE
    if vlm_path.exists() and not force:
        vlm_data: dict = json.load(open(vlm_path, "r", encoding="utf-8"))
    else:
        # 读取视频文件
        video_path = find_file(folder_dir, VIDEO_FILE)
        if not video_path:
            return FileNotFoundError(f"视频 {name} 不存在。")
        # 运行vlm模型
        url = f"http://localhost:{PORT_MAPPING['vlm']}/infer"
        request_data = {'path': str(video_path)}
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(url, json=request_data)
            vlm_data = response.json()['data']
        # 保存vlm数据
        with open(vlm_path, "w", encoding="utf-8") as f:
            json.dump(vlm_data, f, ensure_ascii=False, indent=4)
    return vlm_data
    

@app.websocket("/upload")
async def upload_endpoint(ws: WebSocket):
    logger.info("Upload endpoint connected.")
    await ws.accept()
    # 持续接收文件
    file = None
    filepath = None
    filename = ""
    stem = ""
    try:
        while True:
            data = await ws.receive()
            if "bytes" in data:
                if file:
                    await file.write(data["bytes"])
            elif "text" in data:
                msg = json.loads(data["text"])
                if "filename" in msg:
                    filename = msg["filename"]
                    stem, ext = filename.rsplit(".", 1)
                    if ext.lower() not in ("mp4", "avi", "mov", "mkv"):
                        await ws_done(ws, -1, f"文件类型 {ext} 不支持。支持的格式：mp4, avi, mov, mkv。")
                        return
                    folder_dir: Path = UPLOAD_DIR / stem
                    folder_dir.mkdir(parents=True, exist_ok=True)
                    filepath = folder_dir / VIDEO_FILE.format(ext=ext)
                    if filepath.exists():
                        filepath.unlink()
                    logger.info(f"filepath: {filepath}")
                    file = await aiofiles.open(filepath, "wb")
                    await ws_update(ws, f"正在上传 {filename}...")
                    await asyncio.sleep(0)
                elif "done" in msg and msg["done"]:
                    if file:
                        await file.close()
                        file = None
                    await ws_update(ws, f"上传 {filename} 完成。")
                    await asyncio.sleep(0)
                    break
    except WebSocketDisconnect:
        return
    except Exception:
        await ws_done(ws, -1, f"上传 {filename} 失败。")
        return
    finally:
        if file:
            await file.close()
    # 开始处理视频
    success = await step_extract_audio(ws, stem)
    if isinstance(success, Exception):
        await ws_update(ws, f"视频 {filename} 提取音频失败。具体原因：{str(success)}")
        await asyncio.sleep(0)
    success = await step_extract_cover(ws, stem)
    if isinstance(success, Exception):
        await ws_update(ws, f"视频 {filename} 提取封面失败。具体原因：{str(success)}")
        await asyncio.sleep(0)
    await ws_done(ws, 200, f"视频 {filename} 上传成功。")

@app.websocket("/run")
async def run_endpoint(ws: WebSocket):
    logger.info("Run endpoint connected.")
    name = ws.query_params["name"]
    force = ws.query_params.get("force", "false") == "true"
    await ws.accept()
    # 开始执行完整的工作流
    success = await step_asr(ws, name, force)
    if isinstance(success, Exception):
        await ws_update(ws, f"视频 {name} 语音识别失败，尝试使用画面识别。具体原因：{str(success)}")
        await asyncio.sleep(0)
        success = await step_vlm(ws, name, force)
        if isinstance(success, Exception):
            await ws_done(ws, -1, f"视频 {name} 使用vlm模型理解失败。具体原因：{str(success)}")
            return
        await ws_done(ws, 200, f"视频 {name} 使用vlm模型理解成功。")
        return
    await ws_update(ws, f"视频 {name} 语音识别成功。")
    await asyncio.sleep(0)
    success = await step_mr(ws, name, force)
    if isinstance(success, Exception):
        await ws_update(ws, f"视频 {name} 听歌识曲失败。具体原因：{str(success)}")
        await asyncio.sleep(0)
    await ws_update(ws, f"视频 {name} 听歌识曲成功。")
    await asyncio.sleep(0)
    success = await step_summary(ws, name, force)
    if isinstance(success, Exception):
        await ws_update(ws, f"视频 {name} 生成摘要失败。具体原因：{str(success)}")
        await asyncio.sleep(0)
    await ws_update(ws, f"视频 {name} 生成摘要成功。")
    await asyncio.sleep(0)
    success = await step_vlm(ws, name, force)
    if isinstance(success, Exception):
        await ws_done(ws, -1, f"视频 {name} 使用vlm模型理解失败。具体原因：{str(success)}")
        return
    await ws_update(ws, f"视频 {name} 使用vlm模型理解成功。")
    await asyncio.sleep(0)
    await ws_done(ws, 200, f"视频 {name} 全部处理完成。")
