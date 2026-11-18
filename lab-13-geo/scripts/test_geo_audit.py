import unittest
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo_audit import read_rows, calculate, safe_pct


class TestGeoAudit(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(__file__).resolve().parent.parent / "data"
        self.test_csv = self.temp_dir / "test_responses.csv"

    def tearDown(self):
        if self.test_csv.exists():
            self.test_csv.unlink()

    def write_csv(self, content):
        self.test_csv.write_text(content, encoding="utf-8")

    def test_1_valid_csv(self):
        """Тест 1: Запуск на учебном примере (корректный CSV)"""
        content = (
            "query_id,intent,system,run,status,brand_mentioned,brand_cited,claims_true,claims_false,claims_unknown\n"
            "N01,брендовый,Поиск_A,1,ok,1,1,2,0,0\n"
            "N01,брендовый,Поиск_B,1,ok,1,0,1,1,0\n"
        )
        self.write_csv(content)
        rows = read_rows(self.test_csv)
        summary = calculate(rows)
        self.assertTrue(any(r["intent"] == "ИТОГО" for r in summary))

    def test_2_missing_query_id(self):
        """Тест 2: Удалить столбец query_id (должна быть ошибка)"""
        content = (
            "intent,system,run,status,brand_mentioned,brand_cited,claims_true,claims_false,claims_unknown\n"
            "брендовый,Поиск_A,1,ok,1,1,2,0,0\n"
        )
        self.write_csv(content)
        with self.assertRaises(ValueError) as context:
            read_rows(self.test_csv)
        self.assertIn("Нет столбцов: query_id", str(context.exception))

    def test_3_duplicate(self):
        """Тест 3: Дубликат (query_id, system, run)"""
        content = (
            "query_id,intent,system,run,status,brand_mentioned,brand_cited,claims_true,claims_false,claims_unknown\n"
            "N01,брендовый,Поиск_A,1,ok,1,1,2,0,0\n"
            "N01,брендовый,Поиск_A,1,ok,1,1,2,0,0\n"
        )
        self.write_csv(content)
        rows = read_rows(self.test_csv)
        with self.assertRaises(ValueError) as context:
            calculate(rows)
        self.assertIn("Повтор уникального измерения", str(context.exception))

    def test_4_unavailable(self):
        """Тест 4: Запись status=unavailable учитывается как попытка"""
        content = (
            "query_id,intent,system,run,status,brand_mentioned,brand_cited,claims_true,claims_false,claims_unknown\n"
            "N01,брендовый,Поиск_A,1,unavailable,,, , ,\n"
        )
        self.write_csv(content)
        rows = read_rows(self.test_csv)
        summary = calculate(rows)
        self.assertEqual(summary[0]["attempts"], 1)
        self.assertEqual(summary[0]["answered"], 0)

    def test_5_no_successful_answers(self):
        """Тест 5: Группа без успешных ответов (должно быть н/д)"""
        self.assertEqual(safe_pct(0, 0), "н/д")


if __name__ == "__main__":
    unittest.main()