"""
Модуль поиска: dense, lexical (TF-IDF), hybrid (RRF).
"""
import json
import pickle
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


class Searcher:
    def __init__(self, index_dir: str):
        d = Path(index_dir)
        self.chunks = [json.loads(l) for l in (d / "chunks.jsonl").open(encoding="utf-8")]
        self.vectors = np.load(d / "vectors.npy")
        self.meta = json.loads((d / "index_info.json").read_text(encoding="utf-8"))

        with (d / "tfidf.pkl").open("rb") as f:
            tfidf = pickle.load(f)
        self.tfidf_word = tfidf["word"]
        self.tfidf_char = tfidf["char"]

        self.model = SentenceTransformer(self.meta["model"])

        # Заранее считаем TF-IDF матрицы по фрагментам
        self.lex_word = self.tfidf_word.transform([c["text"] for c in self.chunks])
        self.lex_char = self.tfidf_char.transform([c["text"] for c in self.chunks])

    # --- Отдельные методы ---

    def dense(self, query: str, k: int) -> list[tuple[int, float]]:
        qv = self.model.encode(
            [f"query: {query}"],
            normalize_embeddings=True,
        )[0]
        scores = self.vectors @ qv
        order = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in order]

    def lexical(self, query: str, k: int) -> list[tuple[int, float]]:
        q = self.tfidf_word.transform([query])
        s1 = (self.lex_word @ q.T).toarray().ravel()
        q2 = self.tfidf_char.transform([query])
        s2 = (self.lex_char @ q2.T).toarray().ravel()
        # Комбинируем word и char TF-IDF
        scores = s1 + s2
        order = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in order]

    def hybrid_rrf(self, query: str, k: int, candidate_n: int = 20, c: int = 60) -> list[tuple[int, float]]:
        """Reciprocal Rank Fusion плотного и лексического поиска."""
        dense_hits = self.dense(query, candidate_n)
        lex_hits = self.lexical(query, candidate_n)

        ranks_dense = {idx: r + 1 for r, (idx, _) in enumerate(dense_hits)}
        ranks_lex = {idx: r + 1 for r, (idx, _) in enumerate(lex_hits)}

        all_ids = set(ranks_dense) | set(ranks_lex)
        rrf = {
            idx: (
                (1 / (c + ranks_dense[idx]) if idx in ranks_dense else 0.0)
                + (1 / (c + ranks_lex[idx]) if idx in ranks_lex else 0.0)
            )
            for idx in all_ids
        }

        order = sorted(rrf.items(), key=lambda x: -x[1])[:k]
        return [(int(idx), float(score)) for idx, score in order]

    def search(self, query: str, k: int, mode: str = "dense",
               candidate_n: int = 20) -> list[dict]:
        if mode == "dense":
            hits = self.dense(query, k)
        elif mode == "lexical":
            hits = self.lexical(query, k)
        elif mode == "hybrid":
            hits = self.hybrid_rrf(query, k, candidate_n=candidate_n)
        else:
            raise ValueError(f"Unknown mode: {mode}")

        return [
            {**self.chunks[i], "score": score}
            for i, score in hits
        ]


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("query")
    p.add_argument("--index", default="index")
    p.add_argument("--k", type=int, default=4)
    p.add_argument("--mode", default="dense", choices=["dense", "lexical", "hybrid"])
    args = p.parse_args()

    s = Searcher(args.index)
    for i, r in enumerate(s.search(args.query, args.k, args.mode), 1):
        print(f"{i}. [{r['doc_id']}] score={r['score']:.4f}")
        print(f"   {r['text'][:150]}...")