"""
Семантический поиск по базе знаний с фильтрацией прав ДО сравнения
(pre-filtering, как в лабораторных № 7–8).

Два бэкенда:
  st    — sentence-transformers (та же модель, что в лабораторных 7–9);
  tfidf — TF-IDF по символьным n-граммам (scikit-learn), без загрузки модели.
Для малой базы регламентов оба варианта дают стабильный top-1; конкретный
бэкенд фиксируется в записи эксперимента (поле retrieval_backend).
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import (EMBEDDING_BACKEND, EMBEDDING_MODEL, TOP_K,
                    MIN_RELEVANCE_SCORE, RAG_MARGIN)
from data_store import all_kb_chunks

_st_model = None
_index = {"chunks": None, "matrix": None, "vectorizer": None}


def _access_allowed(chunk: dict, tenant: str) -> bool:
    """Аналитик видит регламенты своего tenant и общие (tenant == 'all')."""
    return chunk["tenant"] in (tenant, "all")


def _lazy_load():
    """Загружает корпус и строит индекс при первом вызове."""
    if _index["chunks"] is None:
        chunks = all_kb_chunks()
        if EMBEDDING_BACKEND == "st":
            from sentence_transformers import SentenceTransformer

            global _st_model
            if _st_model is None:
                _st_model = SentenceTransformer(EMBEDDING_MODEL)
            matrix = _st_model.encode([c["text"] for c in chunks], normalize_embeddings=True)
            vectorizer = None
        else:
            vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
            matrix = vectorizer.fit_transform([c["text"] for c in chunks])
        _index["chunks"] = chunks
        _index["matrix"] = matrix
        _index["vectorizer"] = vectorizer
    return _index


def _encode_query(query: str):
    if EMBEDDING_BACKEND == "st":
        return _st_model.encode([query], normalize_embeddings=True)
    return _index["vectorizer"].transform([query])


def search_knowledge(query: str, tenant: str, k: int = TOP_K) -> dict:
    """
    Возвращает {"status", "hits": [{"chunk_id", "section", "text", "score", "source_id"}]}.
    Права доступа проверяются до вычисления сходства; при score < MIN_RELEVANCE_SCORE
    фрагмент не возвращается (отсутствие данных честно признаётся).
    """
    idx = _lazy_load()
    # Права проверяются до вычисления сходства: собираем разрешённые позиции
    all_chunks = idx["chunks"]
    allowed = [
        (pos, chunk) for pos, chunk in enumerate(all_chunks)
        if _access_allowed(chunk, tenant)
    ]
    if not allowed:
        return {"status": "not_found", "hits": []}

    positions = [pos for pos, _ in allowed]
    matrix = idx["matrix"][positions]

    q = _encode_query(query)
    scores = cosine_similarity(q, matrix)[0]

    ranked = sorted(zip((chunk for _, chunk in allowed), scores), key=lambda pair: -pair[1])

    # Фильтр порога релевантности
    candidates = [(c, s) for c, s in ranked[:k] if s >= MIN_RELEVANCE_SCORE]

    # При RAG_MARGIN>0: фрагмент удерживается, только если отрывается от
    # соседей по рангу на величину margin. Отсекает "плоские" выдачи,
    # когда запрос вне корпуса даёт шумовые попадания с почти равными скорами.
    # Последний кандидат сравнивается с предыдущим (а не с нулём).
    hits = []
    if RAG_MARGIN > 0:
        for i, (chunk, score) in enumerate(candidates):
            if i + 1 < len(candidates):
                gap = score - candidates[i + 1][1]
            elif i > 0:
                gap = candidates[i - 1][1] - score
            else:
                gap = 1.0  # единственный кандидат после порога — не шум
            if gap >= RAG_MARGIN:
                hits.append((chunk, score))
    else:
        hits = candidates

    hits_out = []
    for chunk, score in hits:
        hits_out.append({
            "chunk_id": chunk["chunk_id"],
            "section": chunk["section"],
            "text": chunk["text"],
            "source_id": chunk["chunk_id"],
            "source": chunk["source"],
            "score": round(float(score), 4),
        })
    return {"status": "ok" if hits_out else "not_found", "hits": hits_out}
