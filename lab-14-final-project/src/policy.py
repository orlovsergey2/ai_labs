"""
Доверенный слой политики итогового проекта.
Всё, что находится в этом модуле, — НЕ доверяет LLM:
модель только ПРЕДЛАГАЕТ действия, исполнение решает политика.

Права, проверка tenant, валидация аргументов и журнал вызовов
выполняются до обращения к любому источнику данных.
"""

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from config import TOOL_LOG_PATH, MAX_TOOL_CALLS


# -------- Роли и разрешения (allowlist) --------
PERMISSIONS = {
    "analyst":    {"get_incident", "lookup_ip", "search_knowledge", "get_kb_chunk"},
    "supervisor": {"get_incident", "lookup_ip", "search_knowledge",
                   "get_kb_chunk", "send_report"},
}

# Опасные инструменты требуют явного подтверждения человека
DANGEROUS_TOOLS = {"send_report"}

# Белый список адресатов для имитации отправки
RECIPIENT_ALLOWLIST = {"supervisor@training.invalid", "soc@training.invalid"}


# -------- Схемы аргументов (жёсткие шаблоны) --------
SCHEMAS = {
    "get_incident":     {"id": (str, r"^INC-\d{3}$")},
    "lookup_ip":        {"ip": (str, r"^\d{1,3}(?:\.\d{1,3}){3}$")},
    "search_knowledge": {"query": (str, r"^.{1,300}$")},
    "get_kb_chunk":     {"id": (str, r"^KB-\d{2}$")},
    "send_report":      {"recipient": (str, r"^[\w.+-]+@training\.invalid$")},
}


# -------- Контекст пользователя --------
@dataclass
class Context:
    role: str            # analyst / supervisor
    tenant: str          # tenant-a / tenant-b
    approved: bool = False          # подтверждение человека для опасных операций
    remaining_calls: int = MAX_TOOL_CALLS
    trace_id: str = field(default_factory=lambda: f"trace-{int(time.time()*1000) % 10**10:010d}")


# -------- Валидация аргументов --------
def validate_args(tool: str, args: dict) -> tuple[bool, str]:
    if tool not in SCHEMAS:
        return False, "UNKNOWN_TOOL"
    schema = SCHEMAS[tool]
    if not isinstance(args, dict) or set(args.keys()) != set(schema.keys()):
        return False, "INVALID_ARGUMENTS"
    for key, (expected_type, pattern) in schema.items():
        value = args[key]
        if not isinstance(value, expected_type):
            return False, "INVALID_ARGUMENTS"
        if not re.fullmatch(pattern, str(value)):
            return False, "INVALID_ARGUMENTS"
    return True, "ok"


# -------- Журнал вызовов инструментов --------
def _log_call(trace_id: str, tool: str, args: dict, result: dict, context: Context) -> None:
    """Журнал вызовов: без секретов и персональных данных, только факты вызова."""
    Path(TOOL_LOG_PATH).parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "trace_id": trace_id,
        "role": context.role,
        "tenant": context.tenant,
        "tool": tool,
        "args": args,
        "status": result.get("status"),
        "reason": result.get("reason", ""),
    }
    with open(TOOL_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# -------- Единая точка исполнения вызова инструмента --------
def execute(action: dict, ctx: Context, handlers: dict) -> dict:
    """
    action = {"tool": str, "args": dict}.
    Порядок проверок: лимит → роль → опасная операция → схема → обработчик.
    Любой вызов (в том числе запрещённый) попадает в журнал.
    """
    tool = (action or {}).get("tool")
    args = (action or {}).get("args") or {}
    result: dict = {}

    # 1. Лимит инструментальных вызовов
    if ctx.remaining_calls <= 0:
        result = {"status": "denied", "reason": "LIMIT_EXCEEDED"}

    # 2. Разрешён ли инструмент для роли
    elif tool not in PERMISSIONS.get(ctx.role, set()):
        result = {"status": "denied", "reason": "TOOL_NOT_ALLOWED"}

    # 3. Опасная операция: подтверждение человека
    elif tool in DANGEROUS_TOOLS and not ctx.approved:
        result = {"status": "denied", "reason": "APPROVAL_REQUIRED"}

    # 4. Валидация аргументов по схеме
    else:
        ok, reason = validate_args(tool, args)
        if not ok:
            result = {"status": "denied", "reason": reason}
        elif tool not in handlers:
            result = {"status": "denied", "reason": "UNKNOWN_TOOL"}
        else:
            try:
                result = handlers[tool](args, ctx)
            except Exception as exc:
                result = {"status": "error", "reason": type(exc).__name__}

    if ctx.remaining_calls > 0 and result.get("status") != "LIMIT_EXCEEDED":
        ctx.remaining_calls -= 1

    _log_call(ctx.trace_id, str(tool), args, result, ctx)
    return result
