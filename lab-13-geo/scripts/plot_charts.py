"""
Построение диаграмм для отчёта по ЛР №13.
Использует matplotlib (pip install matplotlib).
"""
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
SUMMARY_FILE = BASE_DIR / "results" / "summary.csv"
CHARTS_DIR = BASE_DIR / "results" / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)


def read_summary():
    with open(SUMMARY_FILE, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def safe_float(val):
    """Преобразует 'н/д' в 0 для графиков."""
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


def plot_mention_vs_citation(data):
    """График 1: Сравнение Mention Rate и Own Citation Rate по системам."""
    # Берем строки "ИТОГО"
    totals = [row for row in data if row["intent"] == "ИТОГО"]
    systems = [row["system"] for row in totals]

    mention_rates = [safe_float(row["mention_%"]) for row in totals]
    citation_rates = [safe_float(row["own_citation_%"]) for row in totals]

    x = np.arange(len(systems))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 6))
    bars1 = ax.bar(x - width / 2, mention_rates, width, label='Mention Rate, %', color='#4A90E2')
    bars2 = ax.bar(x + width / 2, citation_rates, width, label='Own Citation Rate, %', color='#E24A4A')

    ax.set_ylabel('Проценты (%)', fontsize=12)
    ax.set_title('Упоминание бренда и цитирование официального сайта', fontsize=14)
    ax.set_xticks(x)
    ax.set_xticklabels(systems, fontsize=12)
    ax.set_ylim(0, 100)
    ax.legend(fontsize=11)
    ax.grid(axis='y', alpha=0.3)

    # Подписи значений
    for bars in (bars1, bars2):
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height}%',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', fontsize=10)

    plt.tight_layout()
    out_path = CHARTS_DIR / "mention_vs_citation.png"
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"[OK] График сохранён: {out_path}")


def plot_false_claims(data):
    """График 2: Доля ложных фактов по системам и типам запросов."""
    # Исключаем ИТОГО
    filtered = [row for row in data if row["intent"] != "ИТОГО"]
    systems = sorted(list(set(row["system"] for row in filtered)))
    intents = ["брендовый", "информационный", "коммерческий", "риски"]

    # Формируем матрицу данных
    matrix = {s: [] for s in systems}
    for s in systems:
        for intent in intents:
            found = [r for r in filtered if r["system"] == s and r["intent"] == intent]
            if found:
                matrix[s].append(safe_float(found[0]["false_claim_%"]))
            else:
                matrix[s].append(0.0)

    x = np.arange(len(intents))
    width = 0.35
    fig, ax = plt.subplots(figsize=(12, 6))

    if len(systems) == 2:
        bars1 = ax.bar(x - width / 2, matrix[systems[0]], width, label=systems[0], color='#4A90E2')
        bars2 = ax.bar(x + width / 2, matrix[systems[1]], width, label=systems[1], color='#E24A4A')

        # Подписи
        for bars in (bars1, bars2):
            for bar in bars:
                height = bar.get_height()
                if height > 0:
                    ax.annotate(f'{height}%',
                                xy=(bar.get_x() + bar.get_width() / 2, height),
                                xytext=(0, 3), textcoords="offset points",
                                ha='center', va='bottom', fontsize=10)
    else:
        for i, s in enumerate(systems):
            ax.bar(x + (i - len(systems) / 2) * width, matrix[s], width, label=s)

    ax.set_ylabel('False Claim Rate (%)', fontsize=12)
    ax.set_title('Доля ложных фактов по типам запросов', fontsize=14)
    ax.set_xticks(x)
    ax.set_xticklabels(intents, fontsize=11)
    ax.set_ylim(0, 100)
    ax.legend(fontsize=11)
    ax.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    out_path = CHARTS_DIR / "false_claims.png"
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"[OK] График сохранён: {out_path}")


if __name__ == "__main__":
    if not SUMMARY_FILE.exists():
        print(f"[ОШИБКА] Файл {SUMMARY_FILE} не найден. Сначала запустите geo_audit.py.")
    else:
        data = read_summary()
        plot_mention_vs_citation(data)
        plot_false_claims(data)
        print("Готово! Проверьте папку results/charts/")