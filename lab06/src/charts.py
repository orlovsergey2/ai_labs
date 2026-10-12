"""
Построение графиков из сохранённых CSV.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
CHARTS = RESULTS / "charts"
CHARTS.mkdir(exist_ok=True)


def main():
    df = pd.read_csv(RESULTS / "raw_results.csv")
    agg_type = pd.read_csv(RESULTS / "summary_by_type.csv")
    main_df = df[df["tag"] == "main"]

    # 1. Качество по типам заданий
    fig, ax = plt.subplots(figsize=(8, 5))
    pivot = agg_type.pivot(index="type", columns="provider", values="avg_score")
    pivot.plot(kind="bar", ax=ax, color=["#1f77b4", "#ff7f0e"])
    ax.set_title("Качество по типам заданий")
    ax.set_ylabel("средняя оценка, 0–2")
    ax.set_ylim(0, 2.1)
    ax.grid(axis="y", alpha=0.3)
    plt.xticks(rotation=15)
    plt.tight_layout()
    fig.savefig(CHARTS / "quality_by_type.png", dpi=120)
    plt.close(fig)

    # 2. Распределение полной задержки
    fig, ax = plt.subplots(figsize=(7, 5))
    data = [main_df[main_df["provider"] == p]["latency_s"].dropna().values
            for p in ("cloud", "local")]
    ax.boxplot(data, tick_labels=["cloud", "local"])   # ← исправлено
    ax.set_ylabel("с")
    ax.set_title("Распределение полной задержки")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(CHARTS / "latency_distribution.png", dpi=120)
    plt.close(fig)

    # 3. Время первого токена (TTFT)
    fig, ax = plt.subplots(figsize=(7, 5))
    data = [main_df[main_df["provider"] == p]["ttft_s"].dropna().values
            for p in ("cloud", "local")]
    ax.boxplot(data, tick_labels=["cloud", "local"])   # ← исправлено
    ax.set_ylabel("с")
    ax.set_title("Время первого токена (TTFT)")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(CHARTS / "ttft.png", dpi=120)
    plt.close(fig)

    print(f"Графики сохранены в {CHARTS}")


if __name__ == "__main__":
    main()