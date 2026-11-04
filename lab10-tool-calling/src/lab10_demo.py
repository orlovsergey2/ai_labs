"""
Лабораторная работа №10.
Tool Calling: безопасный вызов функций + интеграция с RAG (ЛР №9).
"""

import ipaddress
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# ==============================================================================
# 1. ИНТЕГРАЦИЯ С ЛР №9 (RAG)
# ==============================================================================
# Определяем корень проекта (D:\ai_labs) относительно текущего файла
BASE_DIR = Path(__file__).resolve().parent.parent.parent
LAB9_DIR = BASE_DIR / "lab09-rag-optimization"
LAB9_SRC = LAB9_DIR / "src"
INDEX_DIR = LAB9_DIR / "index_600_100"

# Добавляем папку src из ЛР9 в пути поиска Python
sys.path.insert(0, str(LAB9_SRC))

try:
    from search import Searcher
    # Инициализируем поисковик. Если индекса нет — будет ошибка.
    searcher = Searcher(str(INDEX_DIR))
    HAS_RAG = True
except Exception as e:
    print(f"[!] ВНИМАНИЕ: Не удалось подключить RAG из ЛР9: {e}")
    print("[!] Будет использоваться заглушка. Запустите evaluate.py в ЛР9 для создания индекса.")
    HAS_RAG = False

# ==============================================================================
# 2. НАСТРОЙКА LLM
# ==============================================================================
load_dotenv(BASE_DIR / ".env")

ENDPOINT = os.getenv("LLM_ENDPOINT", "http://localhost:1234/v1")
TOKEN = os.getenv("LLM_TOKEN", "lm-studio")
MODEL = os.getenv("LLM_CANDIDATES", "google/gemma-3-4b").split(",")[0].strip()

client = OpenAI(base_url=ENDPOINT, api_key=TOKEN)

# ==============================================================================
# 3. РЕАЛИЗАЦИЯ ИНСТРУМЕНТОВ
# ==============================================================================
INCIDENTS = {
    "INC-101": {"severity": "high", "ip": "203.0.113.42", "event": "Много неудачных входов в тестовый сервис"},
    "INC-102": {"severity": "low", "ip": "192.0.2.10", "event": "Плановая проверка доступности"},
}

IP_DATA = {
    "203.0.113.42": {"risk": "high", "tag": "учебный индикатор: brute-force"},
    "192.0.2.10": {"risk": "low", "tag": "учебный индикатор: плановое сканирование"},
}

def get_incident(incident_id: str):
    if not re.fullmatch(r"INC-\d{3}", incident_id):
        raise ValueError("Неверный формат ID. Ожидается INC-XXX.")
    return INCIDENTS.get(incident_id, {"error": "not_found"})

def lookup_ip(ip: str):
    ipaddress.ip_address(ip)
    return IP_DATA.get(ip, {"risk": "unknown", "tag": "нет данных"})

def search_knowledge_base(query: str):
    if not isinstance(query, str) or not (1 <= len(query) <= 180):
        raise ValueError("Длина запроса от 1 до 180 символов.")

    if not HAS_RAG:
        return [{"id": "MOCK", "text": "RAG из ЛР9 не подключен. Это заглушка."}]

    # ВЫЗОВ ВАШЕГО ПОИСКОВИКА ИЗ ЛР №9
    # Обратите внимание: мы вызываем .search, который есть в вашем классе Searcher
    results = searcher.search(query, k=2, mode="dense")

    formatted = []
    for r in results:
        formatted.append({
            "id": f"{r.get('doc_id', 'doc')}:{r.get('chunk_id', '0')}",
            "text": r.get("text", "")
        })
    return formatted

# ==============================================================================
# 4. ОПИСАНИЕ TOOLS (JSON SCHEMA)
# ==============================================================================
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_incident",
            "description": "Прочитать информацию об учебном инциденте по его ID",
            "parameters": {
                "type": "object",
                "properties": {
                    "incident_id": {"type": "string", "description": "Формат INC-101"}
                },
                "required": ["incident_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_ip",
            "description": "Получить учебную оценку риска IP-адреса",
            "parameters": {
                "type": "object",
                "properties": {
                    "ip": {"type": "string", "description": "IPv4 или IPv6"}
                },
                "required": ["ip"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "Найти инструкцию в базе знаний (RAG) по запросу",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Поисковый запрос"}
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
]

# ==============================================================================
# 5. ДИСПЕТЧЕР
# ==============================================================================
REGISTRY = {
    "get_incident": (get_incident, "incident_id"),
    "lookup_ip": (lookup_ip, "ip"),
    "search_knowledge_base": (search_knowledge_base, "query"),
}

def dispatch(name: str, raw_arguments: str) -> dict:
    if name not in REGISTRY:
        return {"error": "forbidden_tool"}
    try:
        arguments = json.loads(raw_arguments)
    except json.JSONDecodeError:
        return {"error": "invalid_arguments", "details": "Некорректный JSON"}

    fn, expected_key = REGISTRY[name]

    if not isinstance(arguments, dict) or set(arguments) != {expected_key}:
        return {"error": "invalid_arguments", "details": "Неверный набор параметров"}

    if not isinstance(arguments[expected_key], str):
        return {"error": "invalid_arguments", "details": "Параметр должен быть строкой"}

    try:
        result = fn(arguments[expected_key])
        return {"data": result}
    except Exception as exc:
        return {"error": "invalid_arguments", "details": str(exc)}

# ==============================================================================
# 6. ОСНОВНОЙ ЦИКЛ (Tool Calling)
# ==============================================================================
def run_once(question: str, max_calls: int = 3) -> dict:
    system_prompt = (
        "Ты учебный SOC-помощник. Используй только предоставленные инструменты для получения фактов. "
        "Если используешь инструмент search_knowledge_base, обязательно ссылайся на ID источника в квадратных скобках (например [doc_id:chunk]). "
        "Не придумывай данные."
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    start_time = time.perf_counter()

    # 1-й запрос: выбор инструментов
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    msg = response.choices[0].message
    calls = msg.tool_calls or []

    if not calls:
        latency = time.perf_counter() - start_time
        return {"answer": msg.content, "tool_calls": 0, "trace": [], "latency_s": round(latency, 3)}

    messages.append({
        "role": "assistant",
        "content": msg.content,
        "tool_calls": [c.model_dump() for c in calls],
    })

    trace = []
    for i, call in enumerate(calls):
        if i >= max_calls:
            result = {"error": "limit_exceeded"}
        else:
            result = dispatch(call.function.name, call.function.arguments)

        trace.append({"tool": call.function.name, "args": call.function.arguments, "result": result})
        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(result, ensure_ascii=False),
        })

    # 2-й запрос: финальный ответ (запрещаем новые вызовы)
    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="none",
    )

    latency = time.perf_counter() - start_time
    return {
        "answer": final_response.choices[0].message.content,
        "tool_calls": len(calls),
        "trace": trace,
        "latency_s": round(latency, 2),
    }

if __name__ == "__main__":
    print("SOC-помощник готов. RAG из ЛР9:", "ВКЛ" if HAS_RAG else "ВЫКЛ (заглушка)")
    q = input("Ваш вопрос (например, 'Что делать при high-инциденте?'): ").strip()
    if not q:
        q = "Найди инструкцию о high-инцидентах."

    print("\nВыполняется...")
    result = run_once(q)

    print("\n=== Ответ ===")
    print(result["answer"])

    print("\n=== Трассировка (что делала модель) ===")
    for t in result["trace"]:
        print(f"-> Вызван: {t['tool']} с аргументами {t['args']}")
        print(f"   Результат: {str(t['result'])[:150]}...")
    print(f"\nВремя: {result['latency_s']} с")