"""
Обёртка LLM: локальная (LM Studio) или облачная (OpenRouter).
Единый интерфейс — chat(messages) -> str.
"""

import warnings

from openai import OpenAI

from config import (
    LLM_BACKEND, TEMPERATURE, MAX_TOKENS,
    LOCAL_URL, LOCAL_API_KEY, LOCAL_MODEL,
    CLOUD_API_KEY, CLOUD_BASE_URL, CLOUD_MODEL,
)

warnings.filterwarnings("ignore", category=UserWarning, module="requests")


def _client():
    if LLM_BACKEND == "cloud":
        if not CLOUD_API_KEY:
            raise RuntimeError(
                "LLM_BACKEND=cloud, но CLOUD_API_KEY не задан в .env. "
                "Вставьте ключ OpenRouter или переключитесь на LLM_BACKEND=local."
            )
        return OpenAI(base_url=CLOUD_BASE_URL, api_key=CLOUD_API_KEY), CLOUD_MODEL
    return OpenAI(base_url=LOCAL_URL, api_key=LOCAL_API_KEY), LOCAL_MODEL


def chat(messages):
    client, model = _client()
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
    )
    return resp.choices[0].message.content


def backend_info():
    if LLM_BACKEND == "cloud":
        return {"backend": "cloud", "model": CLOUD_MODEL, "base_url": CLOUD_BASE_URL}
    return {"backend": "local", "model": LOCAL_MODEL, "base_url": LOCAL_URL}