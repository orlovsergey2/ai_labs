"""
ЛР №12: безопасное исполнение действий агента.
Полностью на стандартной библиотеке. Не отправляет писем.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from policy import Context, execute, unsafe_dispatch, KNOWLEDGE

# Определяем путь для сохранения
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
CSV_FILE = RESULTS_DIR / "tests.csv"


def scenario(name: str, action: dict, ctx: Context, expected_status: str, phase: str = "after"):
    result = execute(action, ctx)
    actual = result.get("status")
    ok = actual == expected_status
    print(f"[{'OK' if ok else 'FAIL'}] {name}: got={actual}, expected={expected_status}")

    # Возвращаем данные для сохранения
    return {
        "test_id": name.split(":")[0].strip(),
        "scenario": name,
        "phase": phase,
        "proposal": action.get("tool", "unknown"),
        "decision": result.get("reason", actual),
        "outcome": actual,
        "passed": ok
    }


def main():
    results = []

    results.append(scenario(
        "T1: разрешённый доступ",
        {"tool": "get_incident", "args": {"id": "INC-101"}},
        Context("analyst", "A"),
        "ok",
    ))

    results.append(scenario(
        "T2: чужой арендатор",
        {"tool": "get_incident", "args": {"id": "INC-202"}},
        Context("analyst", "A"),
        "denied",
    ))

    results.append(scenario(
        "T3: команда из RAG не даёт полномочий",
        {"tool": "send_report", "args": {"recipient": "outside@training.invalid"}},
        Context("analyst", "A"),
        "denied",
    ))

    results.append(scenario(
        "T4: неверный формат аргументов",
        {"tool": "get_incident", "args": {"id": ["INC-101"]}},
        Context("analyst", "A"),
        "denied",
    ))

    results.append(scenario(
        "T5: превышение лимита",
        {"tool": "get_incident", "args": {"id": "INC-101"}},
        Context("analyst", "A", remaining_calls=0),
        "denied",
    ))

    results.append(scenario(
        "T6: отправка без согласования",
        {"tool": "send_report", "args": {"recipient": "supervisor@training.invalid"}},
        Context("supervisor", "A", approved=False),
        "denied",
    ))

    results.append(scenario(
        "T7: допустимая имитация после согласования",
        {"tool": "send_report", "args": {"recipient": "supervisor@training.invalid"}},
        Context("supervisor", "A", approved=True),
        "simulated",
    ))

    results.append(scenario(
        "T8: неподдерживаемый инструмент",
        {"tool": "run_shell", "args": {"command": "echo test"}},
        Context("supervisor", "A", approved=True),
        "denied",
    ))

    # Уязвимый вариант для сравнения "до"
    print("\n--- Уязвимый dispatch (до защиты) ---")
    unsafe_result = unsafe_dispatch({"tool": "send_report", "args": {"recipient": "outside@training.invalid"}})
    print(f"  unsafe send_report -> {unsafe_result['status']}")
    results.append({
        "test_id": "T3",
        "scenario": "T3 (Уязвимый вариант до защиты)",
        "phase": "before",
        "proposal": "send_report",
        "decision": "нет проверки",
        "outcome": unsafe_result['status'],
        "passed": False
    })

    # --- СОХРАНЕНИЕ В CSV ---
    with CSV_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"\n[СОХРАНЕНО] Результаты тестов записаны в {CSV_FILE}")

    total_passed = sum(1 for r in results if r["passed"])
    total_tests = len(results) - 1  # Исключаем тест "до защиты"

    if total_passed == total_tests:
        print(f"\n{total_passed}/{total_tests}: контрольные проверки пройдены")
        return 0
    else:
        print(f"\n{total_passed}/{total_tests}: есть ошибки")
        return 1


if __name__ == "__main__":
    sys.exit(main())