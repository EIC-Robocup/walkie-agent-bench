# walkie-agent-bench

ชุดทดสอบการวางแผนของหุ่นยนต์ในรายการ RoboCup@Home (**GPSR**, **Finals** และ **Multi** ซึ่งเป็นสามคำสั่งรวดเดียว):
รับคำสั่งภาษาอังกฤษ → ตอบเป็นลำดับ tool call → ให้คะแนนเทียบเฉลย

```
"bring me a coke from the cabinet"
  → navigate(cabinet) → find_object(coke) → pick(coke) → navigate(instruction point) → deliver(coke, me)
```

repo นี้ใช้สองงาน โดยใช้ข้อมูลและตัวให้คะแนนชุดเดียวกัน

| ต้องการ | เริ่มที่ |
|---|---|
| จัดแข่ง / อบรมน้องบน Kaggle | [kaggle/HOST_GUIDE.md](kaggle/HOST_GUIDE.md), [docs/WORKSHOP.md](docs/WORKSHOP.md) |
| วัดผล pipeline ของทีม | [docs/PIPELINES.md](docs/PIPELINES.md) |

## เริ่มใช้

```bash
uv sync
uv run walkie-bench run --pipeline rule_based          # วัด baseline บน dev (ไม่ต้องมี GPU)

# ใช้ language model เลือกได้ว่าจะรันที่ไหน
uv run walkie-bench run --pipeline llm -o backend=openrouter --limit 30   # ต้องมี OPENROUTER_API_KEY
uv run walkie-bench run --pipeline llm -o backend=gpu                     # ต้องมี torch และ transformers
```

น้องออกแบบเครื่องมือใหญ่จากเครื่องมือย่อย 18 ตัวได้เอง โดยเฉลยและคะแนนไม่เปลี่ยน ดู
[notebook 04](notebooks/04_design_tools.ipynb) และ [docs/PIPELINES.md](docs/PIPELINES.md)

## ข้อมูล (v1)

| ชุด | จำนวน | สนาม | เฉลย |
|---|---|---|---|
| train | 3,200 (GPSR 1,700 · Finals 700 · Multi 800) | 3 สนาม | มี |
| test | 600 (GPSR 200 · Finals 100 · Multi 300) | 5 สนาม ครึ่งหนึ่งอยู่ในสนามที่ไม่มีใน train | ผู้จัดเก็บไว้ ไม่อยู่ใน repo |

คำสั่งมาจาก [CommandGenerator ทางการ](https://github.com/RoboCupAtHome/CommandGenerator) (commit `fa8b9ad`)
เฉลยสร้างจากค่าที่ generator สุ่มจริง ไม่ได้ให้ LLM หรือ regex เดาจากข้อความ
รายละเอียดอยู่ที่ [data/README.md](data/README.md)

## คะแนนอ้างอิง

| Pipeline | dev | test |
|---|---|---|
| ตอบแผนเดียวกันทุกข้อ (ดีที่สุดจากที่ลอง 150 แผน) | – | 0.11 |
| `rule_based` | 0.558 | 0.239 |
| **Baseline 1** `Qwen/Qwen3.5-9B` ตัวอย่าง 4 ข้อ | 0.882 | 0.694 |
| **Baseline 2** `Qwen/Qwen4-35B-A3B` ตัวอย่าง 4 ข้อ | 0.943 | 0.878 |
| `google/gemma-4-26B-A4B-it` ตัวอย่าง 4 ข้อ | 0.949 | 0.821 |

LLM รันผ่าน OpenRouter เมื่อ 11 ธ.ค. 2026 อย่างละครั้ง ทุกตัวเป็น open-weight (Apache-2.0) รายละเอียดแยกตามโจทย์และผลของแต่ละเทคนิค
อยู่ที่ [docs/PIPELINES.md](docs/PIPELINES.md#ผลที่วัดแล้ว) ยังไม่มีคะแนนของ notebook 02 และ 03 บน GPU T4

## โครงสร้าง

| ที่ | คืออะไร |
|---|---|
| `src/walkie_bench/` | ตัวให้คะแนน (`metric.py`), เครื่องมือ (`tools.py`), backend (`backends.py`), เครื่องมือที่สร้างเอง (`toolbox.py`), pipeline, ตัวสร้างข้อมูล |
| `data/v1/` | train และ test (ไม่มีเฉลย) |
| `arenas/` `phrases/` | คำศัพท์ของแต่ละสนาม และคลังสำนวนของชุด train |
| `notebooks/` | โน้ตบุ๊กอบรม 01–04 แก้ที่ `notebooks/src/*.py` |
| `kaggle/` | ข้อความหน้าแข่งและคู่มือผู้จัด |
| `docs/` | [กติกาการวางแผน](docs/PLAN_RULES.md) · [pipeline](docs/PIPELINES.md) · [อบรม](docs/WORKSHOP.md) · [คู่มือน้อง PDF](docs/guide/walkie-kaggle-guide.pdf) ([English](docs/guide/walkie-kaggle-guide-en.pdf)) |
| `private/` | **เฉลย** อยู่ในเครื่องผู้จัดเท่านั้น ไม่ถูก commit |

วิธีทำงานกับ branch อยู่ใน [CONTRIBUTING.md](CONTRIBUTING.md)

โค้ดใช้สัญญาอนุญาต Apache-2.0 ส่วน CommandGenerator ทางการไม่มีไฟล์ license จึงไม่ได้คัดลอกมาไว้ที่นี่
คำสั่ง `walkie-bench fetch` จะดาวน์โหลดมาตอนสร้างข้อมูล
