# %% [markdown]
# # 02 · ใช้ LLM วางแผน ด้วย few-shot prompting
#
# โน้ตบุ๊กนี้เลือกได้ว่าจะให้ model รันที่ไหน โดยแก้ `BACKEND` บรรทัดเดียว ส่วนอื่นเหมือนกันหมด
#
# | `BACKEND` | รันที่ไหน | ต้องมี | ข้อจำกัด |
# |---|---|---|---|
# | `"gpu"` | GPU ฟรีของ Kaggle | Accelerator = **GPU T4 x2**, Internet = On | โควตา GPU ต่อสัปดาห์ของ Kaggle |
# | `"openrouter"` | API ของ [OpenRouter](https://openrouter.ai) | API key, Internet = On (ไม่ต้องเปิด GPU) | model ที่ลงท้าย `:free` ส่งได้ 20 ครั้ง/นาที และ **50 ครั้ง/วัน** (1,000 ครั้ง/วัน ถ้าเคยเติมเครดิตรวมถึง $10) |
# | `"api"` | server ที่ใช้ API แบบ OpenAI เช่น Ollama, vLLM | `BASE_URL` | ใช้ในเครื่องตัวเอง |
#
# **test มี 600 ข้อ** ถ้าใช้ OpenRouter แบบฟรีล้วนจะต้องรันหลายวัน ทางเลือกคือใช้ GPU กับ test ทั้งชุด
# หรือใช้ model แบบจ่ายเงินราคาถูก (ดูวิธีคิดราคาด้านล่าง)
#
# **วิธีใส่ API key ของ OpenRouter บน Kaggle**
# 1. สร้าง key ที่ openrouter.ai/keys และตั้งวงเงิน (credit limit) ให้ key ด้วย
# 2. ในโน้ตบุ๊ก: Add-ons → Secrets → เพิ่มชื่อ `OPENROUTER_API_KEY` แล้วติ๊กให้โน้ตบุ๊กนี้ใช้ได้
# 3. **ห้ามพิมพ์ key ลงใน cell** ใครเปิดโน้ตบุ๊กก็จะเห็น
# %%
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "0"  # GPU ตัวเดียวก็พอ

import json
import sys
import time
from pathlib import Path

import pandas as pd

roots = [Path("/kaggle/input"), Path("../dist/kaggle/competition_data"), Path("dist/kaggle/competition_data")]
DATA = next(p.parent for r in roots if r.exists() for p in r.rglob("walkie_metric.py"))
sys.path.insert(0, str(DATA))
from walkie_backends import make_backend
from walkie_metric import score_plan
from walkie_prompting import build_messages, extract_plan, pick_examples

# ---- เลือกตรงนี้ ----
BACKEND = os.getenv("WALKIE_BACKEND", "gpu")  # "gpu" | "openrouter" | "api"
MODEL = os.getenv("WALKIE_MODEL") or {
    "gpu": "Qwen/Qwen3-4B",                      # ช้าไปให้ลอง Qwen/Qwen3-1.7B
    "openrouter": "google/gemma-4-31b-it:free",  # แบบจ่ายเงินราคาถูก: qwen/qwen4-35b-a3b
    "api": "qwen3:4b",
}[BACKEND]
BASE_URL = os.getenv("WALKIE_BASE_URL", "http://localhost:11434/v1")  # ใช้เฉพาะ BACKEND = "api"
# --------------------
SHOTS = 4                                                  # จำนวนตัวอย่างใน prompt
BATCH = int(os.getenv("WALKIE_BATCH", 8))                  # เฉพาะ gpu: หน่วยความจำไม่พอให้ลดลง
DEV_ROWS = int(os.getenv("WALKIE_DEV_ROWS", 80 if BACKEND == "gpu" else 30))  # วัดผลบนส่วนย่อยก่อน
TEST_ROWS = int(os.getenv("WALKIE_TEST_ROWS", 0)) or None  # None = ทั้งหมด

train = pd.read_csv(DATA / "train.csv")
test = pd.read_csv(DATA / "test.csv")
arenas = json.loads((DATA / "arenas.json").read_text())
tools = json.loads((DATA / "tools.json").read_text())
# %% [markdown]
# ## แบ่ง dev ออกจากตัวอย่าง
# ตัวอย่างใน prompt ต้องมาจาก `fit` เท่านั้น ถ้าหยิบจาก dev เท่ากับเฉลยหลุด
# %%
is_dev = train.index % 5 == 0
fit_rows = train[~is_dev].to_dict("records")
dev = train[is_dev].sample(DEV_ROWS, random_state=0)
# %% [markdown]
# ## หน้าตา prompt
# ประกอบด้วยเครื่องมือ กติกา คำศัพท์ของสนาม และตัวอย่างจาก train ที่คล้ายคำสั่งนี้ที่สุด 4 ข้อ
# %%
def messages_for(row):
    examples = pick_examples(fit_rows, row.task, row.input, SHOTS)
    return build_messages(row.task, row.input, arenas[row.arena], tools, examples)

example = messages_for(next(dev.itertuples()))
print(example[0]["content"][:1500], "\n...\n")
for m in example[-3:]:
    print(f"<{m['role']}> {m['content']}\n")
# %% [markdown]
# ## เตรียม model
# `generate` รับรายการบทสนทนา แล้วคืนคำตอบเป็นข้อความ ไม่ว่าเบื้องหลังจะเป็น GPU หรือ API
#
# ฝั่ง API จะบันทึกทุกคำตอบลง `llm_cache.jsonl` ทันที ถ้าโควตาหมดกลางทาง รันซ้ำวันถัดไปได้เลย ข้อที่เสร็จแล้วไม่ถูกส่งใหม่
# (บน Kaggle ให้ Save Version เก็บไฟล์นี้ไว้ แล้วแนบกลับมาเป็น input และคัดลอกมาที่ `/kaggle/working` ก่อนรันต่อ)
# %%
options = {"gpu": {"batch_size": BATCH}, "openrouter": {}, "api": {"base_url": BASE_URL}}[BACKEND]
backend = make_backend(BACKEND, MODEL, **options)

def predict(rows):
    """คืนแผนเป็น JSON text ต่อแถว และ None ถ้ายังไม่ได้คำตอบ เช่น โควตาหมด"""
    answers = backend.generate([messages_for(r) for r in rows])
    return [None if a is None else extract_plan(a) for a in answers]
# %% [markdown]
# ## วัดผลบน dev ก่อนเสมอ
# %%
start = time.time()
dev["pred"] = predict(list(dev.itertuples()))
dev = dev[dev.pred.notna()]  # วัดเฉพาะข้อที่ได้คำตอบ
print("ได้คำตอบ", len(dev), "ข้อ")
dev["score"] = [score_plan(p, g)["score"] for p, g in zip(dev.pred, dev.plan)]
print(f"dev score: {dev.score.mean():.3f}  ({(time.time() - start) / len(dev):.1f} วินาทีต่อข้อ)")
dev.groupby(["task", "style"]).score.agg(["mean", "size"]).round(3)
# %%
for row in dev.sort_values("score").head(3).itertuples():
    print(f"[{row.score:.2f}] {row.input}\n  เฉลย : {row.plan}\n  ทำนาย: {row.pred}\n")
# %% [markdown]
# ## ประเมินราคาก่อนรัน test (เฉพาะ API)
# OpenRouter แจ้งจำนวน token และราคาจริงกลับมาทุกครั้ง จึงประมาณราคาของ test ทั้งชุดได้จาก dev
# %%
if BACKEND != "gpu" and backend.usage["requests"]:
    per_row = backend.usage["cost_usd"] / backend.usage["requests"]
    print(backend.usage, f"\nประมาณราคา test ทั้งชุด: ${per_row * len(test):.3f}")
# %% [markdown]
# ## ทำนาย test และสร้าง submission
# ข้อที่ยังไม่ได้คำตอบจะส่งเป็นแผนว่าง `[]` (ได้ 0 คะแนน) รันซ้ำเพื่อเติมให้ครบได้
# %%
part = test.head(TEST_ROWS) if TEST_ROWS else test
plans = dict(zip(part.id, predict(list(part.itertuples()))))
print("ยังไม่ได้คำตอบ:", sum(p is None for p in plans.values()), "ข้อ")
pd.DataFrame({"id": test.id, "plan": [plans.get(i) or "[]" for i in test.id]}).to_csv("submission.csv", index=False)
pd.read_csv("submission.csv").head()
# %% [markdown]
# ## แบบฝึกหัด
# ใช้ได้เฉพาะ model แบบ open-weight (ดูแท็บ Rules) รุ่นใหม่ออกบ่อย ดูรายชื่อล่าสุดได้ที่ openrouter.ai/models
#
# 1. เปลี่ยน `SHOTS` เป็น 0, 2, 8 แล้วเทียบคะแนน dev
# 2. อ่านข้อที่ผิด แล้วแก้กติกา (`RULES` ใน `walkie_prompting.py`) คัดลอกมาแก้ในโน้ตบุ๊กได้เลย
# 3. ตรวจคำตอบก่อนส่ง: ชื่อสถานที่ที่ไม่มีใน `arenas.json` ควรแก้เป็นชื่อที่ใกล้ที่สุด (ลอง `difflib.get_close_matches`)
# 4. เทียบ `gpu` กับ `openrouter` บน dev ชุดเดียวกัน ทั้งคะแนน เวลา และราคา
# 5. ไปต่อที่โน้ตบุ๊ก 04 เพื่อออกแบบเครื่องมือของตัวเอง ส่วนโน้ตบุ๊ก 03 (fine-tune ด้วย LoRA) เป็นส่วนเสริม ไม่บังคับ
