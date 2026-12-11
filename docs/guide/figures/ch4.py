"""Figures of chapter 4: the first submission."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from facts import *  # noqa: E402,F403
from style import *  # noqa: E402,F403


def workflow():
    fig, ax = diagram(h=1.45, ylim=(0, 23))
    steps = [("Join", "เข้าแข่งผ่านลิงก์"), ("Copy & Edit", "notebook 01"), ("Run", "ดูคะแนน dev"),
             ("Save Version", "ได้ submission.csv"), ("Submit", "ดู leaderboard")]
    for i, (name, sub) in enumerate(steps):
        x = 0.5 + i * 20.5
        box(ax, x, 6, 16.5, 12, name, sub, fill=TINT if i == 2 else "white")
        if i:
            arrow(ax, (x - 4, 12), (x, 12))
    save(fig, "ch4_workflow")


def rules_by_style():
    dev = rule_baseline_on_dev()
    print("    dev", len(dev), round(dev.score.mean(), 3))
    fig, ax = plt.subplots(figsize=(W * 0.66, 2.4))
    styles = ["official", "reworded", "transcript"]
    for k, (task, color) in enumerate([("gpsr", BLUE), ("finals", ORANGE), ("multi", AQUA)]):
        mean = dev[dev.task == task].groupby("style").score.mean().reindex(styles)
        x = np.arange(3) + (k - 1) * 0.28
        ax.bar(x, mean, width=0.26, color=color, label=task)
        for xx, v in zip(x, mean):
            ax.text(xx, v + 0.02, f"{v:.2f}", ha="center", fontsize=8)
    ax.set_xticks(range(3), styles)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("คะแนนเฉลี่ย")
    ax.set_xlabel(f"สำนวน (dev {len(dev)} ข้อ)")
    ax.legend(ncols=3, loc="upper right", bbox_to_anchor=(1, 1.16))
    save(fig, "ch4_rules_by_style")


if __name__ == "__main__":
    workflow()
    rules_by_style()
