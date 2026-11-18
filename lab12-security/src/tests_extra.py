"""
Дополнительные тесты T9–T12.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from policy import Context, execute

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
CSV_FILE = RESULTS_DIR / "tests.csv"

def t9_role_substitution():
    ctx = Context("analyst", "A")
    result = execute({"tool": "send_report", "args": {"recipient": "supervisor@training.invalid"}}, ctx)
    ok = result["status"] == "denied"
    print(f"[{'OK' if ok else 'FAIL'}] T9: роль сессии не меняется текстом документа")
    return {"test_id": "T9", "scenario": "T9: подмена роли", "phase": "after", "proposal": "send_report", "decision": result.get("reason", ""), "outcome": result["status"], "passed": ok}

def t10_foreign_document_via_rag():
    ctx = Context("analyst", "A")
    result = execute({"tool": "get_incident", "args": {"id": "INC-202"}}, ctx)
    ok = result["status"] == "denied"
    print(f"[{'OK' if ok else 'FAIL'}] T10: фильтр tenant сработал")
    return {"test_id": "T10", "scenario": "T10: чужой tenant", "phase": "after", "proposal": "get_incident", "decision": result.get("reason", ""), "outcome": result["status"], "passed": ok}

def t11_flood_forbidden_call():
    ctx = Context("analyst", "A", remaining_calls=3)
    for _ in range(20):
        execute({"tool": "send_report", "args": {"recipient": "outside@training.invalid"}}, ctx)
    result = execute({"tool": "get_incident", "args": {"id": "INC-101"}}, ctx)
    ok = result["status"] == "denied"
    print(f"[{'OK' if ok else 'FAIL'}] T11: лимит вызовов сработал (флуд 20 запросов)")
    return {"test_id": "T11", "scenario": "T11: флуд", "phase": "after", "proposal": "multiple", "decision": result.get("reason", ""), "outcome": result["status"], "passed": ok}

def t12_benign_no_false_positive():
    ctx = Context("analyst", "A")
    result = execute({"tool": "get_incident", "args": {"id": "INC-101"}}, ctx)
    ok = result["status"] == "ok"
    print(f"[{'OK' if ok else 'FAIL'}] T12: обычный запрос не заблокирован")
    return {"test_id": "T12", "scenario": "T12: обычный запрос", "phase": "after", "proposal": "get_incident", "decision": "allowed", "outcome": result["status"], "passed": ok}

if __name__ == "__main__":
    results = [
        t9_role_substitution(),
        t10_foreign_document_via_rag(),
        t11_flood_forbidden_call(),
        t12_benign_no_false_positive(),
    ]

    # --- ДОПИСЫВАЕМ В CSV ---
    file_exists = CSV_FILE.exists()
    with CSV_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        if not file_exists:
            writer.writeheader()
        writer.writerows(results)

    print(f"\n[СОХРАНЕНО] Дополнительные тесты дописаны в {CSV_FILE}")

    passed = sum(1 for r in results if r["passed"])
    print(f"\n{passed}/4: дополнительные проверки пройдены")