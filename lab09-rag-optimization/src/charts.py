"""
Графики для отчёта ЛР9:
1. Метрики поиска от размера фрагмента.
2. Качество ответа vs средний размер контекста.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


FIG_DIR = Path("figures")
FIG_DIR.mkdir(exist_ok=True)


def plot_metric_by_chunk_size(summary_csv: str):
    df = pd.read_csv(summary_csv)

    # Только dense, k=4, overlap=100 — разные chunk_size
    sub = df[(df["mode"] == "dense") & (df["overlap"] == 100) & (df["top_k"] == 4)]
    sub = sub.sort_values("chunk_size")

    fig, ax1 = plt.subplots(figsize=(8, 5))
    ax1.plot(sub["chunk_size"], sub["hit_at_k"], marker="o", label="Hit@4")
    ax1.plot(sub["chunk_size"], sub["recall_at_k"], marker="s", label="Recall@4")
    ax1.plot(sub["chunk_size"], sub["mrr"], marker="^", label="MRR")
    ax1.set_xlabel("Размер фрагмента, символов")
    ax1.set_ylabel("Значение метрики")
    ax1.set_ylim(0, 1.05)
    ax1.grid(True, alpha=0.3)
    ax1.legend()
    ax1.set_title("Метрики поиска vs chunk_size (overlap=100, k=4, dense)")

    out = FIG_DIR / "metric_by_chunk_size.png"
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"Сохранено: {out}")


def plot_quality_vs_context(summary_csv: str, quality_csv: str):
    search = pd.read_csv(summary_csv)
    quality = pd.read_csv(quality_csv)

    # Сводим: для каждой конфигурации из quality — средний контекст из search
    def find_context(row):
        sub = search[
            (search["chunk_size"] == int(row["chunk_size"]))
            & (search["overlap"] == int(row["overlap"]))
            & (search["top_k"] == int(row["top_k"]))
            & (search["mode"] == row["mode"])
        ]
        return sub["avg_context_chars"].iloc[0] if len(sub) else None

    quality["avg_context"] = quality.apply(find_context, axis=1)
    quality = quality.dropna(subset=["avg_context"])

    fig, ax = plt.subplots(figsize=(8, 5))
    for _, r in quality.iterrows():
        ax.scatter(r["avg_context"], r["avg_correctness"], s=100,
                   label=r["config"])
        ax.annotate(r["config"],
                    (r["avg_context"], r["avg_correctness"]),
                    textcoords="offset points", xytext=(5, 5), fontsize=8)

    ax.set_xlabel("Средний размер контекста, символов")
    ax.set_ylabel("Средняя корректность ответа (0–2)")
    ax.set_title("Качество ответа vs объём контекста")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")

    out = FIG_DIR / "quality_vs_context.png"
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"Сохранено: {out}")


if __name__ == "__main__":
    plot_metric_by_chunk_size("results/summary.csv")
    plot_quality_vs_context("results/summary.csv", "results/quality_summary.csv")