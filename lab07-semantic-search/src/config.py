"""
Общие настройки проекта ЛР7: пути, модель, префиксы.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

CORPUS_PATH = DATA / "corpus.jsonl"
QUERIES_PATH = DATA / "queries.jsonl"

# Модель эмбеддингов (см. карточку на Hugging Face)
MODEL_NAME = "intfloat/multilingual-e5-small"

# E5 требует разные префиксы для запросов и документов
QUERY_PREFIX = "query: "
PASSAGE_PREFIX = "passage: "

# Размерность вектора (у e5-small = 384)
EMBEDDING_DIM = 384

# Top-k по умолчанию
TOP_K = 5