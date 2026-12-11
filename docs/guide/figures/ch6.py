"""Figures of chapter 6: LoRA."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import *  # noqa: E402,F403


def lora():
    fig, ax = diagram(h=2.1, ylim=(0, 34))
    box(ax, 0.5, 11, 8, 10, "")
    tex(ax, 4.5, 16, "x", size=12)
    box(ax, 24, 18, 34, 14, " ", "น้ำหนักเดิม แช่แข็งไว้ ไม่เปลี่ยน", fill=TINT)
    tex(ax, 41, 27, "W", size=12)
    box(ax, 22, 1, 15, 11, " ", "ลดมิติ", edge=BLUE, lw=1.8)
    tex(ax, 29.5, 8.2, "A", size=12)
    box(ax, 45, 1, 15, 11, " ", "ขยายกลับ", edge=BLUE, lw=1.8)
    tex(ax, 52.5, 8.2, "B", size=12)
    arrow(ax, (8.5, 17), (24, 25))
    arrow(ax, (8.5, 15), (22, 6.5))
    arrow(ax, (37, 6.5), (45, 6.5))
    box(ax, 73, 11, 8, 10, "")
    tex(ax, 77, 16, "+", size=12)
    arrow(ax, (58, 25), (73, 17.5))
    arrow(ax, (60, 6.5), (73, 14.5))
    box(ax, 91, 11, 8, 10, "")
    tex(ax, 95, 16, "y", size=12)
    arrow(ax, (81, 16), (91, 16))
    note(ax, 66.5, 4.5, "ฝึกเฉพาะสองกล่องนี้", color=INK)
    save(fig, "ch6_lora")


def labels():
    fig, ax = diagram(h=1.45, ylim=(0, 23))
    cells = [("คำศัพท์สนาม", 26, 0), ("input", 15, 0), ('[{"name":', 17, 1), ('"navigate",', 18, 1), ("…", 8, 1), ("<จบ>", 10, 1)]
    ax.text(0, 17, "input_ids", fontsize=8, va="center")
    ax.text(0, 5, "labels", fontsize=8, va="center")
    x = 11
    for text, w, learn in cells:
        w *= 0.94
        box(ax, x, 12.5, w - 0.6, 9, text, size=7.6, weight="normal", fill="white" if learn else TINT)
        box(ax, x, 0.5, w - 0.6, 9, text if learn else "", size=7.6, weight="normal",
            fill="white" if learn else TINT, edge=BLUE if learn else INK, lw=1.6 if learn else 0.9)
        if not learn:
            tex(ax, x + (w - 0.6) / 2, 5, "-100", size=9)
        x += w
    save(fig, "ch6_labels")


if __name__ == "__main__":
    lora()
    labels()
