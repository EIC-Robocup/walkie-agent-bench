"""English text for the figures. style.py applies it when GUIDE_LANG=en, and
save() stops if any Thai is left, so a new Thai label cannot slip through."""

TEXT = {
    # chapter 0
    "คำสั่ง + ชื่อสนาม": "command + arena name",
    "pipeline ของคุณ": "your pipeline",
    "กฎ / LLM / model ที่ฝึกเอง": "rules / LLM / fine-tuned",
    "JSON list ของ tool call": "JSON list of tool calls",
    "คะแนน 0 ถึง 1": "score, 0 to 1",
    # chapter 1
    "ไม่มีเลย": "none",
    "จำนวนขั้นในแผน": "steps in the plan",
    "% ของโจทย์ใน task นั้น": "% of that task's rows",
    # chapter 2
    "gpsr: me อยู่ที่ instruction point": "gpsr: me is at the instruction point",
    "finals: me อยู่ตรงที่หุ่นยนต์พบเขา": "finals: me is where the robot met them",
    "กลับมา deliver ให้ me": "back to deliver to me",
    "ไปที่ปัญหา": "go to the problem",
    "บอกว่าเจออะไร": "say what it is",
    "pick → navigate(ที่เก็บประจำ) → place": "pick → navigate(default location) → place",
    "ทำตามคำขอแบบ gpsr": "carry out the request as in gpsr",
    # chapter 3
    "เฉลย": "Answer",
    "คุณตอบ": "Yours",
    "เครดิต": "Credit",
    "ถูกทั้งหมด": "all correct",
    "เกินมา 1 ขั้น": "one extra step",
    "ขาด pick": "pick missing",
    "find_object ผิดของ": "wrong find_object",
    "ขาด navigate ขากลับ": "return navigate missing",
    "ย้อนลำดับทั้งแผน": "whole plan reversed",
    "แผนว่าง []": "empty plan []",
    "คะแนนของข้อนั้น": "score of the row",
    # chapter 4
    "เข้าแข่งผ่านลิงก์": "use the invite link",
    "ดูคะแนน dev": "read the dev score",
    "ได้ submission.csv": "submission.csv",
    "ดู leaderboard": "see the leaderboard",
    "คะแนนเฉลี่ย": "mean score",
    # chapter 5
    "เครื่องมือ": "tools",
    "กติกา": "rules",
    "สนาม": "arena",
    "ตัวอย่าง 4 ข้อ": "4 examples",
    "คำถาม": "question",
    "นับด้วย tokenizer ของ Qwen3": "counted with the Qwen3 tokenizer",
    "คำตอบ": "answer",
    "เหมือนกันทุกแบบ": "the same for all",
    "Qwen3-4B บน GPU T4 ของ Kaggle": "Qwen3-4B on a Kaggle T4 GPU",
    "ส่งไปที่ OpenRouter ต้องมี API key": "sent to OpenRouter, needs an API key",
    "Ollama หรือ vLLM ในเครื่องของคุณ": "Ollama or vLLM on your machine",
    # chapter 6
    "น้ำหนักเดิม แช่แข็งไว้ ไม่เปลี่ยน": "original weights, frozen",
    "ลดมิติ": "down to r",
    "ขยายกลับ": "back up",
    "ฝึกเฉพาะสองกล่องนี้": "only these two train",
    "คำศัพท์สนาม": "arena words",
    "<จบ>": "<end>",
    # chapter 7
    "เลือกเครื่องมือ": "picks a tool",
    "แตกเป็นขั้นย่อย": "into basic steps",
    "ส่วนนี้คือสิ่งที่ส่งเข้า Kaggle": "this row is what you submit to Kaggle",
    # chapter 8
    "วัดบน dev": "Measure on dev",
    "แยกตาม style และ kind": "by style and kind",
    "อ่านข้อที่ผิด": "Read the mistakes",
    "อย่างน้อย 20 ข้อ": "at least 20 rows",
    "ตั้งสมมติฐาน": "Form a hypothesis",
    "ผิดเพราะอะไรมากที่สุด": "what fails most?",
    "แก้ทีละอย่าง": "Change one thing",
    "จดก่อนและหลัง": "note before and after",
    "ทำซ้ำ ส่ง Kaggle เมื่อ dev ดีขึ้นจริง": "repeat; submit when dev really improves",
}

# labels with a number in them: (pattern, replacement), tried when TEXT has no match
PATTERNS = [
    (r"^(train|test) \(([\d,]+) ข้อ\)$", r"\1 (\2 rows)"),
    (r"^สำนวน \(dev (\d+) ข้อ\)$", r"style (dev, \1 rows)"),
    (r"^([\d,]+)  \(จาก train\)$", r"\1  (from train)"),
]


def english(s):
    import re
    if not isinstance(s, str) or s in TEXT:
        return TEXT.get(s, s) if isinstance(s, str) else s
    for pattern, new in PATTERNS:
        s = re.sub(pattern, new, s)
    return s
