"""
Оценка качества поиска: Precision@k, Recall@k, MRR для семантического
поиска и ключевой базовой линии.

Сохранение:
  results/search_results.csv
  results/baseline_results.csv
  results/metrics.json
"""

import json
import time

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

from config import (
    CORPUS_PATH, QUERIES_PATH, RESULTS, MODEL_NAME,
    QUERY_PREFIX, PASSAGE_PREFIX, TOP_K,
)
from baseline import tokenize_ru


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def precision_at_k(hits, k):
    return len(hits) / k if k else 0.0


def recall_at_k(hits, relevant):
    return len(hits) / len(relevant) if relevant else 0.0


def mrr_for_query(retrieved_ids, relevant):
    """1 / rank первого релевантного."""
    for rank, rid in enumerate(retrieved_ids, start=1):
        if rid in relevant:
            return 1.0 / rank
    return 0.0


def run_semantic(queries, docs, k=TOP_K):
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    doc_texts = [PASSAGE_PREFIX + d["text"] for d in docs]
    doc_vecs = model.encode(doc_texts, normalize_embeddings=True,
                            convert_to_numpy=True, show_progress_bar=False)

    rows = []
    per_query = []

    for q in queries:
        t0 = time.perf_counter()
        qv = model.encode([QUERY_PREFIX + q["query"]],
                          normalize_embeddings=True,
                          convert_to_numpy=True)[0]
        scores = doc_vecs @ qv
        order = np.argsort(scores)[::-1][:k]
        dt_ms = (time.perf_counter() - t0) * 1000

        retrieved_ids = [docs[i]["id"] for i in order]
        hits = [rid for rid in retrieved_ids if rid in q["relevant"]]
        per_query.append({
            "query_id": q["id"],
            "query": q["query"],
            "retrieved": retrieved_ids,
            "top1": retrieved_ids[0] if retrieved_ids else None,
            "first_relevant_rank": next(
                (i for i, rid in enumerate(retrieved_ids, 1)
                 if rid in q["relevant"]), None),
            "precision_at_k": precision_at_k(hits, k),
            "recall_at_k": recall_at_k(hits, q["relevant"]),
            "mrr": mrr_for_query(retrieved_ids, q["relevant"]),
            "latency_ms": round(dt_ms, 3),
        })
        for rank, rid in enumerate(retrieved_ids, 1):
            doc = next(d for d in docs if d["id"] == rid)
            rows.append({
                "method": "semantic",
                "query_id": q["id"],
                "rank": rank,
                "doc_id": rid,
                "score": float(scores[order[rank - 1]]),
                "text": doc["text"],
                "category": doc["category"],
            })
    return per_query, rows


def run_baseline(queries, docs, k=TOP_K):
    texts = [d["text"] for d in docs]
    vec = TfidfVectorizer(tokenizer=tokenize_ru, token_pattern=None)
    matrix = vec.fit_transform(texts)

    rows = []
    per_query = []
    for q in queries:
        t0 = time.perf_counter()
        qv = vec.transform([q["query"]])
        scores = (matrix @ qv.T).toarray().ravel()
        order = np.argsort(scores)[::-1][:k]
        dt_ms = (time.perf_counter() - t0) * 1000

        retrieved_ids = [docs[i]["id"] for i in order]
        hits = [rid for rid in retrieved_ids if rid in q["relevant"]]
        per_query.append({
            "query_id": q["id"],
            "query": q["query"],
            "retrieved": retrieved_ids,
            "top1": retrieved_ids[0] if retrieved_ids else None,
            "first_relevant_rank": next(
                (i for i, rid in enumerate(retrieved_ids, 1)
                 if rid in q["relevant"]), None),
            "precision_at_k": precision_at_k(hits, k),
            "recall_at_k": recall_at_k(hits, q["relevant"]),
            "mrr": mrr_for_query(retrieved_ids, q["relevant"]),
            "latency_ms": round(dt_ms, 3),
        })
        for rank, rid in enumerate(retrieved_ids, 1):
            doc = next(d for d in docs if d["id"] == rid)
            rows.append({
                "method": "baseline_tfidf",
                "query_id": q["id"],
                "rank": rank,
                "doc_id": rid,
                "score": float(scores[order[rank - 1]]),
                "text": doc["text"],
                "category": doc["category"],
            })
    return per_query, rows


def summarize(per_query):
    return {
        "precision_at_k": round(float(np.mean([r["precision_at_k"] for r in per_query])), 4),
        "recall_at_k": round(float(np.mean([r["recall_at_k"] for r in per_query])), 4),
        "mrr": round(float(np.mean([r["mrr"] for r in per_query])), 4),
        "avg_latency_ms": round(float(np.mean([r["latency_ms"] for r in per_query])), 3),
    }


def main():
    docs = load_jsonl(CORPUS_PATH)
    queries = load_jsonl(QUERIES_PATH)
    print(f"Документов: {len(docs)}, запросов: {len(queries)}")

    print("\n--- Семантический поиск ---")
    sem_per_q, sem_rows = run_semantic(queries, docs)
    sem_summary = summarize(sem_per_q)
    print(json.dumps(sem_summary, ensure_ascii=False, indent=2))

    print("\n--- Базовая линия (TF-IDF) ---")
    base_per_q, base_rows = run_baseline(queries, docs)
    base_summary = summarize(base_per_q)
    print(json.dumps(base_summary, ensure_ascii=False, indent=2))

    # Сохранение результатов
    pd.DataFrame(sem_rows).to_csv(RESULTS / "search_results.csv",
                                  index=False, encoding="utf-8")
    pd.DataFrame(base_rows).to_csv(RESULTS / "baseline_results.csv",
                                   index=False, encoding="utf-8")
    pd.DataFrame(sem_per_q).to_csv(RESULTS / "semantic_per_query.csv",
                                    index=False, encoding="utf-8")
    pd.DataFrame(base_per_q).to_csv(RESULTS / "baseline_per_query.csv",
                                     index=False, encoding="utf-8")

    metrics = {
        "k": TOP_K,
        "n_docs": len(docs),
        "n_queries": len(queries),
        "semantic": sem_summary,
        "baseline_tfidf": base_summary,
    }
    (RESULTS / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nМетрики сохранены: {RESULTS / 'metrics.json'}")


if __name__ == "__main__":
    main()