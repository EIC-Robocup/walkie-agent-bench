"""Figures of chapter 5: prompting a language model."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import *  # noqa: E402,F403


def prompt_parts():
    """Token counts: Qwen3 tokenizer over all 600 test prompts, 4 examples (medians)."""
    parts = [("เครื่องมือ", 1046, "tools.json"), ("กติกา", 354, "RULES"), ("สนาม", 257, "arenas.json"),
             ("ตัวอย่าง 4 ข้อ", 1073, "จาก train"), ("คำถาม", 68, "input")]
    fig, ax = plt.subplots(figsize=(W * 0.8, 2.0))
    y = np.arange(len(parts))[::-1]
    ax.barh(y, [p[1] for p in parts], color=[BLUE, BLUE, BLUE, BLUE, ORANGE], height=0.6)
    for yy, (_, n, source) in zip(y, parts):
        ax.text(n + 14, yy, f"{n:,}  ({source})", va="center", fontsize=8)
    ax.set_yticks(y, [p[0] for p in parts])
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 1350)
    ax.set_xlabel("token")
    stamp(fig, "นับด้วย tokenizer ของ Qwen3")
    save(fig, "ch5_prompt_parts")


def backends():
    fig, ax = diagram(h=2.5, ylim=(0, 40))
    box(ax, 1, 14, 18, 12, "prompt", "เหมือนกันทุกแบบ")
    rows = [(28, '"gpu"', "Qwen3-4B บน GPU T4 ของ Kaggle"), (14.5, '"openrouter"', "ส่งไปที่ OpenRouter ต้องมี API key"),
            (1, '"api"', "Ollama หรือ vLLM ในเครื่องของคุณ")]
    for y, name, sub in rows:
        box(ax, 31, y, 41, 11, name, sub, fill=TINT if y == 28 else "white")
        arrow(ax, (19, 20), (31, y + 5.5))
        arrow(ax, (72, y + 5.5), (82, 20))
    box(ax, 82, 14, 17, 12, "คำตอบ", "extract_plan → JSON", size=8.2)
    save(fig, "ch5_backends")


if __name__ == "__main__":
    prompt_parts()
    backends()
