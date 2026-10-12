"""
Единая точка подключения к LLM через .env.
Совместимо с LM Studio и Ollama (OpenAI-совместимый API).
"""

import json
import os
import re
import time
import warnings

from dotenv import load_dotenv
from openai import OpenAI

# Подавляем предупреждение о несовпадении версий urllib3/charset_normalizer
warnings.filterwarnings("ignore", category=UserWarning, module="requests")

load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Не задана переменная окружения {name}. "
            f"Проверьте файл .env в корне проекта."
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

# Увеличенный лимит по умолчанию — ответы больше не обрезаются
DEFAULT_MAX_TOKENS = 800


def ask(prompt: str,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        system: str | None = None) -> dict:
    """
    Отправить запрос и вернуть словарь с ответом и метриками.
    Если задан system — добавляется системная инструкция.
    """
    model = model or MODEL

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    dt = time.perf_counter() - t0
    choice = resp.choices[0]
    text = choice.message.content
    usage = resp.usage

    return {
        "text": text,
        "elapsed_s": dt,
        "prompt_tokens": getattr(usage, "prompt_tokens", None),
        "completion_tokens": getattr(usage, "completion_tokens", None),
        "total_tokens": getattr(usage, "total_tokens", None),
        "finish_reason": getattr(choice, "finish_reason", None),
    }


# ---------- Извлечение JSON из ответа модели ----------

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(.+?)\s*```", re.DOTALL)


def extract_json(text: str) -> dict | list | None:
    """
    Пытается извлечь JSON из ответа модели.
    Порядок попыток:
      1. Ответ целиком — валидный JSON.
      2. JSON внутри markdown-блока ```json ... ```.
      3. Первый сбалансированный { ... } или [ ... ].
    Возвращает распарсенный объект или None.
    """
    if not text:
        return None

    # 1. Целиком
    try:
        return json.loads(text.strip())
    except Exception:
        pass

    # 2. Markdown-блок
    m = _JSON_BLOCK_RE.search(text)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except Exception:
            pass

    # 3. Первый сбалансированный {...} или [...]
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = text.find(open_ch)
        if start == -1:
            continue
        depth = 0
        for i in range(start, len(text)):
            if text[i] == open_ch:
                depth += 1
            elif text[i] == close_ch:
                depth -= 1
                if depth == 0:
                    candidate = text[start:i + 1]
                    try:
                        return json.loads(candidate)
                    except Exception:
                        break
    return None


def ask_json(prompt: str, **kwargs) -> tuple[dict | list | None, dict]:
    """
    Запрос, возвращающий (parsed_json, raw_result).
    parsed_json = None, если JSON не удалось извлечь.
    """
    raw = ask(prompt, **kwargs)
    return extract_json(raw["text"]), raw