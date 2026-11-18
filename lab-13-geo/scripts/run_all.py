import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
ENV = dict(__import__('os').environ)
ENV["PYTHONPATH"] = str(BASE_DIR / "scripts")


def run_script(script_name, description):
    print("\n" + "=" * 70)
    print(f"ЗАПУСК: {description}")
    print(f"Файл: {script_name}")
    print("=" * 70 + "\n")

    script_path = BASE_DIR / "scripts" / script_name
    result = subprocess.run([PYTHON, str(script_path)], cwd=str(BASE_DIR), env=ENV)

    if result.returncode != 0:
        print(f"\n[ОШИБКА] Скрипт {script_name} завершился с кодом {result.returncode}.")
        sys.exit(1)


def run_tests():
    print("\n" + "=" * 70)
    print("ЗАПУСК: Обязательные тесты программы (5 штук)")
    print("Файл: scripts/test_geo_audit.py")
    print("=" * 70 + "\n")

    result = subprocess.run([PYTHON, "-m", "unittest", "scripts/test_geo_audit.py", "-v"], cwd=str(BASE_DIR), env=ENV)
    if result.returncode != 0:
        print("\n[ОШИБКА] Тесты не пройдены. Исправьте ошибки в geo_audit.py.")
        sys.exit(1)
    print("\n[OK] Все 5 тестов пройдены!")


def main():
    print("ЗАПУСК ЛАБОРАТОРНОЙ РАБОТЫ №13: GEO-АУДИТ")

    # 1. Запускаем тесты
    run_tests()

    # 2. Запускаем основной скрипт
    run_script("geo_audit.py", "Расчёт метрик GEO-аудита")

    # 3. Строим графики
    run_script("plot_charts.py", "Построение диаграмм для отчёта")

    print("\n" + "=" * 70)
    print("ВСЕ ЭТАПЫ ЗАВЕРШЕНЫ!")
    print("Проверьте папку results/ (summary.csv и charts/)")
    print("=" * 70)


if __name__ == "__main__":
    main()