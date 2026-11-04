"""
Общие утилиты для ЛР9: чтение данных, нарезка, метрики.
"""
import json
from pathlib import Path
from typing import Any


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def chunks_for(doc: dict, size: int = 600, overlap: int = 100) -> list[dict]:
    """Нарезает документ на фрагменты по size символов с перекрытием overlap."""
    if not 0 <= overlap < size:
        raise ValueError("Требуется 0 <= overlap < size")

    text = " ".join(doc["text"].split())
    pos, result = 0, []

    while pos < len(text):
        end = min(pos + size, len(text))

        # Пытаемся разрезать по пробелу ближе к концу
        if end < len(text):
            cut = text.rfind(" ", pos + size // 2, end)
            if cut > pos:
                end = cut

        fragment = text[pos:end].strip()
        if fragment:
            result.append({
                "doc_id": doc["doc_id"],
                "chunk_id": f"{doc['doc_id']}:{len(result)}",
                "text": fragment,
                "source": doc.get("title", doc["doc_id"]),
            })

        if end >= len(text):
            break
        pos = max(pos + 1, end - overlap)

    return result


def metrics_for_question(found_docs: list[str], gold_docs: list[str]) -> dict:
    """Hit@k, Recall@k, MRR на уровне doc_id (первое появление)."""
    ids = list(dict.fromkeys(found_docs))
    gold = set(gold_docs)
    found = gold.intersection(ids)
    first = next((i for i, doc in enumerate(ids, 1) if doc in gold), None)

    return {
        "hit": int(bool(found)),
        "recall": len(found) / len(gold) if gold else 0.0,
        "rr": 1 / first if first is not None else 0.0,
    }