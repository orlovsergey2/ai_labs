"""
Индивидуальное задание. Классификация событий ИБ.
"""

import json

from client import ask, extract_json, MODEL
from saver import (
    make_run_dir, save_text, save_json, save_meta, get_run_meta, log,
)

SYSTEM = (
    "Ты — аналитик SOC. Классифицируй событие ИБ. "
    "Отвечай строго JSON без пояснений и без markdown. "
    "Все поля — строки, кроме risk_level. "
    "risk_level принимает только значения: low, medium, high. "
    "Формат ответа: "
    '{"risk_level": "...", "category": "...", '
    '"reason": "...", "recommended_action": "..."}'
)

EVENTS = [
    "Пять неуспешных входов, затем успешный вход с нового IP.",
    "Пользователь скачал 2 ГБ данных в нерабочее время.",
    "Обычный вход сотрудника в 9:00 с рабочего ноутбука.",
    "Обнаружено подключение к известному C2-домену.",
]


def classify(event: str) -> tuple[dict | None, str, float]:
    prompt = f"Событие: {event}"
    r = ask(prompt, system=SYSTEM, temperature=0.1, max_tokens=400)
    raw = r["text"]
    parsed = extract_json(raw)
    return parsed, raw, r["elapsed_s"]


def main():
    run_dir = make_run_dir("individual_task")
    save_meta(run_dir, get_run_meta(MODEL, {"events_count": len(EVENTS)}))
    log(run_dir, f"Модель: {MODEL}")

    results = []
    md_lines = ["# Индивидуальное задание. Классификация событий ИБ\n",
                f"**Модель:** `{MODEL}`\n"]

    for i, ev in enumerate(EVENTS, 1):
        log(run_dir, f"[{i}] {ev[:60]}...")
        parsed, raw, elapsed = classify(ev)
        save_text(run_dir, f"{i:02d}_raw.txt", raw)

        ok = parsed is not None
        if ok:
            parsed["_elapsed_s"] = round(elapsed, 3)

        results.append({
            "event": ev,
            "result": parsed if ok else {"error": "json_not_parsed"},
            "raw": raw,
            "elapsed_s": round(elapsed, 3),
            "json_ok": ok,
        })

        md_lines.append(f"\n## Событие {i}\n")
        md_lines.append(f"**Вход:** {ev}\n")
        md_lines.append(f"**Время:** {round(elapsed, 3)} с | "
                        f"**JSON извлечён:** {'да' if ok else 'нет'}\n")
        md_lines.append("**Результат:**\n")
        if ok:
            md_lines.append("```json\n" +
                            json.dumps(parsed, ensure_ascii=False, indent=2) +
                            "\n```\n")
        else:
            md_lines.append("```\n" + raw + "\n```\n")
        log(run_dir, f"  → json_ok={ok}, "
                     f"risk={parsed.get('risk_level') if ok else '—'}, "
                     f"category={parsed.get('category') if ok else '—'}")

    save_json(run_dir, "events.json", {"model": MODEL, "events": results})
    save_text(run_dir, "events.md", "\n".join(md_lines))
    log(run_dir, "Готово.")


if __name__ == "__main__":
    main()