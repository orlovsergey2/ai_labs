"""
Утилиты для сохранения результатов лабораторной работы.
Все артефакты складываются в results/<task_name>/<timestamp>/.
"""
from __future__ import annotations

import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_ROOT = PROJECT_ROOT / "results"


def _ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def make_run_dir(task_name: str, timestamp: bool = True) -> Path:
    """Создать папку для прогона задания."""
    base = _ensure_dir(RESULTS_ROOT / task_name)
    if timestamp:
        run_dir = base / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    else:
        run_dir = base
    return _ensure_dir(run_dir)


def save_text(run_dir: Path, filename: str, content: str) -> Path:
    path = run_dir / filename
    path.write_text(content, encoding="utf-8")
    return path


def save_json(run_dir: Path, filename: str, data: Any) -> Path:
    path = run_dir / filename
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def save_csv(run_dir: Path, filename: str, rows: list[dict]) -> Path:
    path = run_dir / filename
    if not rows:
        path.write_text("", encoding="utf-8")
        return path
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


def save_markdown_table(run_dir: Path, filename: str, rows: list[dict],
                        title: str = "") -> Path:
    path = run_dir / filename
    lines: list[str] = []
    if title:
        lines.append(f"# {title}\n")
    if rows:
        headers = list(rows[0].keys())
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("|" + "|".join(["---"] * len(headers)) + "|")
        for r in rows:
            lines.append("| " + " | ".join(str(r.get(h, "")) for h in headers) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def save_meta(run_dir: Path, meta: dict) -> Path:
    return save_json(run_dir, "_meta.json", meta)


def get_run_meta(model: str, extra: dict | None = None) -> dict:
    import platform
    try:
        import psutil
        ram_gb = round(psutil.virtual_memory().total / 1024**3, 2)
    except ImportError:
        ram_gb = None

    meta = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "model": model,
        "os": platform.platform(),
        "python": platform.python_version(),
        "cpu": platform.processor(),
        "cpu_count": os.cpu_count(),
        "ram_gb": ram_gb,
    }
    if extra:
        meta.update(extra)
    return meta


def log(run_dir: Path, message: str) -> None:
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {message}\n"
    with (run_dir / "run.log").open("a", encoding="utf-8") as f:
        f.write(line)
    print(message)