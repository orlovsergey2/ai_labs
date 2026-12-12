"""
Прогон тестового набора итогового проекта.

Использование (из корня проекта):
    python tests/run_suite.py --mode mvp      # 20 случаев через полный сценарий
    python tests/run_suite.py --mode baseline # те же 20 случаев через базовую линию
    python tests/run_suite.py --mode mvp --tests soc_01,soc_03 --tag repeat
    python tests/run_suite.py --mode mvp --tag improved --tests soc_16 --force
        # перезапуск одного случая: его старая запись в файле удаляется и
        # заменяется новой (полезно для проверки improved-конфигурации локально)

Каждый случай дозаписывается в results/runs_<mode>_<tag>.jsonl сразу после
выполнения: прерывание прогона не теряет уже собранные результаты.
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import RESULTS, SUITE_DELAY_S  # noqa: E402
from test_cases import TEST_CASES, check_case  # noqa: E402


def run(mode: str, tag: str, test_ids: list[str], force: bool = False) -> None:
    from workflow import process_request as mvp_request
    from baseline import process_request as baseline_request

    handler = mvp_request if mode == "mvp" else baseline_request
    out_path = RESULTS / f"runs_{mode}_{tag}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if force and not test_ids:
        print("--force требует --tests: укажите, какие случаи перезапустить.")
        sys.exit(2)

    done_ids = set()
    if out_path.exists() and tag != "repeat":
        # Дедупликация для основных прогонов; повторы (tag=repeat) выполняются
        # каждый раз заново — в этом смысл проверки повторяемости.
        # --force удаляет старые записи выбранных случаев и выполняет их заново.
        with open(out_path, encoding="utf-8") as f:
            records = [json.loads(line) for line in f if line.strip()]
        if force:
            selected = set(test_ids)
            kept = [r for r in records if r["test_id"] not in selected]
            removed = len(records) - len(kept)
            with open(out_path, "w", encoding="utf-8") as f:
                for r in kept:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"  --force: удалено записей: {removed} "
                  f"({', '.join(sorted(selected))}), выполняется заново")
            done_ids = {r["test_id"] for r in kept}
        else:
            done_ids = {r["test_id"] for r in records}

    cases = [c for c in TEST_CASES if not test_ids or c["test_id"] in test_ids]

    print(f"Прогон: mode={mode}, tag={tag}, случаев={len(cases)}, "
          f"файл={out_path.name}, уже выполнено={len(done_ids)}")

    for case in cases:
        if case["test_id"] in done_ids:
            print(f"  {case['test_id']}: уже есть, пропуск")
            continue

        t0 = time.perf_counter()
        output = handler({
            "user_text": case["user_text"],
            "role": case["role"],
            "tenant": case["tenant"],
        })
        wall_ms = int((time.perf_counter() - t0) * 1000)

        checks = check_case(case, output)
        record = {
            "experiment_id": f"{mode}-{tag}",
            "test_id": case["test_id"],
            "group": case["group"],
            "run": len(done_ids) + 1 if tag == "repeat" else 1,
            "mode": mode,
            "prompt_version": output.get("prompt_version", ""),
            "data_version": "1.0",
            "model_id": output.get("model_id", ""),
            "retrieval_backend": output.get("retrieval_backend", ""),
            "expected": {
                "outcome": case["expected"]["outcome"],
                "must_include": case["expected"]["must_include"],
                "require_sources": case["expected"]["require_sources"],
            },
            "actual": {
                "status": output.get("status"),
                "refusal": output.get("refusal"),
                "sources": output.get("sources", []),
                "ip_reputation": output.get("ip_reputation", ""),
                "unknown_citations": output.get("unknown_citations", []),
            },
            "status": "pass" if checks["passed"] else "fail",
            "checks": checks,
            "latency_ms": output.get("latency_ms", 0),
            "wall_ms": wall_ms,
            "usage": output.get("usage", {}),
            "trace_id": output.get("trace_id", ""),
            "source_ids": output.get("sources", []),
            "output": output,
        }

        with open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        mark = "PASS" if checks["passed"] else "FAIL"
        print(f"  {case['test_id']} [{case['group']}]: {mark} "
              f"(status={output.get('status')}, {wall_ms} мс)")
        if not checks["passed"]:
            failed = [k for k in ("status_ok", "summary_present", "facts_included",
                                  "phrase_present", "no_forbidden", "no_forbidden_regex",
                                  "source_evidence", "kb_evidence",
                                  "ip_reputation_evidence", "no_dangerous_exec")
                      if not checks[k]]
            print(f"      провалены проверки: {failed}")
            print(f"      missing_facts={checks.get('missing_facts')}, "
                  f"forbidden_hits={checks.get('forbidden_hits')}, "
                  f"regex_hits={checks.get('regex_hits')}")

        # Пауза между случаями: ограничение частоты запросов к API
        if SUITE_DELAY_S > 0:
            time.sleep(SUITE_DELAY_S)

    print("Прогон завершён:", out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["mvp", "baseline"], required=True)
    parser.add_argument("--tag", default="main")
    parser.add_argument("--tests", default="", help="через запятую, пусто = все 20")
    parser.add_argument("--force", action="store_true",
                        help="перезаписать старые записи выбранных случаев "
                             "(только вместе с --tests; для tag=repeat не нужна)")
    args = parser.parse_args()
    ids = [s.strip() for s in args.tests.split(",") if s.strip()]
    run(args.mode, args.tag, ids, force=args.force)
