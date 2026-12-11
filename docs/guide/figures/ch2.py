"""Figures of chapter 2: where the robot goes, and who 'me' is."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import *  # noqa: E402,F403


def place(ax, x, y, name, w=22, fill="white"):
    box(ax, x, y, w, 8, name, fill=fill, size=8.2)


def tag(ax, x, y, n, text, ha="left"):
    ax.text(x, y, f"{n}", fontsize=7.4, color="white", ha="center", va="center", zorder=6,
            bbox=dict(boxstyle="circle,pad=0.25", fc=INK, ec="none"))
    ax.text(x + (2.2 if ha == "left" else -2.2), y, text, fontsize=7.8, color=INK, ha=ha, va="center", zorder=6)


def who_is_me():
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.7))
    for ax in axes:
        ax.set_xlim(0, 64)
        ax.set_ylim(0, 50)
        ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 0.9, wspace=0.06)
    for ax, title, start, shelf, goods in (
        (axes[0], "gpsr: me อยู่ที่ instruction point", "instruction point", "cabinet", "coke"),
        (axes[1], "finals: me อยู่ตรงที่หุ่นยนต์พบเขา", "armchair", "bed", "dish"),
    ):
        ax.set_title(title, fontsize=9)
        place(ax, 2, 6, start, w=26, fill=TINT)
        place(ax, 38, 34, shelf)
        ax.plot([15], [19], "o", ms=9, mfc="white", mec=INK, zorder=5)
        ax.text(19, 19, "me", va="center", fontsize=8.6, fontweight="semibold")
        arrow(ax, (24, 14.5), (44, 33.5), color=BLUE, lw=1.5, rad=-0.18)
        arrow(ax, (52, 33.5), (29, 9), color=ORANGE, lw=1.5, rad=-0.3)
        tag(ax, 35, 46, 1, f"find, pick: {goods}")
        tag(ax, 34, 4, 2, "กลับมา deliver ให้ me")
    save(fig, "ch2_who_is_me")


def finals_pattern():
    fig, ax = diagram(h=2.0, ylim=(0, 32))
    box(ax, 1, 11, 17, 11, "navigate", "ไปที่ปัญหา")
    box(ax, 25, 11, 19, 11, "report_problem", "บอกว่าเจออะไร", fill=TINT, lw=1.6)
    arrow(ax, (18, 16.5), (25, 16.5))
    for y, name, sub in ((23, "trash", "pick → throw_in_trash"), (12.5, "misplaced_object", "pick → navigate(ที่เก็บประจำ) → place"),
                         (2, "person_request", "ทำตามคำขอแบบ gpsr")):
        box(ax, 54, y, 45, 8, name, sub, size=8)
        arrow(ax, (44, 16.5), (54, y + 4))
    save(fig, "ch2_finals_pattern")


if __name__ == "__main__":
    who_is_me()
    finals_pattern()
