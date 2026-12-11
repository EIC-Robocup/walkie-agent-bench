"""Figures of chapter 7: designing your own tools."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import *  # noqa: E402,F403


def expand():
    fig, ax = diagram(h=2.5, ylim=(0, 40))
    box(ax, 1, 22, 20, 12, "model", "เลือกเครื่องมือ")
    box(ax, 33, 22, 31, 12, "bring_to_me", "object=coke, source=cabinet", fill=TINT, lw=1.6)
    box(ax, 76, 22, 23, 12, "expand", "แตกเป็นขั้นย่อย")
    arrow(ax, (21, 28), (33, 28))
    arrow(ax, (64, 28), (76, 28))
    steps = ["navigate", "find_object", "pick", "navigate", "deliver"]
    for i, name in enumerate(steps):
        box(ax, 1 + i * 20, 5, 18, 8, name, size=7.8, weight="normal")
        if i:
            arrow(ax, (1 + i * 20 - 2, 9), (1 + i * 20, 9))
    ax.plot([87.5, 87.5, 10], [22, 17.5, 17.5], color=INK, lw=0.9)
    arrow(ax, (10, 17.5), (10, 13))
    note(ax, 50, 1.8, "ส่วนนี้คือสิ่งที่ส่งเข้า Kaggle", ha="center")
    save(fig, "ch7_expand")


if __name__ == "__main__":
    expand()
