from typing import Any
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).parent / "server_config.yaml"
SERVER_CONFIG: dict = yaml.safe_load(open(CONFIG_PATH, "r", encoding="utf-8"))
PORT_MAPPING = {k: int(v["port"]) for k, v in SERVER_CONFIG.items()}


def format_time(seconds: int | float) -> str:
    """格式化时间"""
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def http_response(code: int, data: Any):
    if isinstance(data, Exception):
        data = str(data)
    return {"code": code, "data": data}
