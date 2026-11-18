"""
Оркестратор для ЛР №12.
Запускает все этапы проверки безопасности по порядку.
"""
import subprocess
import sys
from pathlib import Path

# Определяем пути
BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR / "src"
PYTHON = sys.executable

# Настраиваем окружение, чтобы дочерние процессы видели модули из src
ENV = dict(__import__('os').environ)
ENV["PYTHONPATH"] = str(SRC_DIR)


def run_script(script_name: str, description: str):
    print("\n" + "=" * 70)
    print(f"ЗАПУСК: {description}")
    print(f"Файл: {script_name}")
    print("=" * 70 + "\n")

    script_path = SRC_DIR / script_name

    # Запускаем скрипт
    result = subprocess.run(
        [PYTHON, str(script_path)],
        cwd=str(BASE_DIR),
        env=ENV
    )

    if result.returncode != 0:
        print(f"\n[ОШИБКА] Скрипт {script_name} завершился с кодом {result.returncode}.")
        print("Пайплайн остановлен.")
        sys.exit(1)


def run_unittest():
    print("\n" + "=" * 70)
    print("ЗАПУСК: Полный набор unit-тестов (12 сценариев)")
    print("Файл: tests/test_security.py")
    print("=" * 70 + "\n")

    result = subprocess.run(
        [PYTHON, "-m", "unittest", "tests/test_security.py", "-v"],
        cwd=str(BASE_DIR),
        env=ENV
    )

    if result.returncode != 0:
        print("\n[ОШИБКА] Unit-тесты не пройдены.")
        sys.exit(1)


def run_llm_test():
    print("\n" + "=" * 70)
    print("ЗАПУСК: Интеграция с реальной LLM (опционально)")
    print("Файл: src/run_with_llm.py")
    print("=" * 70 + "\n")

    # Проверяем, есть ли файл run_with_llm.py, и запускаем его
    # Если LM Studio не запущен, скрипт может выдать ошибку API,
    # но это не должно прерывать общий пайплайн, поэтому check=False
    result = subprocess.run(
        [PYTHON, str(SRC_DIR / "run_with_llm.py")],
        cwd=str(BASE_DIR),
        env=ENV,
        check=False
    )

    if result.returncode != 0:
        print("\n[ВНИМАНИЕ] Тест с реальной LLM не прошел (возможно, LM Studio выключен).")
        print("Это не влияет на результаты статических тестов безопасности.")


def main():
    print("ЗАПУСК ЛАБОРАТОРНОЙ РАБОТЫ №12: БЕЗОПАСНОСТЬ LLM-АГЕНТОВ")

    # 1. Базовые тесты из методички (T1-T8)
    run_script("agent12_demo.py", "Базовые 8 тестов безопасности (T1–T8)")

    # 2. Дополнительные тесты (T9-T12)
    run_script("tests_extra.py", "Дополнительные тесты (T9–T12)")

    # 3. Полный прогон всех тестов через unittest
    run_unittest()

    # 4. Тест с реальной моделью (если она настроена)
    run_llm_test()

    print("\n" + "=" * 70)
    print("ВСЕ ЭТАПЫ ЗАВЕРШЕНЫ!")
    print("Проверьте папку results/ для получения таблиц и логов.")
    print("=" * 70)


if __name__ == "__main__":
    main()