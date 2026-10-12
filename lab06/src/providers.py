"""
Единые обёртки для локальной (LM Studio) и облачной (OpenRouter) моделей.
Обе совместимы с OpenAI API. Поддерживается потоковый режим для TTFT.
"""

import os
import warnings
from typing import Generator

from dotenv import load_dotenv
from openai import OpenAI

warnings.filterwarnings("ignore", category=UserWarning, module="requests")
load_dotenv()


def _env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None:
        raise RuntimeError(f"Не задана переменная окружения {name}")
    return value.strip()


LOCAL_URL = _env("LOCAL_URL", "http://localhost:1234/v1")
LOCAL_MODEL = _env("LOCAL_MODEL", "google/gemma-3-4b")
LOCAL_THINK = _env("LOCAL_THINK", "false").lower() == "true"

CLOUD_API_KEY = _env("CLOUD_API_KEY")
CLOUD_BASE_URL = _env("CLOUD_BASE_URL", "https://openrouter.ai/api/v1")
CLOUD_MODEL = _env("CLOUD_MODEL")

TEMPERATURE = float(_env("TEMPERATURE", "0.2"))
MAX_TOKENS = int(_env("MAX_TOKENS", "4000"))

local_client = OpenAI(base_url=LOCAL_URL, api_key="lm-studio")
cloud_client = OpenAI(base_url=CLOUD_BASE_URL, api_key=CLOUD_API_KEY)


def _prepare_messages(system: str, user: str) -> list[dict]:
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def stream_local(system: str, user: str) -> Generator[dict, None, None]:
    """Потоковая выдача локальной модели. Yield: {'text': str, 'usage': dict|None}."""
    extra = {}
    # Отдельные сборки LM Studio поддерживают "think"; иначе параметр игнорируется
    if LOCAL_THINK:
        extra["extra_body"] = {"think": True}

    stream = local_client.chat.completions.create(
        model=LOCAL_MODEL,
        messages=_prepare_messages(system, user),
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        stream=True,
        stream_options={"include_usage": True},
        **extra,
    )

    for chunk in stream:
        text = ""
        usage = None
        if chunk.choices and chunk.choices[0].delta:
            text = chunk.choices[0].delta.content or ""
        if getattr(chunk, "usage", None):
            usage = {
                "prompt_tokens": chunk.usage.prompt_tokens,
                "completion_tokens": chunk.usage.completion_tokens,
            }
        yield {"text": text, "usage": usage}


def stream_cloud(system: str, user: str) -> Generator[dict, None, None]:
    """Потоковая выдача облачной модели через OpenRouter."""
    stream = cloud_client.chat.completions.create(
        model=CLOUD_MODEL,
        messages=_prepare_messages(system, user),
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        stream=True,
        stream_options={"include_usage": True},
    )

    for chunk in stream:
        text = ""
        usage = None
        if chunk.choices and chunk.choices[0].delta:
            text = chunk.choices[0].delta.content or ""
        if getattr(chunk, "usage", None):
            usage = {
                "prompt_tokens": chunk.usage.prompt_tokens,
                "completion_tokens": chunk.usage.completion_tokens,
            }
        yield {"text": text, "usage": usage}


def get_stream(provider: str):
    if provider == "local":
        return stream_local
    if provider == "cloud":
        return stream_cloud
    raise ValueError(f"Неизвестный провайдер: {provider}")


def get_model_name(provider: str) -> str:
    return LOCAL_MODEL if provider == "local" else CLOUD_MODEL