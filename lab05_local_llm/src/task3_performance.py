"""
Задание 4. Измерение производительности (5 запусков).
"""

from client import ask, MODEL
from saver import (
    make_run_dir, save_csv, save_json, save_markdown_table,
    save_meta, get_run_meta, log, save_text,
)

PROMPT = "Перечисли 5 принципов информационной безопасности и кратко поясни каждый."
N = 5
MAX_TOKENS = 600


def main():
    run_dir = make_run_dir("task3_performance")
    save_meta(run_dir, get_run_meta(MODEL, {"prompt": PROMPT, "runs": N}))
    log(run_dir, f"Модель: {MODEL}, запросов: {N}")

    responses_dir = run_dir / "responses"
    responses_dir.mkdir(exist_ok=True)

    rows = []
    for i in range(1, N + 1):
        log(run_dir, f"Запуск {i}/{N}...")
        r = ask(PROMPT, temperature=0.3, max_tokens=MAX_TOKENS)
        speed = (r["completion_tokens"] / r["elapsed_s"]
                 if r["completion_tokens"] and r["elapsed_s"] else None)

        row = {
            "run": i,
            "type": "первый" if i == 1 else "повторный",
            "elapsed_s": round(r["elapsed_s"], 3),
            "completion_tokens": r["completion_tokens"],
            "tokens_per_s": round(speed, 2) if speed else None,
            "finish_reason": r["finish_reason"],
        }
        rows.append(row)
        save_text(responses_dir, f"run_{i}.txt", r["text"])
        log(run_dir, f"  → {row['elapsed_s']} с, "
                     f"{row['completion_tokens']} ток., "
                     f"{row['tokens_per_s']} ток/с, "
                     f"{row['finish_reason']}")

    repeats = [r["elapsed_s"] for r in rows[1:]]
    avg_repeats = round(sum(repeats) / len(repeats), 3) if repeats else None
    first = rows[0]["elapsed_s"]
    diff = round(first - avg_repeats, 3) if avg_repeats else None

    summary = {
        "model": MODEL, "prompt": PROMPT,
        "first_run_s": first, "avg_repeats_s": avg_repeats,
        "difference_s": diff, "runs": rows,
    }

    save_csv(run_dir, "performance.csv", rows)
    save_markdown_table(run_dir, "performance.md", rows,
                        title="Задание 4. Производительность")
    save_json(run_dir, "performance.json", summary)
    log(run_dir, f"Первый: {first} с | Среднее повторных: {avg_repeats} с | "
                 f"Разница: {diff} с")


if __name__ == "__main__":
    main()