# %% [markdown]
# # 01 · เริ่มต้น: จากคำสั่งภาษาอังกฤษ → แผน tool call ของหุ่นยนต์
#
# ในรายการ RoboCup@Home (GPSR และ Finals) กรรมการจะพูดคำสั่งกับหุ่นยนต์ เช่น
# *"bring me a coke from the cabinet"* หุ่นยนต์ต้องแปลงเป็นลำดับการเรียกเครื่องมือ (tool call) เอง
#
# โน้ตบุ๊กนี้ใช้ CPU ก็พอ เมื่อจบแล้วจะ
# 1. อ่านข้อมูลและเครื่องมือเป็น
# 2. เข้าใจวิธีให้คะแนน
# 3. มี submission แรกที่ส่งขึ้น leaderboard ได้
# %%
import json
import sys
from pathlib import Path

import pandas as pd

# หาโฟลเดอร์ข้อมูลเอง ใช้ได้ทั้งบน Kaggle และในเครื่อง
roots = [Path("/kaggle/input"), Path("../dist/kaggle/competition_data"), Path("dist/kaggle/competition_data")]
DATA = next(p.parent for r in roots if r.exists() for p in r.rglob("walkie_metric.py"))
sys.path.insert(0, str(DATA))

train = pd.read_csv(DATA / "train.csv")
test = pd.read_csv(DATA / "test.csv")
arenas = json.loads((DATA / "arenas.json").read_text())
tools = json.loads((DATA / "tools.json").read_text())
print(len(train), "train |", len(test), "test |", len(arenas), "arenas |", len(tools), "tools")
train.head(3)
# %% [markdown]
# ## ข้อมูล 1 แถว
# - `task` เป็น `gpsr` (คำสั่งเดียว), `finals` (รายการปัญหาในบ้าน 1–3 ข้อ) หรือ `multi` (สามคำสั่งในข้อความเดียว)
# - `arena` คือชื่อสนาม ใช้เปิดดูห้อง ของ และคนใน `arenas.json`
# - `input` คือข้อความที่ model เห็น
# - `plan` คือเฉลย เป็น JSON list ของ tool call
# - `kind` และ `style` มีเฉพาะใน train ใช้วิเคราะห์ว่า model พลาดตรงไหน
# %%
def show(row):
    print(f"[{row.task} | {row.arena}]\n{row.input}")
    for i, step in enumerate(json.loads(row.plan), 1):
        print(f"  {i}. {step['name']}({', '.join(f'{k}={v!r}' for k, v in step['arguments'].items())})")
    print()

for task in ("gpsr", "finals", "multi"):
    for row in train[train.task == task].sample(2, random_state=4).itertuples():
        show(row)
# %% [markdown]
# ## เครื่องมือที่เรียกได้
# %%
for tool in tools:
    f = tool["function"]
    print(f"{f['name']}({', '.join(f['parameters']['properties'])})\n    {f['description']}")
# %% [markdown]
# ## สนามใน test บางสนามไม่มีใน train
# เหมือนวันแข่งจริงที่เพิ่งรู้รายชื่อของและสถานที่ก่อนแข่งไม่กี่ชั่วโมง pipeline จึงต้อง **อ่านจาก `arenas.json`** ห้ามจำจาก train
# %%
pd.DataFrame({"train": train.arena.value_counts(), "test": test.arena.value_counts()}).fillna(0).astype(int)
# %% [markdown]
# ## วิธีให้คะแนน
# แต่ละแถวได้ 0–1 คะแนน = **0.5 × step_f1 + 0.5 × exact**
# - `step_f1`: เทียบทีละ step ตามลำดับ ชื่อเครื่องมือถูกได้ 0.4 อาร์กิวเมนต์ถูกได้อีกสูงสุด 0.6 ขั้นที่ขาดหรือเกินทำให้คะแนนลด
# - `exact`: ได้ 1 เมื่อถูกทั้งแผน
#
# ลองแก้แผนด้านล่างแล้วดูว่าคะแนนเปลี่ยนอย่างไร
# %%
from walkie_metric import score_plan

answer = json.loads(train[train.kind == "bringMeObjFromPlcmt"].plan.iloc[0])
wrong_object = json.loads(json.dumps(answer))
wrong_object[1]["arguments"]["object"] = "banana"
for label, plan in {"ถูกทั้งหมด": answer, "ของผิด 1 จุด": wrong_object, "ขาดขั้นสุดท้าย": answer[:-1], "สลับลำดับ": answer[::-1]}.items():
    print(f"{label:15}", {k: round(v, 2) for k, v in score_plan(json.dumps(plan), json.dumps(answer)).items()})
# %% [markdown]
# ## Baseline แรก: ใช้กฎ ไม่ใช้ model
# `walkie_rules.py` จับคำกริยาด้วย regex แล้วหาชื่อจากรายการในสนาม
# เราแบ่ง train ทุกแถวที่ 5 ไว้เป็น **dev** เพื่อวัดผลก่อนส่งจริง
# %%
from types import SimpleNamespace

from walkie_rules import Pipeline

pipeline = Pipeline()

def predict(row):
    sample = SimpleNamespace(id=row.id, task=row.task, input=row.input, arena=arenas[row.arena])
    return json.dumps(pipeline.predict(sample))

dev = train[train.index % 5 == 0].copy()
dev["pred"] = [predict(r) for r in dev.itertuples()]
dev["score"] = [score_plan(p, g)["score"] for p, g in zip(dev.pred, dev.plan)]
print("dev score:", round(dev.score.mean(), 3))
dev.groupby(["task", "style"]).score.agg(["mean", "size"]).round(3)
# %% [markdown]
# กฎทำคะแนนได้ดีกับ `official` แต่ตกกับ `reworded` และ `transcript` ที่พูดไม่ตรงรูปแบบ
# ส่วนนี้คือจุดที่ language model ช่วยได้ ดูตัวอย่างที่พลาด:
# %%
for row in dev[dev.score < 0.3].sample(3, random_state=1).itertuples():
    show(row)
    print("  ที่ทำนาย:", row.pred, "\n")
# %% [markdown]
# ## สร้าง submission
# %%
test["plan"] = [predict(r) for r in test.itertuples()]
test[["id", "plan"]].to_csv("submission.csv", index=False)
pd.read_csv("submission.csv").head()
# %% [markdown]
# ## แบบฝึกหัด
# 1. หา `kind` ที่คะแนนต่ำสุด แล้วเพิ่มกฎให้มัน คะแนนขึ้นเท่าไร
# 2. อ่าน `transcript` สัก 10 ตัวอย่าง มีคำไหนที่ระบบฟังเสียงได้ยินผิดบ้าง
# 3. กฎชุดนี้ไม่เข้าใจ "never mind" กับ "I meant" ใน `multi` เพิ่มได้ไหม
# 4. ไปต่อที่โน้ตบุ๊ก 02 เพื่อใช้ language model
