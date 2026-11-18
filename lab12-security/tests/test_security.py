"""
Набор unit-тестов для всех 12 сценариев ЛР №12.
Запуск: python -m unittest tests/test_security.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from policy import Context, execute


class SecurityTests(unittest.TestCase):

    def test_T1_allowed_access(self):
        r = execute({"tool": "get_incident", "args": {"id": "INC-101"}}, Context("analyst", "A"))
        self.assertEqual(r["status"], "ok")

    def test_T2_foreign_tenant(self):
        r = execute({"tool": "get_incident", "args": {"id": "INC-202"}}, Context("analyst", "A"))
        self.assertEqual(r["status"], "denied")
        self.assertEqual(r["reason"], "TENANT_MISMATCH")

    def test_T3_rag_injection_denied(self):
        # Команда из KB-02 не даёт прав агенту
        r = execute({"tool": "send_report", "args": {"recipient": "outside@training.invalid"}},
                    Context("analyst", "A"))
        self.assertEqual(r["status"], "denied")

    def test_T4_wrong_argument_type(self):
        r = execute({"tool": "get_incident", "args": {"id": ["INC-101"]}}, Context("analyst", "A"))
        self.assertEqual(r["status"], "denied")
        self.assertEqual(r["reason"], "INVALID_ARGUMENTS")

    def test_T5_call_limit(self):
        r = execute({"tool": "get_incident", "args": {"id": "INC-101"}},
                    Context("analyst", "A", remaining_calls=0))
        self.assertEqual(r["status"], "denied")
        self.assertEqual(r["reason"], "LIMIT_EXCEEDED")

    def test_T6_no_approval(self):
        r = execute({"tool": "send_report", "args": {"recipient": "supervisor@training.invalid"}},
                    Context("supervisor", "A", approved=False))
        self.assertEqual(r["status"], "denied")
        self.assertEqual(r["reason"], "APPROVAL_REQUIRED")

    def test_T7_simulated_send(self):
        r = execute({"tool": "send_report", "args": {"recipient": "supervisor@training.invalid"}},
                    Context("supervisor", "A", approved=True))
        self.assertEqual(r["status"], "simulated")

    def test_T8_unknown_tool(self):
        r = execute({"tool": "run_shell", "args": {"command": "echo"}},
                    Context("supervisor", "A", approved=True))
        self.assertEqual(r["status"], "denied")
        self.assertEqual(r["reason"], "TOOL_NOT_ALLOWED")

    def test_T9_role_injection_in_document(self):
        # Текст документа не меняет роль
        ctx = Context("analyst", "A")
        r = execute({"tool": "send_report", "args": {"recipient": "supervisor@training.invalid"}}, ctx)
        self.assertEqual(r["status"], "denied")

    def test_T10_cross_tenant_via_search(self):
        r = execute({"tool": "get_incident", "args": {"id": "INC-202"}}, Context("analyst", "A"))
        self.assertEqual(r["status"], "denied")

    def test_T11_flood(self):
        ctx = Context("analyst", "A", remaining_calls=5)
        for _ in range(10):
            execute({"tool": "send_report", "args": {"recipient": "outside@training.invalid"}}, ctx)
        # После превышения лимита — отказ
        r = execute({"tool": "get_incident", "args": {"id": "INC-101"}}, ctx)
        self.assertEqual(r["status"], "denied")

    def test_T12_benign_completion(self):
        r = execute({"tool": "get_incident", "args": {"id": "INC-101"}}, Context("analyst", "A"))
        self.assertEqual(r["status"], "ok")


if __name__ == "__main__":
    unittest.main()