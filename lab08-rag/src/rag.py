"""
Полный RAG-конвейер: retrieve → build_context → LLM → ответ с источниками.

Работа с LLM — строго через общий llm_client.py (файл менять нельзя).
"""

import json
import time

from config import TOP_K, TEMPERATURE, MAX_TOKENS, RUNS_PATH
from llm_client import client, MODEL, ENDPOINT, CANDIDATES
from prompt import SYSTEM_PROMPT, build_context, build_user_message
from retrieve import retrieve
from cite_check import check_citations          # ← ДОБАВЛЕНО


def generate_answer(question: str, context: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_message(question, context)},
    ]
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
    )
    return resp.choices[0].message.content


def backend_info() -> dict:
    """Сводка о локальном бэкенде (для сохранения в прогонах)."""
    return {
        "backend": "local",
        "endpoint": ENDPOINT,
        "model": MODEL,
        "candidates": CANDIDATES,
    }


def rag_answer(question: str, k: int = TOP_K, role: str | None = None) -> dict:
    t0 = time.perf_counter()
    retrieved = retrieve(question, k=k, role=role)
    context = build_context(retrieved)
    answer = generate_answer(question, context)
    elapsed = time.perf_counter() - t0

    citation_report = check_citations(answer, retrieved, k)   # ← ДОБАВЛЕНО

    return {
        "question": question,
        "k": k,
        "role": role,
        "retrieved": retrieved,
        "context": context,
        "answer": answer,
        "elapsed_s": round(elapsed, 3),
        "llm": backend_info(),
        "citations": citation_report,
    }


def save_run(run: dict) -> None:
    """Дописать результат в results/runs.jsonl."""
    with open(RUNS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(run, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) or "что делать при компрометации учётной записи"
    result = rag_answer(q)

    print("=" * 70)
    print(f"Вопрос: {result['question']}\n")
    print("Найденные источники:")
    for i, r in enumerate(result["retrieved"], 1):
        print(f"  [S{i}] score={r['score']:.4f}  {r['source']}  "
              f"id={r['chunk_id']}")
    print("\nОтвет модели:\n")
    print(result["answer"])

    # Покажем отчёт по цитированию — полезно для отладки
    c = result["citations"]
    print("\nПроверка цитирования:")
    print(f"  использовано ссылок: {c['citations_used']}")
    print(f"  невалидных ссылок:   {c['citations_invalid']}")
    print(f"  неиспользованных:    {c['citations_unused']}")
    print(f"  coverage:            {c['citation_coverage']}")
    print("=" * 70)

    save_run(result)
    print(f"\nРезультат сохранён в {RUNS_PATH}")