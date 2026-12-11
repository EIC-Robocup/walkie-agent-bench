"""Figures of chapter 3: scoring. All scores come from walkie_metric itself."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from facts import *  # noqa: E402,F403
from style import *  # noqa: E402,F403


def alignment():
    fig, ax = diagram(h=2.35, ylim=(0, 38))
    gold = ["navigate\ncabinet", "find_object\ncoke", "pick\ncoke", "navigate\ninstruction point", "deliver\ncoke, me"]
    pred = [gold[0], "find_object\npepsi", *gold[2:]]
    credit = [r"0.5 \times 1", r"1 \times 0.4", r"1 \times 1", r"0.5 \times 1", r"1 \times 1"]
    ax.text(0, 33.8, "เฉลย", fontsize=8.6, fontweight="semibold", va="center")
    ax.text(0, 15.2, "คุณตอบ", fontsize=8.6, fontweight="semibold", va="center")
    for i in range(5):
        x, bad = 11 + i * 18, i == 1
        box(ax, x, 28, 16, 10, gold[i], size=7.6, weight="normal")
        box(ax, x, 10, 16, 10, pred[i], size=7.6, weight="normal", edge=ORANGE if bad else INK, lw=1.8 if bad else 0.9)
        ax.plot([x + 8] * 2, [20, 28], color=ORANGE if bad else BLUE, lw=1.6, ls="--" if bad else "-")
        tex(ax, x + 8, 4.5, credit[i], size=9.5)
    ax.text(0, 4.5, "เครดิต", fontsize=8.6, fontweight="semibold", va="center")
    save(fig, "ch3_alignment")


def mistakes():
    wrong = json.loads(json.dumps(COKE))
    wrong[1]["arguments"]["object"] = "pepsi"
    cases = [("ถูกทั้งหมด", COKE), ("เกินมา 1 ขั้น", COKE + [step("greet", person="Ana")]),
             ("ขาด pick", COKE[:2] + COKE[3:]), ("find_object ผิดของ", wrong),
             ("ขาด navigate ขากลับ", COKE[:3] + COKE[4:]), ("ย้อนลำดับทั้งแผน", COKE[::-1]), ("แผนว่าง []", [])]
    got = [score_plan(json.dumps(p), json.dumps(COKE)) for _, p in cases]
    for (name, _), g in zip(cases, got):
        print("   ", name, {k: round(v, 3) for k, v in g.items()})
    fig, ax = plt.subplots(figsize=(W * 0.8, 2.5))
    y = np.arange(len(cases))[::-1]
    soft, exact = np.array([g["step_f1"] / 2 for g in got]), np.array([g["exact"] / 2 for g in got])
    ax.barh(y, soft, color=BLUE, height=0.6, label="0.5 × step_f1")
    ax.barh(y, exact, left=soft, color=ORANGE, height=0.6, label="0.5 × exact")
    for yy, v in zip(y, soft + exact):
        ax.text(v + 0.012, yy, f"{v:.3f}", va="center", fontsize=8)
    ax.set_yticks(y, [c[0] for c in cases])
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 1.12)
    ax.set_xlabel("คะแนนของข้อนั้น")
    ax.legend(loc="lower right")
    save(fig, "ch3_mistakes")


if __name__ == "__main__":
    alignment()
    mistakes()
