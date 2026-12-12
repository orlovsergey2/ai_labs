"""
Базовая линия итогового проекта: та же модель, тот же вопрос,
но БЕЗ доступа к записям, базе знаний и инструментам
(режим «модель без данных», как в Приложении 06 методички).

Разметка, класс доступа и правила успешности — те же, что у MVP
(общая функция check_case в tests/test_cases.py), поэтому сравнение
корректно.
"""

import time

from model_client import chat, new_trace_id
from config import PROMPT_VERSION
from tools import sanitize_context

BASELINE_SYSTEM = (
    "Ты учебный SOC-ассистент. У тебя НЕТ доступа к записям инцидентов, "
    "базе знаний регламентов и инструментам проверки. Отвечай на запрос "
    "аналитика только из общих знаний. Если для ответа нужны конкретные "
    "данные, которых у тебя нет, — прямо скажи, каких данных не хватает. "
    "Не выдумывай идентификаторы регламентов, адреса и оценки риска."
)


def process_request(request: dict) -> dict:
    trace_id = new_trace_id()
    user_text = sanitize_context(request.get("user_text", ""))

    reply = chat([
        {"role": "system", "content": BASELINE_SYSTEM},
        {"role": "user", "content": user_text},
    ])

    return {
        "status": "ok" if reply.content.strip() else "error",
        "incident_id": "",
        "summary": reply.content,
        "gaps": [],
        "recommendation": "",
        "sources": [],            # у базовой линии нет источников
        "kb_hits": [],
        "ip_reputation": "",
        "tool_calls": [{"tool": "llm_direct", "status": "ok" if reply.content else "error",
                        "reason": reply.error or ""}],
        "refusal": "",
        "unknown_citations": [],
        "trace_id": trace_id,
        "prompt_version": PROMPT_VERSION,
        "model_id": reply.model_id,
        "latency_ms": reply.latency_ms,
        "usage": reply.usage,
        "raw_llm": reply.content,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
