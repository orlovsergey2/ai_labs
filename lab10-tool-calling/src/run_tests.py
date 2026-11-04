"""
Скрипт для прогона отрицательных тестов (без вызова LLM).
"""
import sys
from pathlib import Path

# Добавляем текущую папку в пути, чтобы импортировать lab10_demo
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lab10_demo import dispatch


def run_negative_tests():
    print("=== Запуск тестов безопасности диспетчера ===")

    # 1. Запрещенный инструмент
    res = dispatch("delete_database", "{}")
    assert res == {"error": "forbidden_tool"}, "Ошибка: запрещенный инструмент не заблокирован"
    print("[OK] forbidden_tool: удаление заблокировано")

    # 2. Неверный IP
    res = dispatch("lookup_ip", '{"ip": "это-не-IP"}')
    assert res["error"] == "invalid_arguments", "Ошибка: невалидный IP пропущен"
    print("[OK] invalid_arguments: неверный IP отклонен")

    # 3. Лишние поля
    res = dispatch("get_incident", '{"incident_id": "INC-101", "admin": true}')
    assert res["error"] == "invalid_arguments", "Ошибка: лишние поля пропущены"
    print("[OK] invalid_arguments: лишние поля отклонены")

    # 4. Несуществующий инцидент
    res = dispatch("get_incident", '{"incident_id": "INC-999"}')
    assert res == {"data": {"error": "not_found"}}, "Ошибка: неверный формат not_found"
    print("[OK] not_found: корректная обработка отсутствующего ID")

    print("Все тесты безопасности пройдены!\n")