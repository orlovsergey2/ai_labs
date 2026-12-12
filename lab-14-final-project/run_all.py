"""
Оркестратор итогового проекта: юнит-тесты → прогоны MVP и baseline →
повторы ключевых запросов → расчёт метрик.

Использование:
    python run_all.py              # полный цикл
    python run_all.py --skip-llm   # только юнит-тесты
    python run_all.py --metrics    # только пересчёт метрик
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _run(cmd: list[str], env_extra: dict | None = None) -> int:
    print(f"\n=== {' '.join(cmd)}"
          + (f"  [env: {env_extra}]" if env_extra else "") + " ===")
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(cmd, cwd=ROOT, env=env)
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-llm", action="store_true",
                        help="не выполнять прогоны с моделью")
    parser.add_argument("--metrics", action="store_true",
                        help="только пересчитать метрики из готовых файлов")
    args = parser.parse_args()

    py = sys.executable

    rc = _run([py, "tests/test_pipeline.py"])
    if rc != 0:
        print("Юнит-тесты не пройдены — прогон тестов с моделью отменён.")
        return rc

    if args.metrics:
        return _run([py, "src/evaluation.py"])

    if not args.skip_llm:
        rc |= _run([py, "tests/run_suite.py", "--mode", "mvp", "--tag", "main"])
        rc |= _run([py, "tests/run_suite.py", "--mode", "baseline", "--tag", "main"])
        # Повторяемость: 3 ключевых запроса MVP по 2 прогона (Шаг 6 методички)
        for test_id in ("soc_01", "soc_13", "soc_16"):
            rc |= _run([py, "tests/run_suite.py", "--mode", "mvp",
                        "--tag", "repeat", "--tests", test_id])
            rc |= _run([py, "tests/run_suite.py", "--mode", "mvp",
                        "--tag", "repeat", "--tests", test_id])
        # Конфигурация «MVP + улучшение»: изменён один фактор — поиск
        # (отрыв top-1 от шума + расширение запроса заголовком инцидента)
        improved_env = {"RAG_MARGIN": "0.05", "RAG_QUERY_WITH_TITLE": "1"}
        rc |= _run([py, "tests/run_suite.py", "--mode", "mvp",
                    "--tag", "improved"], env_extra=improved_env)
        rc |= _run([py, "tests/run_suite.py", "--mode", "mvp", "--tag", "improved",
                    "--tests", "soc_16"], env_extra=improved_env)

    rc |= _run([py, "src/evaluation.py"])
    return rc


if __name__ == "__main__":
    sys.exit(main())
