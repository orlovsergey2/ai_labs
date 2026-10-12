"""
Общие настройки проекта ЛР8 (RAG).
Все параметры читаются из .env. Здесь — только загрузка и значения по умолчанию.

Важно: конфигурация LLM (endpoint, token, список моделей) НЕ хранится здесь —
её читает llm_client.py напрямую из .env, чтобы файл оставался общим для всех лаб.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

def _find_project_root() -> Path:
    """
    Ищет корень проекта lab08-rag.
    Признаки корня: наличие .env или папки data/.
    Проверяются: папка config.py, её родитель, и т.д. вверх.
    """
    here = Path(__file__).resolve().parent
    candidates = [here, *here.parents]
    for c in candidates:
        if (c / ".env").exists() or (c / "data").is_dir():
            return c
    return here  # fallback


ROOT = _find_project_root()
load_dotenv(ROOT / ".env")
load_dotenv(ROOT / ".env")


# ---------------------------------------------------------------
# Хелперы
# ---------------------------------------------------------------

def _env_str(name: str, default: str = "") -> str:
    """Строка из .env. Пробелы по краям НЕ обрезаем (префиксы значимы)."""
    value = os.getenv(name)
    return value if value is not None else default


def _env_strip(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return value.strip() if value else default


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value not in (None, "") else default


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    return float(value) if value not in (None, "") else default


# ---------------------------------------------------------------
# Пути
# ---------------------------------------------------------------

DATA = ROOT / _env_strip("DATA_DIR", "data")
RESULTS = ROOT / _env_strip("RESULTS_DIR", "results")
RESULTS.mkdir(parents=True, exist_ok=True)

DOCUMENTS_PATH = DATA / _env_strip("DOCUMENTS_FILE", "documents.jsonl")
QUESTIONS_PATH = DATA / _env_strip("QUESTIONS_FILE", "questions.jsonl")
CORPUS_PATH    = RESULTS / _env_strip("CORPUS_FILE", "corpus.jsonl")
RUNS_PATH      = RESULTS / _env_strip("RUNS_FILE", "runs.jsonl")
SUMMARY_PATH   = RESULTS / _env_strip("SUMMARY_FILE", "summary.csv")


# ---------------------------------------------------------------
# Модель эмбеддингов
# ---------------------------------------------------------------

EMBEDDING_MODEL  = _env_strip("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
EMBEDDING_DIM    = _env_int("EMBEDDING_DIM", 384)
EMBEDDING_DEVICE = _env_strip("EMBEDDING_DEVICE", "cpu")

QUERY_PREFIX   = _env_str("QUERY_PREFIX", "query: ")
PASSAGE_PREFIX = _env_str("PASSAGE_PREFIX", "passage: ")


# ---------------------------------------------------------------
# RAG
# ---------------------------------------------------------------

TOP_K       = _env_int("TOP_K", 4)
TEMPERATURE = _env_float("TEMPERATURE", 0.1)
MAX_TOKENS  = _env_int("MAX_TOKENS", 800)
USER_ROLE   = _env_strip("USER_ROLE", "all").lower()


# ---------------------------------------------------------------
# Диагностика (без секретов LLM — их смотрит llm_client.py)
# ---------------------------------------------------------------

def dump_config() -> dict:
    return {
        "root": str(ROOT),
        "data_dir": str(DATA),
        "results_dir": str(RESULTS),
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dim": EMBEDDING_DIM,
        "embedding_device": EMBEDDING_DEVICE,
        "top_k": TOP_K,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "user_role": USER_ROLE,
    }