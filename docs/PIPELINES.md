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
uv run walkie-bench run --pipeline llm -o backend=openrouter -o model=qwen/qwen4-35b-a3b --limit 30

# Ollama ในเครื่อง
uv run walkie-bench run --pipeline llm -o backend=api -o model=qwen3:4b -o base_url=http://localhost:11434/v1 -o workers=1
```

ตัวเลือกเพิ่มเติม (`-o ชื่อ=ค่า`): `shots` จำนวนตัวอย่างใน prompt (4) · `batch_size` เฉพาะ gpu ·
`workers` จำนวนที่ส่งพร้อมกัน (8) · `per_minute` จำกัดครั้งต่อนาที · `max_tokens` (1500) เฉพาะ API

### โควตาและราคาของ OpenRouter (ตรวจเมื่อ 11 ธ.ค. 2026)

| | ต่อนาที | ต่อวัน |
|---|---|---|
| model `:free` เติมเครดิตรวมไม่ถึง $10 | 20 | **50** |
| model `:free` เคยเติมรวมถึง $10 | 20 | 1,000 |
| model แบบจ่ายเงิน | ไม่มีเพดานระดับแพลตฟอร์ม | ตามเครดิต |

ที่มา: [OpenRouter limits](https://openrouter.ai/docs/api/reference/limits) รายชื่อ model ฟรีเปลี่ยนบ่อย ดูล่าสุดที่
[openrouter.ai/models](https://openrouter.ai/models?max_price=0)

- test 600 ข้อด้วยบัญชีฟรีล้วนใช้เวลา 12 วัน ถ้าไม่มี GPU ให้ใช้ model แบบจ่ายเงิน
- ประมาณราคา: prompt ยาวราว 2,900 token ต่อข้อ ทั้งชุดราว 1.64 ล้าน token เข้า 0.1 ล้านออก
  กับ `qwen/qwen4-35b-a3b` ($0.024/$0.144 ต่อล้าน token) ราว **$0.05 ต่อรอบ** notebook 02 คำนวณจากราคาจริงให้
- ทุกคำตอบบันทึกลง `llm_cache.jsonl` ทันที รันซ้ำจะไม่เสียเงินหรือโควตาซ้ำ ลบไฟล์นี้ถ้าอยากถามใหม่
- โควตารายวันหมด key ผิด หรือเครดิตหมด จะหยุดทันทีและบอกเหตุผล ส่วนปัญหาชั่วคราวจะลองใหม่เอง
- backend ปิด reasoning ให้ model ที่บังคับ reasoning (เช่น `openai/gpt-oss-20b`) จะถูกปฏิเสธ ให้สร้าง
  `make_backend("openrouter", model, extra={})` ในโค้ดแทน และเพิ่ม `max_tokens`

## เทคนิคที่เปิดปิดเพื่อเทียบได้

```bash
# เครื่องมือใหญ่ที่สร้างเอง: model เรียกเครื่องมือใหญ่ แล้วแตกเป็นเครื่องมือย่อยก่อนให้คะแนน
uv run walkie-bench run --pipeline llm -o backend=openrouter -o toolbox=walkie_bench.example_toolbox:box

# แยกโจทย์ finals ทีละปัญหา แล้วต่อแผนกลับ
uv run walkie-bench run --pipeline llm -o backend=openrouter -o split=1

# ไล่ลำดับสำรอง: API → local → กฎ ข้ามขั้นที่ไม่ตอบหรือแผนเป็นไปไม่ได้
uv run walkie-bench run --pipeline fallback -o timeout=5 \
    -o stages="openrouter:qwen/qwen4-35b-a3b,api:qwen3.5-9b@http://HOST:8000/v1,rules"
```

- `split` มีผลกับ finals เท่านั้น multi ต้องให้ model ตีความก่อนจึงแยกได้
- สร้างเครื่องมือดูตัวอย่างที่ `src/walkie_bench/example_toolbox.py` เครื่องมือหนึ่งคือฟังก์ชันที่คืนรายการขั้นย่อย
- `box.report(rows, arenas)` บอกว่าเครื่องมือใช้ได้กี่ข้อ โดยไม่ต้องรัน model ตัวอย่างสองตัวที่ให้มาลดจำนวนครั้งที่เรียกใน train
  จาก 7.30 เหลือ 6.16 ต่อข้อ
- `check_plan` (`checks.py`) หาแผนที่เป็นไปไม่ได้ เฉลย train ผ่านทั้ง 3,200 ข้อ แต่แผนที่ผ่านอาจยังไม่ตรงคำสั่ง
- `timeout` นับช่วงที่ server เงียบ ไม่ใช่เวลารวมของคำขอ

`fallback` ทดสอบด้วย server จำลองเท่านั้น

## ผลที่วัดแล้ว

OpenRouter, 11 ธ.ค. 2026, ตัวอย่าง 4 ข้อ, รันอย่างละครั้ง ช่องคือ คะแนน (สัดส่วนที่ถูกทั้งแผน) บน test 600 ข้อ

| Model | ทั้งหมด | gpsr | finals | multi |
|---|---|---|---|---|
| กฎ | 0.239 (0.13) | 0.212 (0.17) | 0.643 (0.44) | 0.123 (0.00) |
| Qwen3.5-9B | 0.694 (0.51) | 0.921 (0.88) | 0.730 (0.55) | 0.530 (0.25) |
| Gemma-4-26B-A4B | 0.821 (0.70) | 0.985 (0.98) | 0.870 (0.78) | 0.696 (0.49) |
| Qwen4-35B-A3B | 0.878 (0.80) | 0.963 (0.95) | 0.906 (0.84) | 0.811 (0.68) |

ผลของเทคนิค เทียบกับแบบธรรมดาของ model เดียวกันบน dev 640 ข้อ (ในวงเล็บคือช่วงเชื่อมั่น 95% แบบ bootstrap)

| เทคนิค | Qwen3.5-9B | Qwen4-35B-A3B |
|---|---|---|
| `split` แยก finals ทีละปัญหา | −0.009 (−0.021, +0.003) | +0.004 (−0.003, +0.012) |
| `example_toolbox` 2 ตัว | −0.023 (−0.038, −0.009) | −0.022 (−0.040, −0.002) |
| เครื่องมือ 9 ตัว ครอบงานทั้งงาน | −0.013 (−0.030, +0.003) | −0.019 (−0.039, +0.001) |
| ตัวช่วยเล็ก 3 ตัว | +0.005 (−0.009, +0.018) | −0.019 (−0.039, −0.000) |

- ยังไม่มีเทคนิคไหนดีกว่าแบบธรรมดาอย่างชัดเจน `example_toolbox` แย่ลงเพราะ model ใช้เครื่องมือผิดกรณี เช่น `tidy_up` กับขยะบนพื้น
- สองชุดล่างเป็นการทดลอง ไม่ได้อยู่ใน repo
- Qwen4 ตอบแผนว่างราว 1% ของข้อ
- ตัวเลขนี้ใช้ prompt ของ bench ไม่ใช่ของ walkie-agent-v2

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
