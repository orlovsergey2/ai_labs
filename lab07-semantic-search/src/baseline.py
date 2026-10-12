"""
Базовая линия: поиск по ключевым словам (вхождение слов запроса).
Реализован в виде простого TF-IDF + косинус для сопоставимости с семантическим поиском.
"""

import json
import re
import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from config import CORPUS_PATH, RESULTS, TOP_K


def load_corpus():
    docs = []
    with open(CORPUS_PATH, encoding="utf-8") as f:
        for line in f:
            docs.append(json.loads(line))
    return docs


def tokenize_ru(text):
    """Простейшая токенизация: слова из букв, приведённые к нижнему регистру."""
    return re.findall(r"[а-яёa-z]+", text.lower())


def build_tfidf(texts):
    vectorizer = TfidfVectorizer(tokenizer=tokenize_ru, token_pattern=None)
    matrix = vectorizer.fit_transform(texts)
    return vectorizer, matrix


def search_tfidf(query, vectorizer, matrix, metadata, k=TOP_K):
    q = vectorizer.transform([query])
    scores = (matrix @ q.T).toarray().ravel()
    order = np.argsort(scores)[::-1][:k]
    return [(int(i), float(scores[i]), metadata[i]) for i in order]


def main():
    docs = load_corpus()
    texts = [d["text"] for d in docs]
    vectorizer, matrix = build_tfidf(texts)

    # Тестовый прогон
    query = "как защитить ноутбук при потере"
    t0 = time.perf_counter()
    results = search_tfidf(query, vectorizer, matrix, docs, k=TOP_K)
    dt_ms = (time.perf_counter() - t0) * 1000

    print(f"\n[baseline] Запрос: {query}")
    print(f"Время поиска: {dt_ms:.2f} мс\n")
    for rank, (idx, score, doc) in enumerate(results, 1):
        print(f"  #{rank}  score={score:.4f}  {doc['id']}  {doc['text']}")


if __name__ == "__main__":
    main()