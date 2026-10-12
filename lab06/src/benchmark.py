"""
Главный скрипт ЛР6.
Прогоняет тестовый набор на локальной и облачной моделях,
собирает метрики, качество и сохраняет результаты.
"""

import json
import os
import time
from pathlib import Path

import pandas as pd

from providers import (
    get_stream, get_model_name, LOCAL_MODEL, CLOUD_MODEL,
    LOCAL_THINK, TEMPERATURE, MAX_TOKENS,
)
from metrics import timed_stream, system_snapshot, gpu_snapshot
from quality import score_response
from cost import project_cost, PRICE_IN, PRICE_OUT

CLOUD_PAUSE_S = float(os.getenv("CLOUD_PAUSE_S", "0"))
MAX_ATTEMPTS = int(os.getenv("MAX_ATTEMPTS", "3"))
RETRY_PAUSE_S = float(os.getenv("RETRY_PAUSE_S", "5"))
REPEAT_TEST_IDS = [x.strip() for x in os.getenv("REPEAT_TEST_IDS", "").split(",") if x.strip()]
REPEAT_COUNT = int(os.getenv("REPEAT_COUNT", "3"))

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)
(RESULTS / "charts").mkdir(exist_ok=True)


def load_cases() -> tuple[str, list[dict]]:
    data = json.loads((ROOT / "data" / "test_cases.json").read_text(encoding="utf-8"))
    return data["system_prompt"], data["cases"]


def call_with_retries(provider: str, system: str, user: str) -> dict:
    """Вызов с повторами при ошибке сервиса."""
    stream = get_stream(provider)
    last_err = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            r = timed_stream(stream, system=system, user=user)
            r["attempts"] = attempt
            return r
        except Exception as e:
            last_err = str(e)
            print(f"    ! попытка {attempt}: {e}")
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_PAUSE_S * attempt)
    return {
        "text": "",
        "ttft_s": None,
        "latency_s": None,
        "input_tokens": None,
        "output_tokens": None,
        "attempts": MAX_ATTEMPTS,
        "error": last_err,
    }


def run_once(provider: str, case: dict, system: str, tag: str) -> dict:
    """Один запрос + оценка качества + замер ресурсов (для локальной)."""
    model = get_model_name(provider)

    snap_before = {}
    if provider == "local":
        snap_before = {**system_snapshot(), **gpu_snapshot()}

    r = call_with_retries(provider, system, case["prompt"])

    snap_after = {}
    if provider == "local":
        snap_after = {**system_snapshot(), **gpu_snapshot()}

    score = score_response(case, r.get("text", "")) if r.get("text") else 0

    speed = None
    if r.get("output_tokens") and r.get("latency_s") and r.get("ttft_s") is not None:
        gen_time = max(r["latency_s"] - r["ttft_s"], 0.001)
        speed = round(r["output_tokens"] / gen_time, 2)

    return {
        "test_id": case["id"],
        "type": case["type"],
        "provider": provider,
        "model": model,
        "tag": tag,
        "prompt": case["prompt"][:100],
        "response": r.get("text", ""),
        "latency_s": r.get("latency_s"),
        "ttft_s": r.get("ttft_s"),
        "input_tokens": r.get("input_tokens"),
        "output_tokens": r.get("output_tokens"),
        "tokens_per_s": speed,
        "score": score,
        "attempts": r.get("attempts", 1),
        "error": r.get("error", ""),
        "cpu_percent": snap_after.get("cpu_percent"),
        "ram_percent": snap_after.get("ram_percent"),
        "ram_used_gb": snap_after.get("ram_used_gb"),
        "vram_mib": snap_after.get("vram_mib"),
        "gpu_percent": snap_after.get("gpu_percent"),
    }


def main():
    system, cases = load_cases()
    print(f"Загружено тестов: {len(cases)}")
    print(f"Локальная: {LOCAL_MODEL} (think={LOCAL_THINK})")
    print(f"Облачная:  {CLOUD_MODEL}")
    print(f"Параметры: temperature={TEMPERATURE}, max_tokens={MAX_TOKENS}\n")

    rows: list[dict] = []

    # Основной прогон
    for provider in ("local", "cloud"):
        print(f"\n=== Основной прогон: {provider} ===")
        for case in cases:
            print(f"  [{case['id']}] {case['type']}...", end=" ", flush=True)
            row = run_once(provider, case, system, tag="main")
            rows.append(row)
            print(f"{row['latency_s']}с score={row['score']} "
                  f"tok={row['input_tokens']}/{row['output_tokens']}")
            if provider == "cloud" and CLOUD_PAUSE_S > 0:
                time.sleep(CLOUD_PAUSE_S)

    # Повторные прогоны
    if REPEAT_TEST_IDS:
        print(f"\n=== Повторные измерения ({REPEAT_COUNT} повторов): {REPEAT_TEST_IDS} ===")
        for provider in ("local", "cloud"):
            print(f"\n--- {provider} ---")
            for case in cases:
                if case["id"] not in REPEAT_TEST_IDS:
                    continue
                for rep in range(1, REPEAT_COUNT + 1):
                    print(f"  [{case['id']}] rep{rep}...", end=" ", flush=True)
                    row = run_once(provider, case, system, tag=f"rep{rep}")
                    rows.append(row)
                    print(f"{row['latency_s']}с score={row['score']}")
                    if provider == "cloud" and CLOUD_PAUSE_S > 0:
                        time.sleep(CLOUD_PAUSE_S)

    # ---- Сохранение сырых результатов ----
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "raw_results.csv", index=False, encoding="utf-8")

    # ---- Агрегация по типам ----
    agg_type = (df.groupby(["provider", "type"])
                  .agg(avg_score=("score", "mean"),
                       avg_latency_s=("latency_s", "mean"),
                       avg_ttft_s=("ttft_s", "mean"),
                       median_latency_s=("latency_s", "median"),
                       n=("score", "count"))
                  .reset_index())
    agg_type.to_csv(RESULTS / "summary_by_type.csv", index=False, encoding="utf-8")

    # ---- Сводка по моделям ----
    summary_rows = []
    for p in ("local", "cloud"):
        sub = df[(df["provider"] == p) & (df["tag"] == "main")]
        if sub.empty:
            continue
        summary_rows.append({
            "provider": p,
            "model": sub["model"].iloc[0],
            "avg_score": round(sub["score"].mean(), 3),
            "fully_correct_share": round((sub["score"] == 2).mean(), 3),
            "avg_latency_s": round(sub["latency_s"].dropna().mean(), 3),
            "median_latency_s": round(sub["latency_s"].dropna().median(), 3),
            "avg_ttft_s": round(sub["ttft_s"].dropna().mean(), 3),
            "avg_tokens_per_s": round(sub["tokens_per_s"].dropna().mean(), 2),
            "input_tokens_total": int(sub["input_tokens"].dropna().sum()),
            "output_tokens_total": int(sub["output_tokens"].dropna().sum()),
            "errors": int((sub["error"] != "").sum()),
            "retries": int((sub["attempts"] > 1).sum()),
            "max_cpu_percent": round(sub["cpu_percent"].dropna().max(), 1)
                                if sub["cpu_percent"].notna().any() else None,
            "max_ram_used_gb": round(sub["ram_used_gb"].dropna().max(), 2)
                                if sub["ram_used_gb"].notna().any() else None,
            "max_vram_mib": int(sub["vram_mib"].dropna().max())
                             if sub["vram_mib"].notna().any() else None,
            "max_gpu_percent": round(sub["gpu_percent"].dropna().max(), 1)
                                if sub["gpu_percent"].notna().any() else None,
        })
    pd.DataFrame(summary_rows).to_csv(RESULTS / "summary.csv",
                                       index=False, encoding="utf-8")

    # ---- Повторные измерения ----
    rep_df = df[df["tag"].str.startswith("rep")]
    if not rep_df.empty:
        repeats = (rep_df.groupby(["test_id", "provider", "model"])
                        .agg(mean=("latency_s", "mean"),
                             std=("latency_s", "std"),
                             min=("latency_s", "min"),
                             max=("latency_s", "max"),
                             n=("latency_s", "count"))
                        .reset_index())
        repeats.to_csv(RESULTS / "repeats.csv", index=False, encoding="utf-8")

    # ---- Стоимость облака ----
    cost = project_cost(rows, n_requests=1000)
    (RESULTS / "cloud_cost.json").write_text(
        json.dumps(cost, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- Конфиг ----
    config = {
        "local_model": LOCAL_MODEL,
        "local_think": LOCAL_THINK,
        "cloud_model": CLOUD_MODEL,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "price_input_per_1m_usd": PRICE_IN * 1_000_000,
        "price_output_per_1m_usd": PRICE_OUT * 1_000_000,
        "cloud_pause_s": CLOUD_PAUSE_S,
        "max_attempts": MAX_ATTEMPTS,
        "repeat_test_ids": REPEAT_TEST_IDS,
        "repeat_count": REPEAT_COUNT,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (RESULTS / "config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- Печать сводки ----
    print("\n===== СВОДКА =====")
    print(pd.DataFrame(summary_rows).to_string(index=False))
    print("\n===== КАЧЕСТВО ПО ТИПАМ =====")
    print(agg_type.to_string(index=False))
    print("\n===== СТОИМОСТЬ ОБЛАКА =====")
    print(json.dumps(cost, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()