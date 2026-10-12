"""
Семантический поиск top-k с фильтрацией по правам доступа.
Фильтрация прав выполняется ДО сравнения (pre-filtering).

Модель эмбеддингов загружается лениво при первом вызове retrieve().

При запуске как скрипта результат поиска дозаписывается в
results/retrieve_runs.jsonl (append, по одной JSON-строке на запуск).
"""

import json
import time

import numpy as np
from sentence_transformers import SentenceTransformer

from config import (
    RESULTS, CORPUS_PATH,
    EMBEDDING_MODEL, EMBEDDING_DEVICE,
    QUERY_PREFIX, TOP_K, USER_ROLE,
)


# Куда складывать прогоны поиска
RETRIEVE_RUNS_PATH = RESULTS / "retrieve_runs.jsonl"


_model = None
_vectors = None
_chunks = None


def _lazy_load():
    """Загружает модель, векторы и корпус при первом обращении."""
    global _model, _vectors, _chunks

    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL, device=EMBEDDING_DEVICE)

    if _vectors is None:
        _vectors = np.load(RESULTS / "vectors.npy")

    if _chunks is None:
        _chunks = []
        with open(CORPUS_PATH, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    _chunks.append(json.loads(line))

    return _model, _vectors, _chunks


def _access_allowed(chunk, role: str) -> bool:
    """Роль 'security' видит всё; остальные — только access_group == 'all'."""
    if role == "security":
        return True
    return chunk.get("access_group", "all") == "all"


def retrieve(query: str, k: int = TOP_K, role: str | None = None):
    """
    Возвращает список чанков:
      [{"chunk_id", "doc_id", "source", "section",
        "access_group", "text", "score"}, ...]

    Права доступа проверяются до вычисления сходства.
    """
    model, vectors, chunks = _lazy_load()
    role = (role or USER_ROLE).lower()

    allowed_idx = [i for i, c in enumerate(chunks) if _access_allowed(c, role)]
    if not allowed_idx:
        return []

    sub_vectors = vectors[allowed_idx]

    qv = model.encode(
        [QUERY_PREFIX + query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )[0]

    scores = sub_vectors @ qv
    order = np.argsort(scores)[::-1][:k]

    results = []
    for pos in order:
        i = allowed_idx[int(pos)]
        c = chunks[i]
        results.append({
            "chunk_id": c["chunk_id"],
            "doc_id": c["doc_id"],
            "source": c["source"],
            "section": c.get("section", ""),
            "access_group": c.get("access_group", "all"),
            "text": c["text"],
            "score": float(scores[int(pos)]),
        })
    return results


# ---------------------------------------------------------------
# Сохранение результатов поиска
# ---------------------------------------------------------------

def save_retrieve_run(query: str, results: list, k: int,
                      role: str | None, elapsed_s: float) -> None:
    """Дописать один прогон поиска в results/retrieve_runs.jsonl."""
    run = {
        "query": query,
        "k": k,
        "role": role,
        "embedding_model": EMBEDDING_MODEL,
        "n_results": len(results),
        "elapsed_s": round(elapsed_s, 4),
        "results": results,
    }
    with open(RETRIEVE_RUNS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(run, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------
# CLI
# ---------------------------------------------------------------

if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) or "что делать при компрометации учётной записи"

    print(f"Запрос: {q}\n")

    t0 = time.perf_counter()
    results = retrieve(q, k=TOP_K)
    elapsed = time.perf_counter() - t0

    for i, r in enumerate(results, start=1):
        print(f"  [S{i}] score={r['score']:.4f}  {r['chunk_id']}  "
              f"[{r['access_group']}]  {r['text'][:80]}...")

    save_retrieve_run(q, results, k=TOP_K, role=USER_ROLE, elapsed_s=elapsed)
    print(f"\nПрогон сохранён в {RETRIEVE_RUNS_PATH} "
          f"({len(results)} фрагм., {elapsed:.3f} с)")