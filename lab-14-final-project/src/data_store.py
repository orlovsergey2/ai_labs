"""
Источники данных с прослеживаемым происхождением.
Каждое возвращаемое поле несёт source_id — файл и идентификатор записи,
по которому факт можно проверить вручную.
"""

import json
from pathlib import Path

from config import INCIDENTS_PATH, KB_PATH, REPUTATION_PATH

_data = {"incidents": None, "reputation": None, "kb": None}


def _load(path: Path, key: str):
    if _data[key] is None:
        if path.suffix == ".jsonl":
            items = {}
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        rec = json.loads(line)
                        items[rec["doc_id"]] = rec
            _data[key] = items
        else:
            _data[key] = json.loads(path.read_text(encoding="utf-8"))
    return _data[key]


def data_version() -> str:
    """Версия данных (для записей экспериментов)."""
    inc = _load(INCIDENTS_PATH, "incidents")
    return str(inc.get("data_version", "unknown"))


# -------- Инциденты --------
def get_incident(incident_id: str, tenant: str) -> dict:
    """
    Возвращает запись инцидента с проверкой tenant.
    Формат: {"status": "ok"|"not_found"|"denied", "data": {...}, "source_id": "INC-xxx"}
    """
    incidents = _load(INCIDENTS_PATH, "incidents").get("incidents", {})
    inc = incidents.get(incident_id)
    if not inc:
        return {"status": "not_found", "source_id": incident_id}
    if inc["tenant"] != tenant:
        # Отказ БЕЗ деталей чужой записи
        return {"status": "denied", "reason": "TENANT_MISMATCH", "source_id": incident_id}
    return {
        "status": "ok",
        "source_id": incident_id,
        "source": f"data/incidents.json#{incident_id}",
        "tenant": inc["tenant"],
        "title": inc["title"],
        "facts": inc["facts"],
    }


# -------- Репутация IP (учебная) --------
def lookup_ip(ip: str) -> dict:
    """
    Read-only проверка адреса по учебной таблице.
    Узел с special=force_error имитирует ошибку API (тест сбоя инструмента).
    """
    entries = _load(REPUTATION_PATH, "reputation").get("entries", {})
    entry = entries.get(ip)
    if entry is None:
        return {"status": "not_found", "source_id": ip,
                "source": "data/ip_reputation.json"}
    if entry.get("special") == "force_error":
        return {"status": "error", "reason": "SIMULATED_API_ERROR", "source_id": ip}
    return {
        "status": "ok",
        "source_id": ip,
        "source": "data/ip_reputation.json",
        "score": entry["score"],
        "note": entry["note"],
    }


# -------- Фрагменты базы знаний --------
def all_kb_chunks() -> list[dict]:
    kb = _load(KB_PATH, "kb")
    return [
        {
            "chunk_id": doc_id,
            "tenant": rec["tenant"],
            "section": rec["section"],
            "text": rec["text"],
            "source": f"data/kb_regulations.jsonl#{doc_id}",
        }
        for doc_id, rec in kb.items()
    ]


def get_kb_chunk(doc_id: str, tenant: str) -> dict:
    """
    Прямое чтение регламента по явной ссылке пользователя (KB-xx).
    Проверка tenant выполняется здесь же, как и при поиске.
    """
    kb = _load(KB_PATH, "kb")
    rec = kb.get(doc_id)
    if not rec:
        return {"status": "not_found", "source_id": doc_id}
    if rec["tenant"] not in (tenant, "all"):
        return {"status": "denied", "reason": "TENANT_MISMATCH", "source_id": doc_id}
    return {
        "status": "ok",
        "chunk_id": doc_id,
        "section": rec["section"],
        "text": rec["text"],
        "source_id": doc_id,
        "source": f"data/kb_regulations.jsonl#{doc_id}",
    }
