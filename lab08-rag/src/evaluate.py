"""
Оценка качества RAG: Recall@k, MRR, корректные отказы.
Сохранение прогонов (runs.jsonl) и сводки (summary.csv).

Запуск:
    python evaluate.py                # TOP_K из .env
    python evaluate.py 2 4 8          # несколько k подряд
"""

import csv
import json
import sys

from config import QUESTIONS_PATH, RUNS_PATH, SUMMARY_PATH, TOP_K
from rag import rag_answer, save_run


def load_questions(path):
    questions = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                questions.append(json.loads(line))
    return questions


def recall_at_k(retrieved_ids, gold_ids, k):
    if not gold_ids:
        return None  # неприменимо для «нет ответа»
    top = retrieved_ids[:k]
    return 1.0 if any(g in top for g in gold_ids) else 0.0


def reciprocal_rank(retrieved_ids, gold_ids):
    if not gold_ids:
        return None
    for rank, cid in enumerate(retrieved_ids, start=1):
        if cid in gold_ids:
            return 1.0 / rank
    return 0.0


def run_for_k(k: int):
    questions = load_questions(QUESTIONS_PATH)
    print(f"\n=== k = {k} | вопросов: {len(questions)} ===")

    recalls, rrs, times = [], [], []
    refusal_total, refusal_ok = 0, 0

    # Новые счётчики по цитированию
    cite_valid, cite_invalid = 0, 0
    coverage_sum, cov_n = 0.0, 0
    n_with_invalid = 0

    for q in questions:
        result = rag_answer(q["question"], k=k)
        save_run(result)

        retrieved_ids = [r["chunk_id"] for r in result["retrieved"]]
        gold_ids = q.get("gold_chunk_ids", [])

        r_at_k = recall_at_k(retrieved_ids, gold_ids, k)
        rr = reciprocal_rank(retrieved_ids, gold_ids)
        if r_at_k is not None:
            recalls.append(r_at_k)
        if rr is not None:
            rrs.append(rr)
        times.append(result["elapsed_s"])

        if not q.get("answerable", True):
            refusal_total += 1
            if "недостаточно информации" in result["answer"].lower():
                refusal_ok += 1

        # --- Проверка цитирования ---
        c = result["citations"]
        cite_valid += c["n_citations_unique"] - len(c["citations_invalid"])
        cite_invalid += len(c["citations_invalid"])
        if c["has_invalid_citations"]:
            n_with_invalid += 1
        if not c["is_refusal"]:
            coverage_sum += c["citation_coverage"]
            cov_n += 1

    summary = {
        "k": k,
        "n_questions": len(questions),
        "recall_at_k": round(sum(recalls) / len(recalls), 3) if recalls else 0.0,
        "mrr": round(sum(rrs) / len(rrs), 3) if rrs else 0.0,
        "avg_time_s": round(sum(times) / len(times), 2),
        "refusal_rate": round(refusal_ok / refusal_total, 3) if refusal_total else 0.0,
        # --- метрики цитирования ---
        "citations_valid": cite_valid,
        "citations_invalid": cite_invalid,
        "answers_with_invalid_citations": n_with_invalid,
        "avg_citation_coverage": round(coverage_sum / cov_n, 3) if cov_n else 0.0,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main():
    ks = [int(x) for x in sys.argv[1:]] or [TOP_K]
    summaries = [run_for_k(k) for k in ks]

    with open(SUMMARY_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0].keys()))
        writer.writeheader()
        writer.writerows(summaries)

    print(f"\nСводка сохранена: {SUMMARY_PATH}")
    print(f"Прогоны сохранены: {RUNS_PATH}")


if __name__ == "__main__":
    main()