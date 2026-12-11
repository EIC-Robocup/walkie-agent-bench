"""Figures of chapter 8: improving."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import *  # noqa: E402,F403


def loop():
    fig, ax = diagram(h=1.9, ylim=(0, 30))
    steps = [("วัดบน dev", "แยกตาม style และ kind"), ("อ่านข้อที่ผิด", "อย่างน้อย 20 ข้อ"),
             ("ตั้งสมมติฐาน", "ผิดเพราะอะไรมากที่สุด"), ("แก้ทีละอย่าง", "จดก่อนและหลัง")]
    for i, (name, sub) in enumerate(steps):
        x = 1 + i * 25.5
        box(ax, x, 14, 21, 12, name, sub, fill=TINT if i == 1 else "white")
        if i:
            arrow(ax, (x - 4.5, 20), (x, 20))
    ax.plot([88, 88, 11.5], [14, 5, 5], color=INK, lw=0.9)
    arrow(ax, (11.5, 5), (11.5, 14))
    note(ax, 50, 2.2, "ทำซ้ำ ส่ง Kaggle เมื่อ dev ดีขึ้นจริง", ha="center")
    save(fig, "ch8_loop")


if __name__ == "__main__":
    loop()
