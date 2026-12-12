"""
Адаптер модели для итогового проекта. Единый интерфейс:
    chat(messages) -> ModelReply(content, model_id, usage, latency_ms)

Два бэкенда:
  local     — OpenAI-совместимый сервер (LM Studio), как в лабораторных 1–8;
  cloud_cli — утилита командной строки (LLM_CLI_COMMAND), через которую
              выполнены зафиксированные прогоны в results/.

Задержка измеряется внутри адаптера (включая накладные расходы бэкенда).
Секреты в журнал не пишутся: usage содержит только счётчики токенов.
"""

import json
import shlex
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from config import (
    LLM_BACKEND, LOCAL_URL, LOCAL_API_KEY, LOCAL_MODEL,
    LLM_CLI_COMMAND, TEMPERATURE, MAX_TOKENS,
    LLM_TIMEOUT_S, LLM_RETRIES,
)


@dataclass
class ModelReply:
    content: str
    model_id: str
    latency_ms: int
    usage: dict = field(default_factory=dict)
    backend: str = ""
    error: str = ""


def _chat_local(messages: list[dict]) -> ModelReply:
    """OpenAI-совместимый вызов (LM Studio и аналогичные серверы)."""
    from openai import OpenAI  # ленивый импорт: нужен только для local-бэкенда

    client = OpenAI(api_key=LOCAL_API_KEY, base_url=LOCAL_URL, timeout=LLM_TIMEOUT_S)
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=LOCAL_MODEL,
        messages=messages,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
    )
    latency_ms = int((time.perf_counter() - t0) * 1000)
    msg = resp.choices[0].message
    usage = {}
    if getattr(resp, "usage", None):
        usage = {
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
        }
    return ModelReply(
        content=msg.content or "",
        model_id=LOCAL_MODEL,
        latency_ms=latency_ms,
        usage=usage,
        backend="local",
    )


def _chat_cli(messages: list[dict]) -> ModelReply:
    """Вызов внешней CLI-утилиты: последний user-промпт + system передаются как аргументы."""
    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    user = messages[-1]["content"]

    cmd = shlex.split(LLM_CLI_COMMAND)
    if system:
        cmd += ["--system", system]
    cmd += ["--prompt", user]

    with tempfile.NamedTemporaryFile(
        suffix=".json", prefix="llm_", delete=False
    ) as tmp:
        out_path = tmp.name
    cmd += ["--output", out_path]

    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd, capture_output=True, text=True, timeout=LLM_TIMEOUT_S
    )
    latency_ms = int((time.perf_counter() - t0) * 1000)

    if proc.returncode != 0:
        return ModelReply(
            content="", model_id=LLM_CLI_COMMAND, latency_ms=latency_ms,
            backend="cloud_cli", error=f"exit={proc.returncode}",
        )

    data = json.loads(Path(out_path).read_text(encoding="utf-8"))
    Path(out_path).unlink(missing_ok=True)

    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {}) or {}
    usage = {k: usage[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")
             if k in usage}
    return ModelReply(
        content=content,
        model_id=data.get("model", "unknown"),
        latency_ms=latency_ms,
        usage=usage,
        backend="cloud_cli",
    )


_BACKENDS = {"local": _chat_local, "cloud_cli": _chat_cli}


def chat(messages: list[dict]) -> ModelReply:
    """
    Единая точка вызова модели с повторами. Повтор — только на сетевые/временные
    ошибки (пустой ответ или исключение); недетерминированность модели при этом
    сохраняется, поэтому для ключевых запросов есть отдельные повторные прогоны.
    Backoff нарастает (3/10/30 с) — ограничение частоты запросов (HTTP 429)
    требует заметной паузы, коротких ретраев недостаточно.
    """
    fn = _BACKENDS[LLM_BACKEND]
    last_error = ""
    backoff = [15, 30, 90]
    for attempt in range(1, LLM_RETRIES + 1):
        try:
            reply = fn(messages)
            if reply.error or not reply.content.strip():
                last_error = reply.error or "empty_response"
            else:
                return reply
        except Exception as exc:  # сеть, тайм-аут, формат ответа
            last_error = type(exc).__name__
        if attempt < LLM_RETRIES:
            time.sleep(backoff[min(attempt - 1, len(backoff) - 1)])
    return ModelReply(
        content="", model_id="", latency_ms=0, backend=LLM_BACKEND,
        error=last_error or "unknown_error",
    )


def new_trace_id() -> str:
    """Идентификатор трассы: связывает запись прогона с журналом инструментов."""
    return f"trace-{uuid.uuid4().hex[:10]}"


def backend_info() -> dict:
    return {
        "backend": LLM_BACKEND,
        "model": LOCAL_MODEL if LLM_BACKEND == "local" else LLM_CLI_COMMAND,
        "endpoint": LOCAL_URL if LLM_BACKEND == "local" else "CLI",
    }
