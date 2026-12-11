"""Figures of the introduction."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import *  # noqa: E402,F403


def overview():
    fig, ax = diagram(h=2.25, ylim=(0, 36))
    box(ax, 1, 15, 24, 14, "input", "คำสั่ง + ชื่อสนาม")
    box(ax, 38, 15, 24, 14, "pipeline ของคุณ", "กฎ / LLM / model ที่ฝึกเอง", fill=TINT, lw=1.6)
    box(ax, 75, 15, 24, 14, "plan", "JSON list ของ tool call")
    arrow(ax, (25, 22), (38, 22))
    arrow(ax, (62, 22), (75, 22))
    box(ax, 38, 1, 24, 8, "arenas.json · tools.json", size=7.8, weight="normal")
    arrow(ax, (50, 9), (50, 15))
    note(ax, 13, 32.5, '"bring me a coke from the cabinet"', ha="center", color=INK)
    note(ax, 87, 32.5, "navigate → find_object → …", ha="center", color=INK)
    box(ax, 75, 1, 24, 8, "คะแนน 0 ถึง 1", size=7.8, weight="normal")
    arrow(ax, (87, 15), (87, 9))
    save(fig, "ch0_overview")


if __name__ == "__main__":
    overview()
