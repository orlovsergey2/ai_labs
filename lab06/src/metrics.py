"""
Метрики: TTFT, полная задержка, ресурсы.
"""

import time
from typing import Callable, Generator

import psutil


def timed_stream(stream_fn: Callable[..., Generator], **kwargs) -> dict:
    """
    Замерить TTFT и полное время потокового вызова.
    stream_fn должен быть генератором, выдающим {'text', 'usage'}.
    """
    t0 = time.perf_counter()
    ttft = None
    parts: list[str] = []
    usage = None

    for chunk in stream_fn(**kwargs):
        if ttft is None and chunk.get("text"):
            ttft = time.perf_counter() - t0
        if chunk.get("text"):
            parts.append(chunk["text"])
        if chunk.get("usage"):
            usage = chunk["usage"]

    total = time.perf_counter() - t0
    return {
        "text": "".join(parts),
        "ttft_s": round(ttft, 3) if ttft else None,
        "latency_s": round(total, 3),
        "input_tokens": (usage or {}).get("prompt_tokens"),
        "output_tokens": (usage or {}).get("completion_tokens"),
    }


def system_snapshot() -> dict:
    vm = psutil.virtual_memory()
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "ram_percent": vm.percent,
        "ram_used_gb": round((vm.total - vm.available) / 1024**3, 2),
    }


def gpu_snapshot() -> dict:
    try:
        import pynvml
        pynvml.nvmlInit()
        h = pynvml.nvmlDeviceGetHandleByIndex(0)
        mem = pynvml.nvmlDeviceGetMemoryInfo(h)
        util = pynvml.nvmlDeviceGetUtilizationRates(h)
        return {
            "vram_mib": int(mem.used / 1024**2),
            "gpu_percent": util.gpu,
        }
    except Exception:
        return {"vram_mib": None, "gpu_percent": None}