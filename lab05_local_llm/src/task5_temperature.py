"""
Задание 6. Влияние температуры.
"""

from client import ask, MODEL
from saver import (
    make_run_dir, save_text, save_json, save_meta, get_run_meta, log,
)

PROMPT = ("Придумай короткую историю (3–4 предложения) про аналитика SOC, "
          "который обнаружил аномалию в логах.")

TEMPERATURES = [
    (0.1, "низкая"),
    (0.7, "средняя"),
    (1.3, "высокая"),
]


def main():
    run_dir = make_run_dir("task5_temperature")
    save_meta(run_dir, get_run_meta(MODEL, {"prompt": PROMPT}))
    log(run_dir, f"Модель: {MODEL}")

    results = []
    md_lines = ["# Задание 6. Влияние температуры\n",
                f"**Модель:** `{MODEL}`\n",
                f"**Промпт:** {PROMPT}\n"]

    for temp, label in TEMPERATURES:
        log(run_dir, f"Температура {temp} ({label})...")
        r = ask(PROMPT, temperature=temp, max_tokens=400)
        item = {
            "temperature": temp,
            "label": label,
            "response": r["text"],
            "elapsed_s": round(r["elapsed_s"], 3),
            "completion_tokens": r["completion_tokens"],
            "finish_reason": r["finish_reason"],
        }
        results.append(item)
        save_text(run_dir, f"temp_{temp}.txt", r["text"])

        md_lines.append(f"\n## Температура {temp} ({label})\n")
        md_lines.append(f"**Время:** {item['elapsed_s']} с | "
                        f"**finish_reason:** {item['finish_reason']}\n")
        md_lines.append("```\n" + r["text"] + "\n```\n")

    save_json(run_dir, "temperature.json", {
        "model": MODEL, "prompt": PROMPT, "results": results,
    })
    save_text(run_dir, "responses.md", "\n".join(md_lines))
    log(run_dir, "Готово.")


if __name__ == "__main__":
    main()