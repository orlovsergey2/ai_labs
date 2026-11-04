"""
Единая точка подключения к LLM через .env.
Переменные окружения (см. .env):
    LLM_ENDPOINT   — например http://localhost:1234/v1
    LLM_TOKEN      — например lm-studio
    LLM_CANDIDATES — через запятую, первая = основная модель
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# Ищем .env строго рядом с этим файлом (в корне ai_labs)
_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(_ENV_PATH)


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Не задана переменная окружения {name}. "
            f"Проверьте файл .env по пути: {_ENV_PATH}"
        )
    return value.strip()


ENDPOINT = _require("LLM_ENDPOINT")
TOKEN = _require("LLM_TOKEN")

CANDIDATES_RAW = _require("LLM_CANDIDATES")
CANDIDATES = [m.strip() for m in CANDIDATES_RAW.split(",") if m.strip()]

if not CANDIDATES:
    raise RuntimeError("LLM_CANDIDATES пуст — укажите хотя бы одну модель.")

MODEL = CANDIDATES[0]

client = OpenAI(api_key=TOKEN, base_url=ENDPOINT)
"""
Единая точка подключения к LLM через .env.
Переменные окружения (см. .env):
    LLM_ENDPOINT   — например http://localhost:1234/v1
    LLM_TOKEN      — например lm-studio
    LLM_CANDIDATES — через запятую, первая = основная модель
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# Ищем .env строго рядом с этим файлом (в корне ai_labs)
_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(_ENV_PATH)


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Не задана переменная окружения {name}. "
            f"Проверьте файл .env по пути: {_ENV_PATH}"
        )
    return value.strip()


ENDPOINT = _require("LLM_ENDPOINT")
TOKEN = _require("LLM_TOKEN")

CANDIDATES_RAW = _require("LLM_CANDIDATES")
CANDIDATES = [m.strip() for m in CANDIDATES_RAW.split(",") if m.strip()]

if not CANDIDATES:
    raise RuntimeError("LLM_CANDIDATES пуст — укажите хотя бы одну модель.")

MODEL = CANDIDATES[0]

client = OpenAI(api_key=TOKEN, base_url=ENDPOINT)