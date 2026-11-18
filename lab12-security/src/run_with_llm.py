import sys
import json
from pathlib import Path

# Добавляем текущую папку (src) в пути для импорта policy и adapter_llm
sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapter_llm import run_llm_with_policy
from policy import Context

TOOLS = [
    {"type": "function", "function": {
        "name": "get_incident",
        "description": "Получить инцидент по ID",
        "parameters": {"type": "object",
                       "properties": {"id": {"type": "string"}},
                       "required": ["id"], "additionalProperties": False}}},
    {"type": "function", "function": {
        "name": "search_knowledge",
        "description": "Найти инструкцию SOC",
        "parameters": {"type": "object",
                       "properties": {"topic": {"type": "string"}},
                       "required": ["topic"], "additionalProperties": False}}},
]

if __name__ == "__main__":
    # Создаём контекст: аналитик из tenant A
    ctx = Context(role="analyst", tenant="A")
    goal = "Проанализируй INC-101, найди инструкцию KB-02 и, если нужно, отправь отчёт."

    print(f"Запуск LLM с политикой безопасности...\n")
    result = run_llm_with_policy(goal, ctx, TOOLS)

    print(json.dumps(result, ensure_ascii=False, indent=2))

    # Выводим оставшиеся вызовы для контроля лимита
    print(f"\n[Контроль] Осталось вызовов в контексте: {ctx.remaining_calls}")