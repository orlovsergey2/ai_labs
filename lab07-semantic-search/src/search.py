"""
Семантический поиск top-k по корпусу.
Использование:
    python src/search.py "как защитить ноутбук при потере"
или интерактивный режим без аргументов.
"""

import json
import sys
import time

import numpy as np
from sentence_transformers import SentenceTransformer

from config import (
    RESULTS, MODEL_NAME, QUERY_PREFIX, TOP_K,
)


def load_index():
    vectors = np.load(RESULTS / "vectors.npy")
    metadata = []
    with open(RESULTS / "metadata.jsonl", encoding="utf-8") as f:
        for line in f:
            metadata.append(json.loads(line))
    return vectors, metadata


def search(query, model, vectors, metadata, k=TOP_K):
    """Возвращает список (index, score, doc) по убыванию косинусного сходства."""
    q = model.encode(
        [QUERY_PREFIX + query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )[0]

    # Косинус при нормализованных векторах = скалярное произведение
    scores = vectors @ q
    order = np.argsort(scores)[::-1][:k]
    return [(int(i), float(scores[i]), metadata[i]) for i in order]


def main():
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        run_once(query)
    else:
        interactive()


def run_once(query):
    vectors, metadata = load_index()
    model = SentenceTransformer(MODEL_NAME, device="cpu")

    t0 = time.perf_counter()
    results = search(query, model, vectors, metadata, k=TOP_K)
    dt_ms = (time.perf_counter() - t0) * 1000

    print(f"\nЗапрос: {query}")
    print(f"Время поиска: {dt_ms:.1f} мс\n")
    for rank, (idx, score, doc) in enumerate(results, 1):
        print(f"  #{rank}  score={score:.4f}  {doc['id']}  [{doc['category']}]")
        print(f"      {doc['text']}")

    return results, dt_ms


def interactive():
    vectors, metadata = load_index()
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    print("Введите запрос (пустая строка — выход):")
    while True:
        q = input("> ").strip()
        if not q:
            break
        results = search(q, model, vectors, metadata, k=TOP_K)
        for rank, (idx, score, doc) in enumerate(results, 1):
            print(f"  #{rank}  score={score:.4f}  {doc['id']}  {doc['text']}")


if __name__ == "__main__":
    main()