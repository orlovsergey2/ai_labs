"""ЛР № 13. Подсчёт показателей GEO-аудита из ручной разметки."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

# Определяем пути относительно самого скрипта
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "responses.csv"
RESULTS_DIR = BASE_DIR / "results"
SUMMARY_FILE = RESULTS_DIR / "summary.csv"

REQUIRED = {
    "query_id", "intent", "system", "run", "status",
    "brand_mentioned", "brand_cited", "claims_true",
    "claims_false", "claims_unknown",
}

def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or REQUIRED - set(reader.fieldnames):
            raise ValueError("Нет столбцов: " + ", ".join(sorted(REQUIRED - set(reader.fieldnames or []))))
        rows = list(reader)
        if not rows:
            raise ValueError("Таблица пуста")

        for idx, row in enumerate(rows, start=2):
            if row["status"] not in {"ok", "error", "unavailable"}:
                raise ValueError(f"Строка {idx}: неверный status")
            if row["status"] == "ok":
                for flag in ("brand_mentioned", "brand_cited"):
                    if row[flag] not in {"0", "1"}:
                        raise ValueError(f"Строка {idx}: {flag} должен быть 0 или 1")
                for field in ("claims_true", "claims_false", "claims_unknown"):
                    value = row[field]
                    if not value.isdigit():
                        raise ValueError(f"Строка {idx}: {field} не число")
        return rows

def safe_pct(numerator, denominator):
    return round(100 * numerator / denominator, 1) if denominator else "н/д"

def calculate(rows):
    groups = defaultdict(list)
    seen = set()

    for row in rows:
        key = (row["query_id"], row["system"], row["run"])
        if key in seen:
            raise ValueError(f"Повтор уникального измерения: {key}")
        seen.add(key)
        groups[(row["system"], row["intent"])].append(row)
        groups[(row["system"], "ИТОГО")].append(row)

    result = []
    for (system, intent), block in sorted(groups.items()):
        ok = [r for r in block if r["status"] == "ok"]
        counts = {c: sum(int(r[c]) for r in ok) for c in ("claims_true", "claims_false", "claims_unknown")}
        inspected = sum(counts.values())

        result.append({
            "system": system, "intent": intent,
            "attempts": len(block), "answered": len(ok),
            "completion_%": safe_pct(len(ok), len(block)),
            "mention_%": safe_pct(sum(int(r["brand_mentioned"]) for r in ok), len(ok)),
            "own_citation_%": safe_pct(sum(int(r["brand_cited"]) for r in ok), len(ok)),
            "verified_claim_%": safe_pct(counts["claims_true"], inspected),
            "false_claim_%": safe_pct(counts["claims_false"], inspected),
        })
    return result

def main():
    # Берем путь из аргумента, если он есть, иначе используем стандартный
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_FILE

    if not src.exists():
        print(f"[ОШИБКА] Файл не найден: {src}")
        print("Убедитесь, что data/responses.csv существует.")
        sys.exit(1)

    summary = calculate(read_rows(src))

    RESULTS_DIR.mkdir(exist_ok=True)
    with open(SUMMARY_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    for row in summary:
        if row["intent"] == "ИТОГО":
            print(row)
    print(f"Файл {SUMMARY_FILE} записан. Интерпретируйте сегменты отдельно!")

if __name__ == "__main__":
    main()