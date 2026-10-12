"""
Расчёт стоимости облачного инференса.
"""

import os

PRICE_IN = float(os.getenv("CLOUD_PRICE_IN", "0")) / 1_000_000
PRICE_OUT = float(os.getenv("CLOUD_PRICE_OUT", "0")) / 1_000_000


def request_cost(input_tokens: int | None, output_tokens: int | None) -> float:
    i = input_tokens or 0
    o = output_tokens or 0
    return round(i * PRICE_IN + o * PRICE_OUT, 8)


def project_cost(rows: list[dict], n_requests: int = 1000) -> dict:
    """Оценить стоимость N запросов на основе среднего расхода облака."""
    cloud_rows = [r for r in rows
                  if r["provider"] == "cloud"
                  and r.get("input_tokens")
                  and r.get("output_tokens")]
    if not cloud_rows:
        return {"error": "нет данных по облаку"}

    avg_in = sum(r["input_tokens"] for r in cloud_rows) / len(cloud_rows)
    avg_out = sum(r["output_tokens"] for r in cloud_rows) / len(cloud_rows)
    per_req = request_cost(avg_in, avg_out)

    return {
        "avg_input_tokens": round(avg_in, 1),
        "avg_output_tokens": round(avg_out, 1),
        "cost_per_request_usd": round(per_req, 8),
        "cost_1000_usd": round(per_req * 1_000, 6),
        "cost_100000_usd": round(per_req * 100_000, 6),
        "n_requests_evaluated": n_requests,
    }