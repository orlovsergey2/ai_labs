"""
Оркестратор для запуска всех этапов ЛР9 по порядку.
Запускает: evaluate.py -> generate.py -> charts.py
"""
import subprocess
import sys
from pathlib import Path


def main():
    # Определяем корень лабораторной
    BASE_DIR = Path(__file__).resolve().parent
    src_dir = BASE_DIR / "src"

    # Список скриптов в порядке выполнения
    scripts = [
        ("1. Эксперименты поиска (chunk_size, overlap, top-k, hybrid)", src_dir / "evaluate.py"),
        ("2. Оценка качества генерации LLM", src_dir / "generate.py"),
        ("3. Построение графиков", src_dir / "charts.py")
    ]

    python_exe = sys.executable

    for title, script_path in scripts:
        print("\n" + "=" * 70)
        print(f"ЗАПУСК: {title}")
        print(f"Файл: {script_path.name}")
        print("=" * 70 + "\n")

        # Запускаем скрипт через subprocess
        result = subprocess.run(
            [python_exe, str(script_path)],
            cwd=str(BASE_DIR)  # Запускаем так, как будто мы находимся в папке lab09
        )

        if result.returncode != 0:
            print(f"\n[ОШИБКА] Скрипт {script_path.name} завершился с ошибкой.")
            print("Проверьте вывод выше. Пайплайн остановлен.")
            sys.exit(1)

    print("\n" + "=" * 70)
    print("ВСЕ ЭТАПЫ УСПЕШНО ВЫПОЛНЕНЫ!")
    print(f"Результаты лежат в: {BASE_DIR / 'results'}")
    print(f"Графики лежат в:    {BASE_DIR / 'figures'}")
    print("=" * 70)


if __name__ == "__main__":
    main()