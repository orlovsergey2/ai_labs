"""
Задание 7. Сравнение двух локальных моделей.
"""

import re

from client import ask, extract_json, CANDIDATES
from saver import (
    make_run_dir, save_text, save_json, save_csv,
    save_markdown_table, save_meta, get_run_meta, log,
)

EVENT_TEXT = "пять неуспешных входов, затем успешный вход с нового IP"

PROMPTS = [
    ("01_factual",
     "Объясни в 5 предложениях разницу между хэшированием и шифрованием.",
     400),
    ("02_summary",
     "Суммаризируй текст в 3 пунктах: "
     "NGFW анализирует приложения и угрозы, фильтрует трафик по правилам, "
     "работает на сетевом и прикладном уровнях.",
     300),
    ("03_classification",
     "Определи категорию события: "
     f"«{EVENT_TEXT}». "
     "Ответ: норма / подозрительно / инцидент и краткое объяснение.",
     500),
    ("04_json",
     "Верни строго JSON без пояснений и без markdown с полями "
     "risk_level, reason, recommended_action для события: "
     f"«{EVENT_TEXT}».",
     400),
    ("05_code",
     "Напиши функцию Python, проверяющую, содержит ли строка IPv4-адрес. "
     "Приведи код и краткое объяснение.",
     900),
]


def slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)


def main():
    if len(CANDIDATES) < 2:
        raise SystemExit(
            "Для сравнения нужно ≥2 модели. "
            "Добавьте вторую в LLM_CANDIDATES в .env."
        )

    models = CANDIDATES[:2]
    model_a, model_b = models[0], models[1]

    run_dir = make_run_dir("task6_compare")
    save_meta(run_dir, get_run_meta(
        model=model_a,
        extra={"models": models,
               "prompts": [p[0] for p in PROMPTS],
               "event": EVENT_TEXT},
    ))
    log(run_dir, f"Сравниваем: {model_a} vs {model_b}")

    detail: dict[str, list[dict]] = {model_a: [], model_b: []}

    for m in models:
        m_dir = run_dir / slug(m)
        m_dir.mkdir(exist_ok=True)
        log(run_dir, f"\n=== {m} ===")

        for name, prompt, max_tokens in PROMPTS:
            r = ask(prompt, model=m, temperature=0.3, max_tokens=max_tokens)
            save_text(m_dir, f"{name}.txt", r["text"])

            item = {
                "model": m,
                "prompt_name": name,
                "elapsed_s": round(r["elapsed_s"], 3),
                "completion_tokens": r["completion_tokens"],
                "finish_reason": r["finish_reason"],
                "tokens_per_s": (
                    round(r["completion_tokens"] / r["elapsed_s"], 2)
                    if r["completion_tokens"] and r["elapsed_s"] else None
                ),
                "response": r["text"],
            }

            # Для JSON-промпта пробуем извлечь структуру
            if name == "04_json":
                parsed = extract_json(r["text"])
                item["parsed_json"] = parsed
                item["json_ok"] = parsed is not None

            detail[m].append(item)
            log(run_dir, f"  [{name}] {item['elapsed_s']} с, "
                         f"{item['tokens_per_s']} ток/с, "
                         f"{item['finish_reason']}")

    def avg_time(items):
        vals = [x["elapsed_s"] for x in items]
        return round(sum(vals) / len(vals), 3) if vals else None

    def avg_speed(items):
        vals = [x["tokens_per_s"] for x in items if x["tokens_per_s"]]
        return round(sum(vals) / len(vals), 2) if vals else None

    def json_ok(items):
        for x in items:
            if x["prompt_name"] == "04_json":
                return "да" if x.get("json_ok") else "нет"
        return "—"

    rows = [
        {"Критерий": "Модель",
         "Модель A": model_a, "Модель B": model_b},
        {"Критерий": "Среднее время, с",
         "Модель A": avg_time(detail[model_a]),
         "Модель B": avg_time(detail[model_b])},
        {"Критерий": "Среднее ток/с",
         "Модель A": avg_speed(detail[model_a]),
         "Модель B": avg_speed(detail[model_b])},
        {"Критерий": "JSON извлечён (04_json)",
         "Модель A": json_ok(detail[model_a]),
         "Модель B": json_ok(detail[model_b])},
    ]

    save_csv(run_dir, "compare.csv", rows)
    save_markdown_table(run_dir, "compare.md", rows,
                        title="Задание 7. Сравнение моделей")
    save_json(run_dir, "compare.json", {
        "models": models, "summary": rows, "detail": detail,
    })
    log(run_dir, "Готово.")


if __name__ == "__main__":
    main()