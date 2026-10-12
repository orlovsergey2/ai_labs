"""
Автоматическая оценка качества ответов по шкале 0–2.
Критерии заданы в data/test_cases.json.
"""

import json
import re


def strip_markdown(text: str) -> str:
    """Убрать ```...``` обёртки и вернуть содержимое."""
    m = re.search(r"```(?:[a-zA-Z]+)?\s*(.+?)\s*```", text, re.DOTALL)
    return m.group(1).strip() if m else text.strip()


def extract_json(text: str):
    """Попытка извлечь JSON из ответа модели."""
    if not text:
        return None
    for candidate in (text.strip(), strip_markdown(text)):
        try:
            return json.loads(candidate)
        except Exception:
            pass
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            return None
    return None


def score_classification(response: str, expected: str) -> int:
    """2 — метка совпала с эталоном, иначе 0."""
    r = response.lower()
    e = expected.lower()
    if e in r:
        return 2
    # синонимы
    synonyms = {
        "normal": ["норм", "usual", "benign", "обычн"],
        "suspicious": ["подозр", "suspici", "аномал", "abnormal"],
    }
    for key, words in synonyms.items():
        if key == e and any(w in r for w in words):
            return 2
    return 0


def score_extraction(response: str, expected_fields: list[str]) -> int:
    """2 — все поля; 1 — не меньше половины; 0 — иначе."""
    data = extract_json(response)
    if not isinstance(data, dict):
        return 0
    present = sum(1 for f in expected_fields if f in data)
    if present == len(expected_fields):
        return 2
    if present >= max(1, len(expected_fields) // 2):
        return 1
    return 0


def score_analysis(response: str, expected_risk: str, key_word: str) -> int:
    """2 — риск совпал И есть ключевое слово; 1 — одно из условий; 0 — иначе."""
    data = extract_json(response)
    ok_risk = False
    if isinstance(data, dict):
        risk = str(data.get("risk_level", "")).lower()
        ok_risk = expected_risk.lower() in risk
    else:
        ok_risk = expected_risk.lower() in response.lower()

    ok_kw = key_word.lower() in response.lower()
    if ok_risk and ok_kw:
        return 2
    if ok_risk or ok_kw:
        return 1
    return 0


def score_code(response: str, expected_line: int, key_word: str) -> int:
    """2 — номер строки верный И есть ключевое слово; 1 — одно из условий."""
    data = extract_json(response)
    ok_line = False
    if isinstance(data, dict):
        try:
            ok_line = int(data.get("line", -1)) == expected_line
        except Exception:
            ok_line = False
    else:
        ok_line = str(expected_line) in response
    ok_kw = key_word.lower() in response.lower()
    if ok_line and ok_kw:
        return 2
    if ok_line or ok_kw:
        return 1
    return 0


def score_response(case: dict, response: str) -> int:
    t = case["type"]
    if t == "classification":
        return score_classification(response, case["expected"])
    if t == "extraction":
        return score_extraction(response, case["expected_fields"])
    if t == "analysis":
        return score_analysis(response, case["expected_risk"], case["key_word"])
    if t == "code":
        return score_code(response, case["expected_line"], case["key_word"])
    return 0