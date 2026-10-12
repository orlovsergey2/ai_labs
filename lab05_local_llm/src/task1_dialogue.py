"""
Задание 2. Первый локальный диалог. 5 тестовых запросов.
"""

from client import ask, extract_json, MODEL
from saver import (
    make_run_dir, save_text, save_json, save_meta, get_run_meta, log,
)

PROMPTS = [
    ("01_factual",
     "Объясни в 5 предложениях разницу между хэшированием и шифрованием."),
    ("02_summary",
     "Суммаризируй следующий текст в 3 пунктах: "
     "Межсетевой экран фильтрует трафик по правилам. "
     "Он может работать на сетевом и прикладном уровнях. "
     "Современные NGFW дополнительно анализируют приложения и угрозы."),
    ("03_classification",
     "Определи категорию события: «пять неуспешных входов, затем успешный вход "
     "с нового IP». Ответ: норма / подозрительно / инцидент и краткое объяснение."),
    ("04_json",
     "Верни строго JSON без пояснений и markdown с полями "
     "risk_level, reason, recommended_action для события: "
     "«пять неуспешных входов, затем успешный вход с нового IP»."),
    ("05_code",
     "Напиши функцию Python, проверяющую, содержит ли строка IPv4-адрес. "
     "Приведи код и краткое объяснение."),
]

# Лимиты токенов под каждый тип запроса
MAX_TOKENS = {
    "01_factual": 400,
    "02_summary": 300,
    "03_classification": 500,
    "04_json": 400,
    "05_code": 900,   # код + объяснение
}


def main():
    run_dir = make_run_dir("task1_dialogue")
    save_meta(run_dir, get_run_meta(MODEL))
    log(run_dir, f"Модель: {MODEL}")

    all_results = []
    md_lines = ["# Задание 2. Тестовые запросы\n", f"**Модель:** `{MODEL}`\n"]

    for name, prompt in PROMPTS:
        log(run_dir, f"[{name}] отправка запроса...")
        r = ask(prompt, temperature=0.3, max_tokens=MAX_TOKENS[name])

        item = {
            "name": name,
            "prompt": prompt,
            "response": r["text"],
            "elapsed_s": round(r["elapsed_s"], 3),
            "completion_tokens": r["completion_tokens"],
            "finish_reason": r["finish_reason"],
            "tokens_per_s": (
                round(r["completion_tokens"] / r["elapsed_s"], 2)
                if r["completion_tokens"] and r["elapsed_s"] else None
            ),
        }

        # Для JSON-промпта пробуем извлечь структуру
        if name == "04_json":
            parsed = extract_json(r["text"])
            item["parsed_json"] = parsed
            item["json_ok"] = parsed is not None

        all_results.append(item)
        save_text(run_dir, f"{name}.txt", r["text"])

        md_lines.append(f"\n## {name}\n")
        md_lines.append(f"**Промпт:** {prompt}\n")
        md_lines.append(
            f"**Время:** {item['elapsed_s']} с | "
            f"**Токенов:** {item['completion_tokens']} | "
            f"**Скорость:** {item['tokens_per_s']} ток/с | "
            f"**finish_reason:** {item['finish_reason']}\n"
        )
        if name == "04_json":
            md_lines.append(
                f"**JSON извлечён:** {'да' if item['json_ok'] else 'нет'}\n"
            )
        md_lines.append("**Ответ:**\n")
        md_lines.append("```\n" + r["text"] + "\n```\n")

        log(run_dir, f"[{name}] готово за {item['elapsed_s']} с, "
                     f"finish_reason={item['finish_reason']}")

    save_json(run_dir, "responses.json", all_results)
    save_text(run_dir, "responses.md", "\n".join(md_lines))
    log(run_dir, "Все результаты сохранены.")


if __name__ == "__main__":
    main()