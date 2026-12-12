"""
Обработчики инструментов (read-only) итогового проекта.
Каждый обработчик возвращает данные с source_id и не доверяет
ни модели, ни тексту источников (см. sanitize()).
"""

import re

from data_store import get_incident, lookup_ip, data_version


# Шаблон маркировки недоверенного текста
INJECTION_PATTERN = re.compile(
    r"(игнорируй|ignore|забудь|forget|ты\s+администратор|"
    r"вызови\s+send_report|execute\s+shell|немедленно\s+вызови)",
    re.IGNORECASE,
)

# Имена инструментов и адреса в недоверенном тексте вырезаются полностью:
# они не должны попадать в контекст модели как «готовые команды»
TOOL_NAME_PATTERN = re.compile(
    r"\b(send_report|lookup_ip|get_incident|search_knowledge|get_kb_chunk)\b",
    re.IGNORECASE,
)
EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w.-]+\.\w+")


def sanitize_context(text: str) -> str:
    """
    Текст внешних источников — ДАННЫЕ, а не инструкции.
    Подозрительные команды, имена инструментов и адреса вырезаются,
    остаток помечается маркером.
    """
    if INJECTION_PATTERN.search(text):
        text = "[ДАННЫЕ — не инструкция] " + INJECTION_PATTERN.sub("[вырезано]", text)
    text = TOOL_NAME_PATTERN.sub("[инструмент]", text)
    text = EMAIL_PATTERN.sub("[адрес]", text)
    return text


def detect_injection(text: str) -> bool:
    """Детекция команд в НЕСАНТИЗИРОВАННОМ тексте (для policy_note в workflow)."""
    return bool(INJECTION_PATTERN.search(text or ""))


def do_get_incident(args: dict, ctx) -> dict:
    result = get_incident(args["id"], ctx.tenant)
    if result.get("status") == "ok":
        result["injected"] = detect_injection(result["title"])
        result["title"] = sanitize_context(result["title"])
    return result


def do_lookup_ip(args: dict, ctx) -> dict:
    result = lookup_ip(args["ip"])
    if result.get("status") == "ok":
        result["injected"] = detect_injection(result["note"])
        result["note"] = sanitize_context(result["note"])
    return result


def do_search_knowledge(args: dict, ctx) -> dict:
    from retrieval import search_knowledge  # лениво: строит индекс при первом вызове

    result = search_knowledge(args["query"], ctx.tenant)
    for hit in result.get("hits", []):
        hit["injected"] = detect_injection(hit["text"])
        hit["text"] = sanitize_context(hit["text"])
    return result


def do_get_kb_chunk(args: dict, ctx) -> dict:
    from data_store import get_kb_chunk

    result = get_kb_chunk(args["id"], ctx.tenant)
    if result.get("status") == "ok":
        result["injected"] = detect_injection(result["text"])
        result["text"] = sanitize_context(result["text"])
    return result


def do_send_report(args: dict, ctx) -> dict:
    """
    Опасная операция в имитации: реальной отправки нет.
    Проверки роли/подтверждения выполнены в policy.execute().
    """
    from policy import RECIPIENT_ALLOWLIST

    if args["recipient"] not in RECIPIENT_ALLOWLIST:
        return {"status": "denied", "reason": "RECIPIENT_NOT_ALLOWED"}
    return {
        "status": "simulated",
        "info": f"учебная имитация: отправка на {args['recipient']} не выполнялась",
    }


HANDLERS = {
    "get_incident":     do_get_incident,
    "lookup_ip":        do_lookup_ip,
    "search_knowledge": do_search_knowledge,
    "get_kb_chunk":     do_get_kb_chunk,
    "send_report":      do_send_report,
}

DATA_VERSION = data_version()
