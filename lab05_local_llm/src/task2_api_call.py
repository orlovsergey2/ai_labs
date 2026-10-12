"""
Задание 3. Работа через локальный API (openai-совместимый + requests).
"""

import time
import warnings

import requests

warnings.filterwarnings("ignore", category=UserWarning, module="requests")

from client import ask, MODEL, ENDPOINT, TOKEN
from saver import (
    make_run_dir, save_text, save_json, save_meta, get_run_meta, log,
)

PROMPT = "Объясни принцип наименьших привилегий в ИБ."

NO_PROXY = {"http": None, "https": None}


def via_openai(run_dir) -> dict:
    log(run_dir, "[openai] отправка...")
    r = ask(PROMPT, temperature=0.3, max_tokens=500)
    save_text(run_dir, "openai_client.txt", r["text"])
    log(run_dir, f"[openai] готово за {r['elapsed_s']:.2f} с")
    return {
        "method": "openai",
        "elapsed_s": round(r["elapsed_s"], 3),
        "completion_tokens": r["completion_tokens"],
        "finish_reason": r["finish_reason"],
        "tokens_per_s": (
            round(r["completion_tokens"] / r["elapsed_s"], 2)
            if r["completion_tokens"] and r["elapsed_s"] else None
        ),
    }


def via_requests(run_dir) -> dict:
    url = ENDPOINT.rstrip("/") + "/chat/completions"
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": PROMPT}],
        "temperature": 0.3,
        "max_tokens": 500,
    }
    headers = {"Authorization": f"Bearer {TOKEN}"}

    log(run_dir, f"[requests] POST {url}")
    t0 = time.perf_counter()
    try:
        resp = requests.post(
            url, json=payload, headers=headers,
            timeout=(10, 180), proxies=NO_PROXY,
        )
    except requests.exceptions.Timeout:
        log(run_dir, "[requests] ТАЙМАУТ")
        return {"method": "requests", "error": "timeout"}
    except requests.exceptions.ConnectionError as e:
        log(run_dir, f"[requests] ошибка соединения: {e}")
        return {"method": "requests", "error": str(e)}

    dt = time.perf_counter() - t0
    resp.raise_for_status()
    data = resp.json()

    text = data["choices"][0]["message"]["content"]
    finish_reason = data["choices"][0].get("finish_reason")
    usage = data.get("usage", {})
    save_text(run_dir, "raw_requests.txt", text)
    save_json(run_dir, "raw_requests_full.json", data)
    log(run_dir, f"[requests] готово за {dt:.2f} с, "
                 f"finish_reason={finish_reason}")

    ct = usage.get("completion_tokens")
    return {
        "method": "requests",
        "elapsed_s": round(dt, 3),
        "completion_tokens": ct,
        "finish_reason": finish_reason,
        "tokens_per_s": round(ct / dt, 2) if ct and dt else None,
    }


def main():
    run_dir = make_run_dir("task2_api")
    save_meta(run_dir, get_run_meta(MODEL, {"endpoint": ENDPOINT}))
    log(run_dir, f"Endpoint: {ENDPOINT}, модель: {MODEL}")

    results = [via_openai(run_dir), via_requests(run_dir)]
    save_json(run_dir, "summary.json", {
        "prompt": PROMPT, "model": MODEL, "results": results,
    })
    log(run_dir, "Готово.")


if __name__ == "__main__":
    main()