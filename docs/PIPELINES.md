# Pipeline และ backend

## เลือกว่าจะรัน model ที่ไหน

pipeline `llm` และ notebook 02 ใช้ prompt เดียวกัน ต่างกันแค่ backend

| `backend` | รันที่ไหน | เหมาะกับ |
|---|---|---|
| `gpu` | Hugging Face model บนเครื่องนี้หรือ GPU ฟรีของ Kaggle | รันทั้งชุดได้ไม่จำกัดจำนวนข้อ และใช้ model ที่ fine-tune เอง |
| `openrouter` | [OpenRouter](https://openrouter.ai) | ไม่มี GPU หรืออยากเทียบหลาย model เร็ว ๆ |
| `api` | server ใดก็ได้ที่ใช้ API แบบ OpenAI: Ollama, vLLM, llama.cpp | เครื่องของทีม หรือ model ที่รันบนหุ่นยนต์ |

```bash
# GPU (ติดตั้งเพิ่ม: uv pip install torch transformers)
uv run walkie-bench run --pipeline llm -o backend=gpu -o model=Qwen/Qwen3-4B -o batch_size=8

# OpenRouter
export OPENROUTER_API_KEY=...        # ห้ามเขียนลงไฟล์ใน repo
uv run walkie-bench run --pipeline llm -o backend=openrouter -o model=google/gemma-4-26b-a4b-it --limit 30

# Ollama ในเครื่อง
uv run walkie-bench run --pipeline llm -o backend=api -o model=qwen3:4b -o base_url=http://localhost:11434/v1 -o workers=1
```

ตัวเลือกเพิ่มเติม (`-o ชื่อ=ค่า`): `shots` จำนวนตัวอย่างใน prompt (4) · `batch_size` เฉพาะ gpu ·
`workers` จำนวนที่ส่งพร้อมกัน (8) · `per_minute` จำกัดครั้งต่อนาที · `max_tokens` (1000) เฉพาะ API

### โควตาและราคาของ OpenRouter (ตรวจเมื่อ 11 ธ.ค. 2026)

| | ต่อนาที | ต่อวัน |
|---|---|---|
| model `:free` เติมเครดิตรวมไม่ถึง $10 | 20 | **50** |
| model `:free` เคยเติมรวมถึง $10 | 20 | 1,000 |
| model แบบจ่ายเงิน | ไม่มีเพดานระดับแพลตฟอร์ม | ตามเครดิต |

ที่มา: [OpenRouter limits](https://openrouter.ai/docs/api/reference/limits) รายชื่อ model ฟรีเปลี่ยนบ่อย ดูล่าสุดที่
[openrouter.ai/models](https://openrouter.ai/models?max_price=0)

- test 600 ข้อด้วยบัญชีฟรีล้วนใช้เวลา 12 วัน ถ้าไม่มี GPU ให้ใช้ model แบบจ่ายเงิน
- ประมาณราคา: prompt ยาวราว 2,300 token ต่อข้อ ทั้งชุดราว 1.4 ล้าน token เข้า 0.1 ล้านออก
  กับ `google/gemma-4-26b-a4b-it` ($0.033/$0.12 ต่อล้าน token) ราว **$0.06 ต่อรอบ** notebook 02 คำนวณจากราคาจริงให้
- ทุกคำตอบบันทึกลง `llm_cache.jsonl` ทันที รันซ้ำจะไม่เสียเงินหรือโควตาซ้ำ ลบไฟล์นี้ถ้าอยากถามใหม่
- โควตารายวันหมด key ผิด หรือเครดิตหมด จะหยุดทันทีและบอกเหตุผล ส่วนปัญหาชั่วคราวจะลองใหม่เอง
- backend ปิด reasoning ให้ model ที่บังคับ reasoning (เช่น `openai/gpt-oss-20b`) จะถูกปฏิเสธ ให้สร้าง
  `make_backend("openrouter", model, extra={})` ในโค้ดแทน และเพิ่ม `max_tokens`

## เพิ่ม pipeline ของตัวเอง

pipeline คือ class ที่มี `name` และ `predict(sample)` คืน list ของ tool call

```python
# my_pipeline.py
class MyPipeline:
    name = "my-pipeline"

    def predict(self, sample):      # sample.id, .task, .input, .arena
        return [{"name": "navigate", "arguments": {"location": "kitchen"}}]
```

```bash
PYTHONPATH=. uv run walkie-bench run --pipeline my_pipeline:MyPipeline
```

ถ้ามี `predict_batch(samples)` ด้วย ระบบจะใช้แทน เหมาะกับ GPU และ API ที่ส่งพร้อมกันได้
รายงานแยกคะแนนตาม task, style, สนาม และ template ส่วนผลรายข้ออยู่ใน `results/`

## ต่อ walkie-agent-v2 เข้ากับ bench (ยังไม่ได้ทำ)

ชื่อเครื่องมือตั้งตาม 13 primitives ใน `tasks/GPSR/plan.py` ของ walkie-agent-v2 แล้ว ตัวแปลงต้องทำเรื่องเหล่านี้

| walkie-agent-v2 | bench |
|---|---|
| `find_object(object, location/room)`, `find_person(…, location/room)`, `pick(location)` | navigate ไปที่นั่นก่อน แล้วเรียกโดยไม่มี location |
| `deliver(object, recipient="me")` | navigate(instruction point) แล้ว deliver |
| `count(what=persons/objects)` | `count_people` / `count_objects` |
| `get_object_property(which)` | v2 เก็บ size/weight ส่วน bench ต้องการ biggest, heaviest, … |
| `say(info)` ข้อความอิสระ | ต้องจับคู่เป็น `topic` |
| ทิ้งขยะ และเครื่องมือของ Finals | v2 ไม่มี primitive ตรงกัน |

แนะนำให้ทำใน branch `pipeline/walkie-v2`
