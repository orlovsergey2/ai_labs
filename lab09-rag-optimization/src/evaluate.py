"""
Эксперименты ЛР9: chunk_size, overlap, top-k, dense/hybrid.
"""
import json
import time
import sys
from pathlib import Path
from statistics import mean
import pandas as pd

# Добавляем папку src в sys.path, чтобы Python видел common.py,prepare_chunks.py и search.py
sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import read_jsonl, metrics_for_question
from prepare_chunks import build_index
from search import Searcher


CONFIGS = [
    # (chunk_size, overlap, top_k, mode)
    (300, 100, 4, "dense"),
    (600, 100, 4, "dense"),   # базовая
    (1200, 100, 4, "dense"),
    (600, 0, 4, "dense"),
    (600, 200, 4, "dense"),
    (600, 100, 2, "dense"),
    (600, 100, 8, "dense"),
    (600, 100, 4, "hybrid"),
]

RESULTS_CSV = Path("results/summary.csv")
RUNS_JSONL = Path("results/search_runs.jsonl")


def run_one_config(corpus_path: str, questions: list[dict], chunk_size: int, overlap: int, top_k: int,
                   mode: str) -> dict:
    # Определяем корень лабораторной
    BASE_DIR = Path(__file__).resolve().parent.parent

    # Формируем полный путь к папке с индексом
    index_dir = BASE_DIR / f"index_{chunk_size}_{overlap}"

    if not index_dir.exists():
        print(f"  → строим индекс {index_dir.name}...")
        # Передаем имя папки, prepare_chunks сам привяжет его к BASE_DIR
        build_index(corpus_path, index_dir.name, chunk_size, overlap)

    # Передаем полный путь к индексу в поисковик
    searcher = Searcher(str(index_dir))
    hits, recalls, rrs, contexts, times = [], [], [], [], []

    for q in questions:
        if not q["answerable"]: continue
        t0 = time.perf_counter()
        results = searcher.search(q["question"], top_k, mode=mode)
        dt = time.perf_counter() - t0

        found_docs = [r["doc_id"] for r in results]
        m = metrics_for_question(found_docs, q["gold_doc_ids"])
        hits.append(m["hit"])
        recalls.append(m["recall"])
        rrs.append(m["rr"])
        contexts.append(sum(len(r["text"]) for r in results))
        times.append(dt)

    return {"chunk_size": chunk_size, "overlap": overlap, "top_k": top_k, "mode": mode,
            "hit_at_k": round(mean(hits), 3), "recall_at_k": round(mean(recalls), 3),
            "mrr": round(mean(rrs), 3), "avg_context_chars": round(mean(contexts), 1),
            "avg_search_time_ms": round(mean(times) * 1000, 2)}

def main():
    # Определяем путь к корню лабораторной (lab09-rag-optimization)
    BASE_DIR = Path(__file__).resolve().parent.parent

    corpus_path = BASE_DIR / "data" / "corpus.jsonl"
    questions_path = BASE_DIR / "data" / "questions.jsonl"

    # Создаем папку results внутри лабы
    results_dir = BASE_DIR / "results"
    results_dir.mkdir(exist_ok=True)

    questions = read_jsonl(questions_path)

    all_results = []
    # Сохраняем в правильную папку results
    with (results_dir / "search_runs.jsonl").open("w", encoding="utf-8") as f:
        for cfg in CONFIGS:
            chunk_size, overlap, top_k, mode = cfg
            print(f"\n=== config: chunk={chunk_size}, overlap={overlap}, k={top_k}, mode={mode} ===")

            # Передаем полный путь к корпусу
            res = run_one_config(str(corpus_path), questions, chunk_size, overlap, top_k, mode)

            all_results.append(res)
            print(f"  Hit@{top_k}={res['hit_at_k']}, MRR={res['mrr']}, ctx={res['avg_context_chars']} chars")
            f.write(json.dumps({"config": cfg, "metrics": res}, ensure_ascii=False) + "\n")

    # Сохраняем сводку в папку results
    pd.DataFrame(all_results).to_csv(results_dir / "summary.csv", index=False)
    print(f"\nСводка сохранена: {results_dir / 'summary.csv'}")


if __name__ == "__main__":
    main()