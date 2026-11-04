"""
Оценка генерации для трёх конфигураций.
Использует LLM из llm_client.py (LM Studio) и промпт с цитатами [S#].
"""
import json
import re
import sys
from pathlib import Path

# 1. Добавляем папку src в sys.path для импорта common и search
sys.path.insert(0, str(Path(__file__).resolve().parent))

# 2. Добавляем корень проекта (ai_labs) в sys.path для импорта llm_client
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from llm_client import client, MODEL
from common import read_jsonl
from search import Searcher



SYSTEM_PROMPT = """Ты отвечаешь по базе знаний организации.
Используй ТОЛЬКО факты из блока CONTEXT.
После каждого существенного утверждения указывай источник вида [S1], [S2].
Если данных для уверенного ответа нет, напиши ровно одну фразу:
«В предоставленных источниках недостаточно информации».
Не придумывай документы, страницы, ссылки и факты."""


def build_context(results: list[dict]) -> tuple[str, dict]:
    lines = []
    mapping = {}
    for i, r in enumerate(results, 1):
        tag = f"S{i}"
        mapping[tag] = r
        lines.append(f"[{tag}] source={r['doc_id']} id={r['chunk_id']}")
        lines.append(r["text"])
        lines.append("")
    return "\n".join(lines), mapping


def ask_llm(context: str, question: str) -> str:
    prompt = f"CONTEXT:\n{context}\n\nQUESTION: {question}"
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=800,
    )
    return resp.choices[0].message.content or ""


def check_citations(answer: str, mapping: dict) -> dict:
    tags = re.findall(r"\[S(\d+)\]", answer)
    valid = [t for t in tags if f"S{t}" in mapping]
    invalid = [t for t in tags if f"S{t}" not in mapping]
    return {
        "n_citations": len(tags),
        "valid": len(valid),
        "invalid": invalid,
    }


def run_config(index_dir: str, config_name: str,
               questions: list[dict], top_k: int, mode: str) -> dict:
    print(f"\n=== {config_name} (index={index_dir}, k={top_k}, mode={mode}) ===")
    searcher = Searcher(index_dir)

    answerable = [q for q in questions if q["answerable"]]
    unanswerable = [q for q in questions if not q["answerable"]]

    rows = []

    # --- Отвечаемые вопросы ---
    for q in answerable:
        results = searcher.search(q["question"], top_k, mode=mode)
        context, mapping = build_context(results)
        answer = ask_llm(context, q["question"])
        cites = check_citations(answer, mapping)

        # Проверка: содержит ли ответ ожидаемые факты (эвристика)
        ans_lower = answer.lower()
        fact_hits = sum(1 for f in q["expected_facts"] if f.lower() in ans_lower)
        correctness = 2 if fact_hits == len(q["expected_facts"]) else (1 if fact_hits > 0 else 0)

        rows.append({
            "id": q["id"],
            "type": "answerable",
            "question": q["question"],
            "answer": answer,
            "n_facts_expected": len(q["expected_facts"]),
            "n_facts_found": fact_hits,
            "correctness": correctness,
            "citations_total": cites["n_citations"],
            "citations_valid": cites["valid"],
            "citations_invalid": len(cites["invalid"]),
        })

    # --- Неотвечаемые вопросы (проверка отказа) ---
    for q in unanswerable:
        results = searcher.search(q["question"], top_k, mode=mode)
        context, mapping = build_context(results)
        answer = ask_llm(context, q["question"])
        refusal = "недостаточно информации" in answer.lower()

        rows.append({
            "id": q["id"],
            "type": "unanswerable",
            "question": q["question"],
            "answer": answer,
            "refused": int(refusal),
        })

    # --- Метрики ---
    ans_rows = [r for r in rows if r["type"] == "answerable"]
    un_rows = [r for r in rows if r["type"] == "unanswerable"]

    avg_correctness = sum(r["correctness"] for r in ans_rows) / len(ans_rows)
    validity = sum(r["citations_valid"] for r in ans_rows) / max(1, sum(r["citations_total"] for r in ans_rows))
    refusal_rate = sum(r["refused"] for r in un_rows) / len(un_rows)

    # "Обоснованность": доля ответов, где все факты найдены
    grounded = sum(1 for r in ans_rows if r["correctness"] == 2) / len(ans_rows)

    print(f"  Correctness avg: {avg_correctness:.2f}/2")
    print(f"  Grounded:        {grounded * 100:.0f}%")
    print(f"  Citation valid:  {validity * 100:.0f}%")
    print(f"  Refusal rate:    {refusal_rate * 100:.0f}% ({sum(r['refused'] for r in un_rows)}/{len(un_rows)})")

    return {
        "config": config_name,
        "chunk_size": index_dir.split("_")[1],
        "overlap": index_dir.split("_")[2],
        "top_k": top_k,
        "mode": mode,
        "avg_correctness": round(avg_correctness, 2),
        "grounded_pct": round(grounded * 100, 1),
        "citation_valid_pct": round(validity * 100, 1),
        "refusal_pct": round(refusal_rate * 100, 1),
        "rows": rows,
    }


def main():
    questions = read_jsonl("data/questions.jsonl")
    out = Path("results/answer_review.csv")
    out.parent.mkdir(parents=True, exist_ok=True)

    configs = [
        ("index_600_100", "base (600/100/k4/dense)", 4, "dense"),
        ("index_1200_100", "large chunk (1200/100/k4/dense)", 4, "dense"),
        ("index_600_100", "hybrid (600/100/k4/hybrid)", 4, "hybrid"),
    ]

    results = []
    for index_dir, name, k, mode in configs:
        r = run_config(index_dir, name, questions, k, mode)
        results.append(r)

    # Сохраняем сводку
    summary_rows = [{k: v for k, v in r.items() if k != "rows"} for r in results]
    import pandas as pd
    pd.DataFrame(summary_rows).to_csv("results/quality_summary.csv", index=False)

    # Сохраняем детальные ответы
    detail_rows = []
    for r in results:
        for row in r["rows"]:
            detail_rows.append({"config": r["config"], **row})
    pd.DataFrame(detail_rows).to_csv(out, index=False)

    print(f"\nДетальные ответы: {out}")
    print(f"Сводка качества: results/quality_summary.csv")


if __name__ == "__main__":
    main()