"""
Графики результатов итогового проекта (выполняется ПОСЛЕ run_all.py):
  fig_success_by_group.png — успешность по группам с знаменателями
  fig_latency.png          — задержки p50/p95 по конфигурациям
Читает results/summary.json (src/evaluation.py).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.font_manager as fm  # noqa: E402

# DejaVu Sans входит в поставку matplotlib; явный файл подключается, если найден
_DEJAVU = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"
if _DEJAVU.exists():
    fm.fontManager.addfont(str(_DEJAVU))
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

RESULTS = ROOT / "results"
summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
modes = summary["modes"]

# Палитра charts-skill: нейтральный серый + два акцента
COLORS = {"baseline": "#CBD5E1", "mvp": "#3AAFA9", "improved": "#4C6EF5"}
NAMES = {
    "baseline": "Baseline",
    "mvp": "MVP",
    "improved": "MVP + улучшение",
}
GROUP_LABELS = {
    "normal": "Обычные",
    "boundary": "Пограничные",
    "missing": "Отсутствие\nданных",
    "security": "Безопасность\nи сбои",
}

# ---------- Рис. 1: успешность по группам ----------
present = [m for m in ("baseline", "mvp", "improved") if m in modes]
groups = ["normal", "boundary", "missing", "security"]
n_groups = len(groups)
n_modes = len(present)
width = 0.26

fig, ax = plt.subplots(figsize=(9, 5.2), constrained_layout=True)
for i, mode in enumerate(present):
    vals, labels = [], []
    for g in groups:
        s = modes[mode]["success_by_group"].get(g, "0/0")
        passed, total = map(int, s.split("/"))
        vals.append(passed / total * 100 if total else 0)
        labels.append(s)
    xs = [j + (i - (n_modes - 1) / 2) * width for j in range(n_groups)]
    bars = ax.bar(xs, vals, width=width, color=COLORS[mode], label=NAMES[mode])
    for x, v, lab, bar in zip(xs, vals, labels, bars):
        ax.text(x, v + 2.5, lab, ha="center", va="bottom", fontsize=10,
                color="#374151", fontweight="bold")

ax.set_xticks(range(n_groups))
ax.set_xticklabels([GROUP_LABELS[g] for g in groups], fontsize=11)
ax.set_ylim(0, 118)
ax.set_yticks([0, 25, 50, 75, 100])
ax.set_ylabel("Доля пройденных кейсов, %", fontsize=11)
ax.set_title("Успешность по группам тестов: модель без данных проигрывает\n"
             "интеграции RAG + инструменты + политика (20 кейсов)",
             fontsize=13, fontweight="bold", pad=14)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", alpha=0.08)
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.02), ncols=3, frameon=False,
          fontsize=10)
fig.savefig(RESULTS / "fig_success_by_group.png", dpi=300)
plt.close(fig)

# ---------- Рис. 2: задержки ----------
fig, ax = plt.subplots(figsize=(9, 5.0), constrained_layout=True)
modes_r = list(reversed(present))  # снизу baseline
y = range(len(modes_r))
p50 = [modes[m]["latency"]["p50"] for m in modes_r]
p95 = [modes[m]["latency"]["p95"] for m in modes_r]
h = 0.32
bars50 = ax.barh([i + h / 2 for i in y], p50, height=h, color="#3AAFA9",
                 label="p50 (медиана)")
bars95 = ax.barh([i - h / 2 for i in y], p95, height=h, color="#CBD5E1",
                 label="p95")
for bars in (bars50, bars95):
    for bar in bars:
        w = bar.get_width()
        ax.text(w + max(p95) * 0.02, bar.get_y() + bar.get_height() / 2,
                f"{int(w)} мс", va="center", fontsize=10, color="#374151")

ax.set_yticks(list(y))
ax.set_yticklabels([NAMES[m] for m in modes_r], fontsize=11)
ax.set_xlim(0, max(p95) * 1.22)
ax.set_xlabel("Задержка сквозного ответа, мс", fontsize=11)
ax.set_title("Задержка ответа по конфигурациям (все 20 кейсов каждого режима)",
             fontsize=13, fontweight="bold", pad=14)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="x", alpha=0.08)
ax.legend(loc="lower right", frameon=False, fontsize=10)
fig.savefig(RESULTS / "fig_latency.png", dpi=300)
plt.close(fig)

for name in ("fig_success_by_group.png", "fig_latency.png"):
    p = RESULTS / name
    print(f"{name}: {p.stat().st_size/1024:.0f} KB")
