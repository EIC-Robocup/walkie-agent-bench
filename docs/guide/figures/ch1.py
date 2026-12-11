"""Figures of chapter 1: the data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from facts import *  # noqa: E402,F403
from style import *  # noqa: E402,F403


def arenas():
    names = ["template2026", "germanopen2026", "salvador2025", "incheon2026", "bangkok_home"]
    fig, axes = plt.subplots(1, 2, figsize=(W * 0.95, 2.1), sharey=True)
    y = np.arange(len(names))[::-1]
    for ax, (title, df, color) in zip(axes, [("train", TRAIN, BLUE), ("test", TEST, ORANGE)]):
        counts = df.arena.value_counts().reindex(names).fillna(0).astype(int)
        ax.barh(y, counts, color=color, height=0.6)
        for yy, v in zip(y, counts):
            ax.text(v + counts.max() * 0.02, yy, f"{v:,}" if v else "ไม่มีเลย", va="center", fontsize=8, color=INK)
        ax.set_title(f"{title} ({len(df):,} ข้อ)")
        ax.set_xlim(0, counts.max() * 1.18)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(y, names)
    fig.tight_layout(w_pad=2)
    save(fig, "ch1_arenas")


def plan_lengths():
    n = TRAIN.plan.map(lambda p: len(json.loads(p)))
    fig, ax = plt.subplots(figsize=(W * 0.72, 2.3))
    x = np.arange(1, n.max() + 1)
    for k, (task, color) in enumerate([("gpsr", BLUE), ("finals", ORANGE), ("multi", AQUA)]):
        share = n[TRAIN.task == task].value_counts(normalize=True).reindex(x).fillna(0) * 100
        ax.bar(x + (k - 1) * 0.28, share, width=0.28, color=color, label=task)
    ax.set_xlabel("จำนวนขั้นในแผน")
    ax.set_ylabel("% ของโจทย์ใน task นั้น")
    ax.set_xticks(x)
    ax.legend()
    save(fig, "ch1_plan_lengths")


if __name__ == "__main__":
    arenas()
    plan_lengths()
