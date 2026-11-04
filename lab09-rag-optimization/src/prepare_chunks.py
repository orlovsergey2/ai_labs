import json
import time
import pickle
import sys
from pathlib import Path
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

# Добавляем папку src в sys.path для импорта common
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import read_jsonl, chunks_for

MODEL_NAME = "intfloat/multilingual-e5-small"

def build_index(corpus_path: str, out_dir: str, chunk_size: int, overlap: int):
    # 1. Определяем корень лабораторной (lab09-rag-optimization)
    BASE_DIR = Path(__file__).resolve().parent.parent

    # 2. Читаем документы
    docs = read_jsonl(corpus_path)
    chunks = [c for d in docs for c in chunks_for(d, chunk_size, overlap)]
    print(f"Документов: {len(docs)}, фрагментов: {len(chunks)}")

    # 3. Загружаем модель и считаем эмбеддинги
    model = SentenceTransformer(MODEL_NAME)
    texts_for_embedding = [f"passage: {c['text']}" for c in chunks]

    t0 = time.perf_counter()
    vectors = model.encode(
        texts_for_embedding,
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=16
    )
    dt = time.perf_counter() - t0

    # 4. Обучаем TF-IDF (word и char) для гибридного поиска
    tfidf_word = TfidfVectorizer(analyzer="word", ngram_range=(1, 2))
    tfidf_word.fit([c["text"] for c in chunks])

    tfidf_char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    tfidf_char.fit([c["text"] for c in chunks])

    # 5. Сохраняем всё в папку внутри лабы
    out = BASE_DIR / out_dir
    out.mkdir(parents=True, exist_ok=True)

    np.save(out / "vectors.npy", np.asarray(vectors))

    with (out / "chunks.jsonl").open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    with (out / "tfidf.pkl").open("wb") as f:
        pickle.dump({"word": tfidf_word, "char": tfidf_char}, f)

    # 6. Сохраняем метаданные
    meta = {
        "model": MODEL_NAME,
        "chunk_size": chunk_size,
        "overlap": overlap,
        "n_docs": len(docs),
        "n_chunks": len(chunks),
        "build_time_s": round(dt, 3),
        "vector_dim": vectors.shape[1]
    }
    (out / "index_info.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Индекс готов за {dt:.2f} с. Сохранено в {out}")