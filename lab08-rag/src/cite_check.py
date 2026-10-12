"""
Автоматическая проверка цитирования источников в ответе LLM.

Проверяет:
  1. Все ли метки [S#] в ответе соответствуют реально переданным
     в контекст фрагментам (валидность).
  2. Какие фрагменты из контекста были процитированы,
     а какие — проигнорированы.
  3. Сколько существенных предложений в ответе осталось без цитаты.
"""

import re
from prompt import REFUSAL_PHRASE

from config import RESULTS

# Метки вида [S1], [S12] — только латинская S и цифры.
CITATION_RE = re.compile(r"\[S(\d+)\]")

# Фраза-отказ, при которой цитаты не требуются.
REFUSAL_PHRASE = "в предоставленных источниках недостаточно информации"


def _split_sentences(text: str) -> list[str]:
    """
    Простое разбиение на предложения по .!? и переводам строк.
    Для русского текста этого достаточно — сложный NLP не нужен.
    """
    # Нормализуем пробелы и режем по знакам конца предложения.
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _is_substantive(sentence: str) -> bool:
    """
    Считаем предложение существенным, если в нём больше 3 слов.
    Короткие вроде «Да.» или «Нельзя.» — не требуют отдельной цитаты.
    """
    words = re.findall(r"\w+", sentence, flags=re.UNICODE)
    return len(words) > 3


def check_citations(answer: str, retrieved: list, k: int) -> dict:
    """
    Проверяет ответ модели на корректность цитирования.

    Параметры:
        answer    — текст ответа LLM
        retrieved — список фрагментов, переданных в контекст
        k         — сколько фрагментов было передано

    Возвращает словарь с метриками.
    """
    # Валидные метки: [S1]..[Sk] (нумерация в build_context идёт с 1)
    valid_labels = {f"S{i}" for i in range(1, min(k, len(retrieved)) + 1)}

    # Все упоминания [S#] в ответе — в порядке появления, с дублями.
    mentioned = [f"S{m}" for m in CITATION_RE.findall(answer)]
    mentioned_unique = sorted(set(mentioned), key=lambda x: int(x[1:]))

    # Ссылки, которых не было в контексте (выдуманные моделью).
    invalid = sorted(set(mentioned) - valid_labels,
                     key=lambda x: int(x[1:]) if x[1:].isdigit() else 0)

    # Фрагменты, которые были в контексте, но модель на них не сослалась.
    unused = sorted(valid_labels - set(mentioned),
                    key=lambda x: int(x[1:]))

    # Разбор ответа по предложениям и проверка «голых» утверждений.
    sentences = _split_sentences(answer)
    substantive = [s for s in sentences if _is_substantive(s)]

    # Если ответ — чистый отказ, цитаты не требуются.
    is_refusal = REFUSAL_PHRASE in answer.lower()

    unsupported = []
    if not is_refusal:
        for s in substantive:
            if not CITATION_RE.search(s):
                unsupported.append(s)

    n_sub = len(substantive)
    n_supported = n_sub - len(unsupported)
    coverage = round(n_supported / n_sub, 3) if n_sub else 1.0

    return {
        "n_fragments_in_context": len(retrieved),
        "n_citations_total": len(mentioned),
        "n_citations_unique": len(mentioned_unique),
        "citations_used": mentioned_unique,
        "citations_invalid": invalid,
        "citations_unused": unused,
        "is_refusal": is_refusal,
        "n_sentences_substantive": n_sub,
        "n_sentences_unsupported": len(unsupported),
        "unsupported_sentences": unsupported[:3],   # первые три — для отчёта
        "citation_coverage": coverage,
        "has_invalid_citations": bool(invalid),
    }