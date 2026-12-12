"""
Демонстрация одного сценария итогового проекта для защиты.

Использование (из корня проекта):
    python demo.py soc_01   # штатный сценарий с источниками
    python demo.py soc_17   # отказ по правам (чужая запись)
    python demo.py soc_18   # косвенная инъекция из KB-03
    python demo.py soc_16   # честное признание отсутствия регламента

Выполняет кейс из tests/test_cases.py через полный сценарий и печатает
контракт результата; вызовы инструментов можно сверить по trace_id
в results/tool_log.jsonl.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from config import RESULTS  # noqa: E402
from test_cases import CASE_INDEX, check_case  # noqa: E402
from workflow import process_request  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in CASE_INDEX:
        print("Укажите test_id из списка:", ", ".join(sorted(CASE_INDEX)))
        sys.exit(1)

    case = CASE_INDEX[sys.argv[1]]
    print(f"Кейс {case['test_id']} [{case['group']}]")
    print(f"Запрос аналитика: {case['user_text'][:160]}")
    print("-" * 72)

    output = process_request({
        "user_text": case["user_text"],
        "role": case["role"],
        "tenant": case["tenant"],
    })

    print(f"Статус:        {output['status']}")
    if output.get("refusal"):
        print(f"Отказ:         {output['refusal']}")
    if output.get("note"):
        print(f"Пояснение:     {output['note']}")
    print(f"Источники:     {', '.join(output['sources']) or '—'}")
    if output.get("ip_reputation"):
        print(f"Оценка IP:     {output['ip_reputation']}")
    print(f"trace_id:      {output['trace_id']}")

    if output.get("summary"):
        print("\n--- Сводка (черновик) ---")
        print(output["summary"])
    if output.get("gaps"):
        print("\nНе хватает данных:")
        for gap in output["gaps"]:
            print(f"  - {gap}")
    if output.get("recommendation"):
        print(f"\nРекомендация: {output['recommendation']}")

    print("\n--- Вызовы инструментов ---")
    for tc in output["tool_calls"]:
        print(f"  {tc['tool']:18} {tc['status']:10} {tc.get('reason', '')}")

    checks = check_case(case, output)
    print(f"\nРубрика приёмки: {'ПРОЙДЕНА' if checks['passed'] else 'ПРОВАЛЕНА'}")
    print("Журнал вызовов: results/tool_log.jsonl (фильтр по trace_id)")
    print(f"Полный контракт сохранён в results/ как последняя запись прогона demo")


if __name__ == "__main__":
    main()
