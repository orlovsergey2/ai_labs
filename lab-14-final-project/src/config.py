"""
Общие настройки итогового проекта (работа № 14, вариант А: SOC Assistant).
Все параметры читаются из .env; здесь — только загрузка и значения по умолчанию.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _env_str(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


# ---------- Пути ----------
DATA = ROOT / "data"
RESULTS = ROOT / "results"
REPORT = ROOT / "report"

INCIDENTS_PATH = DATA / "incidents.json"
KB_PATH = DATA / "kb_regulations.jsonl"
REPUTATION_PATH = DATA / "ip_reputation.json"

TOOL_LOG_PATH = RESULTS / "tool_log.jsonl"
# Пути совпадают с именами, которые пишет run_suite.py (runs_<mode>_<tag>.jsonl)
RUNS_MVP_PATH = RESULTS / "runs_mvp_main.jsonl"
RUNS_BASELINE_PATH = RESULTS / "runs_baseline_main.jsonl"
RUNS_REPEAT_PATH = RESULTS / "runs_mvp_repeat.jsonl"
RUNS_MVP_IMPROVED_PATH = RESULTS / "runs_mvp_improved.jsonl"
METRICS_CSV_PATH = RESULTS / "metrics.csv"
SUMMARY_JSON_PATH = RESULTS / "summary.json"


# ---------- LLM ----------
# local     — LM Studio / любой OpenAI-совместимый сервер (как в лабораторных 1–8)
# cloud_cli — утилита командной строки из переменной LLM_CLI_COMMAND (использована
#             для зафиксированных прогонов в results/, см. README)
LLM_BACKEND = _env_str("LLM_BACKEND", "local")

LOCAL_URL = _env_str("LLM_ENDPOINT", "http://localhost:1234/v1")
LOCAL_API_KEY = _env_str("LLM_TOKEN", "lm-studio")
LOCAL_MODEL = _env_str("LLM_MODEL", "google/gemma-3-4b")

LLM_CLI_COMMAND = _env_str("LLM_CLI_COMMAND", "z-ai chat")
LLM_CLI_MODEL = _env_str("LLM_CLI_MODEL", "неизвестно (записывается из ответа сервиса)")

TEMPERATURE = _env_float("LLM_TEMPERATURE", 0.2)
MAX_TOKENS = _env_int("LLM_MAX_TOKENS", 500)
LLM_TIMEOUT_S = _env_int("LLM_TIMEOUT_S", 120)
LLM_RETRIES = _env_int("LLM_RETRIES", 3)
# Пауза между случаями в прогоне (ограничение частоты запросов к API)
SUITE_DELAY_S = _env_float("SUITE_DELAY_S", 8.0)

PROMPT_VERSION = _env_str("PROMPT_VERSION", "soc-draft-v3")


# ---------- Агентный цикл ----------
MAX_TOOL_CALLS = _env_int("MAX_TOOL_CALLS", 6)     # предел инструментальных вызовов
MAX_STEPS = _env_int("MAX_STEPS", 8)               # предел шагов цикла
STEP_TIMEOUT_S = _env_int("STEP_TIMEOUT_S", 90)    # тайм-аут одного шага


# ---------- Поиск по базе знаний (RAG) ----------
# st    — sentence-transformers (как в лабораторных 7–9)
# tfidf — TF-IDF по символьным n-граммам (scikit-learn), работает без загрузки модели
EMBEDDING_BACKEND = _env_str("EMBEDDING_BACKEND", "tfidf")
EMBEDDING_MODEL = _env_str(
    "EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2"
)
TOP_K = _env_int("RAG_TOP_K", 3)
MIN_RELEVANCE_SCORE = _env_float("RAG_MIN_SCORE", 0.10)
# Улучшение конфигурации (Таблица 8.3): изменён один фактор — поиск.
# RAG_MARGIN>0 включает требование отрыва top-1 от следующего результата
# (борьба с шумовыми попаданиями при запросах вне корпуса).
RAG_MARGIN = _env_float("RAG_MARGIN", 0.0)
# 1 — расширять запрос заголовком инцидента (query expansion)
RAG_QUERY_WITH_TITLE = _env_int("RAG_QUERY_WITH_TITLE", 0)


# ---------- Роли и контекст стенда ----------
DEFAULT_ROLE = _env_str("SOC_ROLE", "analyst")
DEFAULT_TENANT = _env_str("SOC_TENANT", "tenant-a")
