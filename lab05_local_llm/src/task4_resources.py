"""
Задание 5. Наблюдение за ресурсами.
RAM измеряется по процессу LM Studio (RSS), а не по всей системе.
"""

import threading
import time

import psutil

from client import ask, MODEL
from saver import (
    make_run_dir, save_csv, save_markdown_table, save_meta,
    get_run_meta, log,
)

# Имя процесса LM Studio (уточните в диспетчере задач при необходимости)
LM_PROCESS_NAMES = ["LM Studio.exe", "LM Studio", "lms.exe", "lmstudio.exe"]


def find_lm_process() -> psutil.Process | None:
    """Найти процесс LM Studio по имени."""
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info["name"] or ""
            if any(name.lower() == target.lower() for target in LM_PROCESS_NAMES):
                return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None


def snapshot(proc: psutil.Process | None) -> dict:
    """Снимок RAM/CPU. Если процесс найден — метрики по нему, иначе по системе."""
    cpu = psutil.cpu_percent(interval=0.5)

    if proc is not None:
        try:
            ram_proc = round(proc.memory_info().rss / 1024**3, 2)
            cpu_proc = proc.cpu_percent(interval=None)
            return {
                "ram_process_gb": ram_proc,
                "cpu_process_percent": round(cpu_proc, 1),
                "cpu_system_percent": cpu,
            }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    vm = psutil.virtual_memory()
    return {
        "ram_process_gb": None,
        "cpu_process_percent": None,
        "cpu_system_percent": cpu,
        "ram_system_gb": round(vm.used / 1024**3, 2),
    }


def gpu_snapshot() -> dict:
    try:
        import pynvml
        pynvml.nvmlInit()
        h = pynvml.nvmlDeviceGetHandleByIndex(0)
        mem = pynvml.nvmlDeviceGetMemoryInfo(h)
        util = pynvml.nvmlDeviceGetUtilizationRates(h)
        return {
            "vram_gb": round(mem.used / 1024**3, 2),
            "gpu_percent": util.gpu,
        }
    except Exception:
        return {"vram_gb": "нет", "gpu_percent": "нет"}


def numeric_avg(samples: list[dict], key: str):
    vals = [s[key] for s in samples if isinstance(s.get(key), (int, float))]
    return round(sum(vals) / len(vals), 2) if vals else "нет"


def main():
    run_dir = make_run_dir("task4_resources")
    save_meta(run_dir, get_run_meta(MODEL))

    proc = find_lm_process()
    if proc is None:
        log(run_dir, "ВНИМАНИЕ: процесс LM Studio не найден. "
                     "Метрики RAM/CPU будут по всей системе.")
    else:
        log(run_dir, f"Найден процесс LM Studio: PID={proc.pid}, name={proc.name()}")

    log(run_dir, "Сбор базовых метрик...")
    before = {**snapshot(proc), **gpu_snapshot()}
    log(run_dir, f"До загрузки: {before}")

    log(run_dir, "Прогрев модели...")
    ask("Привет", max_tokens=8)
    time.sleep(2)

    after = {**snapshot(proc), **gpu_snapshot()}
    log(run_dir, f"После загрузки: {after}")

    samples: list[dict] = []
    stop = False

    def monitor():
        while not stop:
            samples.append({**snapshot(proc), **gpu_snapshot()})
            time.sleep(0.5)

    th = threading.Thread(target=monitor, daemon=True)
    th.start()
    log(run_dir, "Генерация длинного ответа...")
    ask("Напиши длинное эссе о защите информации в 500 слов.",
        max_tokens=900)
    stop = True
    th.join()

    during = {
        "ram_process_gb": numeric_avg(samples, "ram_process_gb"),
        "cpu_process_percent": numeric_avg(samples, "cpu_process_percent"),
        "cpu_system_percent": numeric_avg(samples, "cpu_system_percent"),
        "vram_gb": numeric_avg(samples, "vram_gb"),
        "gpu_percent": numeric_avg(samples, "gpu_percent"),
    }
    log(run_dir, f"Во время генерации: {during}")

    rows = [
        {"Показатель": "RAM процесса LM Studio, ГБ",
         "До загрузки модели": before.get("ram_process_gb"),
         "После загрузки": after.get("ram_process_gb"),
         "Во время генерации": during["ram_process_gb"]},
        {"Показатель": "CPU процесса LM Studio, %",
         "До загрузки модели": before.get("cpu_process_percent"),
         "После загрузки": after.get("cpu_process_percent"),
         "Во время генерации": during["cpu_process_percent"]},
        {"Показатель": "CPU всей системы, %",
         "До загрузки модели": before.get("cpu_system_percent"),
         "После загрузки": after.get("cpu_system_percent"),
         "Во время генерации": during["cpu_system_percent"]},
        {"Показатель": "VRAM, ГБ",
         "До загрузки модели": before.get("vram_gb"),
         "После загрузки": after.get("vram_gb"),
         "Во время генерации": during["vram_gb"]},
        {"Показатель": "Загрузка GPU, %",
         "До загрузки модели": before.get("gpu_percent"),
         "После загрузки": after.get("gpu_percent"),
         "Во время генерации": during["gpu_percent"]},
    ]

    save_csv(run_dir, "resources.csv", rows)
    save_markdown_table(run_dir, "resources.md", rows,
                        title="Задание 5. Использование ресурсов")
    save_csv(run_dir, "samples.csv", samples)
    log(run_dir, f"Сохранено {len(samples)} сырых замеров.")
    log(run_dir, "Готово.")


if __name__ == "__main__":
    main()