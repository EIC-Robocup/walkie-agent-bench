# walkie-agent-bench

ชุดทดสอบการวางแผนของหุ่นยนต์ในรายการ RoboCup@Home (**GPSR** และ **Finals**):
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

## ข้อมูล (v1)

| ชุด | จำนวน | สนาม | เฉลย |
|---|---|---|---|
| train | 2,400 (GPSR 1,700 · Finals 700) | 3 สนาม | มี |
| test | 600 (GPSR 420 · Finals 180) | 5 สนาม ครึ่งหนึ่งอยู่ในสนามที่ไม่มีใน train | ผู้จัดเก็บไว้ ไม่อยู่ใน repo |

คำสั่งมาจาก [CommandGenerator ทางการ](https://github.com/RoboCupAtHome/CommandGenerator) (commit `fa8b9ad`)
เฉลยสร้างจากค่าที่ generator สุ่มจริง ไม่ได้ให้ LLM หรือ regex เดาจากข้อความ
รายละเอียดอยู่ที่ [data/README.md](data/README.md)

## คะแนนอ้างอิง

| Pipeline | dev | test |
|---|---|---|
| ตอบแผนเดียวกันทุกข้อ (ดีที่สุดที่หาได้) | – | 0.13–0.14 |
| `rule_based` | 0.648 | 0.328 |

ยังไม่มีคะแนนของ LLM: ให้ผู้จัดรัน notebook 02 และ 03 แล้วเติมตารางนี้

## โครงสร้าง

| ที่ | คืออะไร |
|---|---|
| `src/walkie_bench/` | ตัวให้คะแนน (`metric.py`), เครื่องมือ (`tools.py`), backend (`backends.py`), pipeline, ตัวสร้างข้อมูล |
| `data/v1/` | train และ test (ไม่มีเฉลย) |
| `arenas/` `phrases/` | คำศัพท์ของแต่ละสนาม และคลังสำนวนของชุด train |
| `notebooks/` | โน้ตบุ๊กอบรม 01–03 แก้ที่ `notebooks/src/*.py` |
| `kaggle/` | ข้อความหน้าแข่งและคู่มือผู้จัด |
| `docs/` | [กติกาการวางแผน](docs/PLAN_RULES.md) · [pipeline](docs/PIPELINES.md) · [อบรม](docs/WORKSHOP.md) |
| `private/` | **เฉลย** อยู่ในเครื่องผู้จัดเท่านั้น ไม่ถูก commit |

วิธีทำงานกับ branch อยู่ใน [CONTRIBUTING.md](CONTRIBUTING.md)

โค้ดใช้สัญญาอนุญาต Apache-2.0 ส่วน CommandGenerator ทางการไม่มีไฟล์ license จึงไม่ได้คัดลอกมาไว้ที่นี่
คำสั่ง `walkie-bench fetch` จะดาวน์โหลดมาตอนสร้างข้อมูล
