"""
Ingest: строит векторный индекс и корпус чанков из data/documents.jsonl.

Результаты:
  results/vectors.npy
  results/corpus.jsonl
  results/index_info.json
"""

import json
import time

import numpy as np
from sentence_transformers import SentenceTransformer

from config import (
    DOCUMENTS_PATH, CORPUS_PATH, RESULTS,
    EMBEDDING_MODEL, EMBEDDING_DEVICE, PASSAGE_PREFIX, EMBEDDING_DIM,
)


def load_chunks(path):
    chunks = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    return chunks


def main():
    chunks = load_chunks(DOCUMENTS_PATH)
    print(f"Загружено чанков: {len(chunks)}")

    print(f"Загрузка модели эмбеддингов: {EMBEDDING_MODEL} "
          f"(device={EMBEDDING_DEVICE})")
    model = SentenceTransformer(EMBEDDING_MODEL, device=EMBEDDING_DEVICE)

    texts = [PASSAGE_PREFIX + c["text"] for c in chunks]

    print("Вычисление эмбеддингов...")
    t0 = time.perf_counter()
    vectors = model.encode(
        texts, normalize_embeddings=True,
        convert_to_numpy=True, show_progress_bar=True,
    )
    build_time = time.perf_counter() - t0

    assert vectors.shape[1] == EMBEDDING_DIM, \
        f"Ожидалась размерность {EMBEDDING_DIM}, получено {vectors.shape[1]}"

    np.save(RESULTS / "vectors.npy", vectors)
    with open(CORPUS_PATH, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    info = {
        "model": EMBEDDING_MODEL,
        "device": EMBEDDING_DEVICE,
        "n_chunks": len(chunks),
        "dim": int(vectors.shape[1]),
        "build_time_s": round(build_time, 3),
        "normalized": True,
    }
    (RESULTS / "index_info.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(f"Индекс построен за {build_time:.2f} с, размер {vectors.shape}")
    print(f"Векторы: {RESULTS / 'vectors.npy'}")
    print(f"Корпус:  {CORPUS_PATH}")


if __name__ == "__main__":
    main()