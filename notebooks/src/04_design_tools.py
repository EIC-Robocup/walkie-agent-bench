# %% [markdown]
# # 04 · ออกแบบเครื่องมือของตัวเอง
#
# ถ้าต้องเรียกเครื่องมือย่อย 5 ครั้งเพื่อ "ไปหยิบของมาให้ฉัน" model มีโอกาสพลาด 5 จุด
# ถ้ามีเครื่องมือใหญ่ `bring_to_me(object, source)` ตัวเดียว model ตัดสินใจครั้งเดียวและเติมแค่ 2 ค่า
#
# โน้ตบุ๊กนี้ให้คุณสร้างเครื่องมือใหญ่เอง โดย **คำตอบที่ส่งยังเป็นเครื่องมือย่อย 18 ตัวเหมือนเดิม**
#
# ```
# คำสั่ง → model เรียกเครื่องมือของคุณ → expand แตกเป็นเครื่องมือย่อย → submission.csv
# ```
#
# ส่วนที่ 1–3 ใช้ CPU ก็พอ ส่วนที่ 4 ต้องใช้ GPU หรือ API
# %%
import json
import os
import sys
from pathlib import Path

import pandas as pd

roots = [Path("/kaggle/input"), Path("../dist/kaggle/competition_data"), Path("dist/kaggle/competition_data")]
DATA = next(p.parent for r in roots if r.exists() for p in r.rglob("walkie_metric.py"))
sys.path.insert(0, str(DATA))
from walkie_checks import check_plan
from walkie_metric import score_plan
from walkie_toolbox import Toolbox, step

train = pd.read_csv(DATA / "train.csv")
test = pd.read_csv(DATA / "test.csv")
arenas = json.loads((DATA / "arenas.json").read_text())
tools = json.loads((DATA / "tools.json").read_text())
rows = [{**r, "plan": json.loads(r["plan"])} for r in train.to_dict("records")]
# %% [markdown]
# ## 1. สร้างเครื่องมือ
# เครื่องมือคือฟังก์ชันที่คืนรายการขั้นย่อย ใช้ `step(ชื่อ, อาร์กิวเมนต์=ค่า)` ต่อหนึ่งขั้น
#
# - ข้อความใน `@box.tool(...)` คือสิ่งที่ **model ได้อ่าน** เขียนให้ชัดว่าใช้เมื่อไร และแต่ละค่าคืออะไร
# - ตัวแปรแรกคือ `ctx` ระบบใส่ให้เอง model ไม่เห็น
#   - `ctx.me` ที่ที่คนสั่งรออยู่
#   - `ctx.default_location(object)` ที่เก็บของชิ้นนั้นในสนามนี้
#   - `ctx.here` ที่ที่หุ่นยนต์อยู่ · `ctx.arena` ข้อมูลสนาม · `ctx.task` เป็น `gpsr` หรือ `finals`
# %%
box = Toolbox(tools)

@box.tool("Go and get an object, then bring it to the person who gave the command.",
          object="what to fetch", source="the room or location where it is now")
def bring_to_me(ctx, object, source):
    return [
        step("navigate", location=source),
        step("find_object", object=object),
        step("pick", object=object),
        step("navigate", location=ctx.me),
        step("deliver", object=object, recipient="me"),
    ]

@box.tool("Finals: an object is in the wrong place. Report it and put it where the arena keeps it.",
          object="the misplaced object", found_at="where it is now")
def tidy_up(ctx, object, found_at):
    home = ctx.default_location(object)  # model ไม่ต้องเปิดตารางเอง
    return [
        step("navigate", location=found_at),
        step("report_problem", problem="misplaced_object", object=object),
        step("pick", object=object),
        step("navigate", location=home),
        step("place", object=object, location=home),
    ]
# %% [markdown]
# เพิ่มเครื่องมือของคุณตรงนี้ เครื่องมือหนึ่งเรียกเครื่องมืออื่นของคุณได้ และค่าที่มีค่าเริ่มต้น (`person=None`) model จะละไว้ได้
# %%
# @box.tool("...", object="...")
# def my_tool(ctx, object):
#     return [step("pick", object=object)]
# %% [markdown]
# ## 2. ลองแตกเป็นขั้นย่อย
# เรียกผสมกับเครื่องมือย่อยได้ ขั้นย่อยที่ได้คือสิ่งที่จะส่งเข้า Kaggle
# %%
arena = arenas["template2026"]
for call in box.expand([step("bring_to_me", object="coke", source="cabinet")], "gpsr", arena):
    print(call["name"], call["arguments"])
# %% [markdown]
# ## 3. เครื่องมือนี้ใช้ได้บ่อยแค่ไหน (ยังไม่ต้องใช้ model)
# `compress` เขียนเฉลยใหม่ด้วยเครื่องมือของคุณ แล้วนับว่าจำนวนครั้งที่ต้องเรียกลดลงเท่าไร
#
# - `rows_helped` สัดส่วนข้อที่ใช้เครื่องมือของคุณได้
# - `calls_before` → `calls_after` จำนวนครั้งที่เรียกต่อข้อ
# - `rows_per_tool` ตัวไหนใกล้ 0 ให้ตัดทิ้ง เพราะทำให้ prompt ยาวและ model สับสน
#
# ตัวเลขนี้บอกว่า **มีโอกาสใช้** เท่านั้น ไม่ได้บอกว่า model จะเรียกถูก ต้องวัดในส่วนที่ 4
# %%
for task in ("gpsr", "finals", "multi"):
    print(task, json.dumps(box.report([r for r in rows if r["task"] == task], arenas), indent=1))
# %% [markdown]
# ดูว่าเฉลยหน้าตาเป็นอย่างไรเมื่อเขียนด้วยเครื่องมือของคุณ
# %%
for row in [r for r in rows if "misplaced" in json.dumps(r["plan"])][:2]:
    print(row["input"])
    for call in box.compress(row["plan"], row["task"], arenas[row["arena"]]):
        print("  ", call["name"], call["arguments"])
# %% [markdown]
# แพตเทิร์นไหนควรเป็นเครื่องมือตัวถัดไป ดูได้จากลำดับที่พบบ่อยที่ยังไม่มีเครื่องมือของคุณครอบ
# %%
from collections import Counter

common = Counter()
for row in rows:
    names = [c["name"] for c in box.compress(row["plan"], row["task"], arenas[row["arena"]])]
    for size in (2, 3, 4, 5):
        for i in range(len(names) - size + 1):
            part = names[i : i + size]
            if not set(part) & set(box.mine):
                common[" → ".join(part)] += size - 1  # จำนวนครั้งที่ประหยัดได้
pd.Series(dict(common.most_common(10)), name="เรียกน้อยลงได้ (ครั้ง)").to_frame()
# %% [markdown]
# ## 4. วัดกับ model จริง: มีเครื่องมือของคุณ เทียบกับไม่มี
# ใช้ model เดียวกัน โจทย์ dev ชุดเดียวกัน ต่างกันแค่เครื่องมือ จึงบอกได้ว่าคะแนนที่เปลี่ยนมาจากเครื่องมือ
#
# เปลี่ยน `RUN_MODEL = True` แล้วเลือก backend (รายละเอียดอยู่ในโน้ตบุ๊ก 02) ใช้เวลาราวสองเท่าของการวัดปกติ
# %%
RUN_MODEL = os.getenv("WALKIE_RUN_MODEL") == "1"           # เปลี่ยนเป็น True
BACKEND = os.getenv("WALKIE_BACKEND", "gpu")               # "gpu" | "openrouter" | "api"
MODEL = os.getenv("WALKIE_MODEL") or {"gpu": "Qwen/Qwen3-4B", "openrouter": "qwen/qwen4-35b-a3b", "api": "qwen3:4b"}[BACKEND]
BASE_URL = os.getenv("WALKIE_BASE_URL", "http://localhost:11434/v1")
DEV_ROWS = int(os.getenv("WALKIE_DEV_ROWS", 80))

from walkie_backends import make_backend
from walkie_prompting import build_messages, extract_plan, pick_examples

is_dev = train.index % 5 == 0
fit_rows = [r for r, d in zip(rows, is_dev) if not d]

def solve(backend, samples, box):
    """คำสั่ง → คำตอบที่ใช้เครื่องมือของ box → แตกเป็นเครื่องมือย่อย"""
    examples = [{**r, "plan": json.dumps(box.compress(r["plan"], r["task"], arenas[r["arena"]]))} for r in fit_rows]
    chats = [build_messages(s.task, s.input, arenas[s.arena], box.tools,
                            pick_examples(examples, s.task, s.input), box.notes) for s in samples]
    plans = []
    for s, answer in zip(samples, backend.generate(chats)):
        if answer is None:  # ยังไม่ได้คำตอบ เช่น โควตาหมด
            plans.append(None)
            continue
        plans.append(box.expand(json.loads(extract_plan(answer)), s.task, arenas[s.arena], strict=False))
        for reason in box.skipped:
            print(s.id, "เรียกผิด:", reason)
    return plans
# %%
if RUN_MODEL:
    options = {"gpu": {}, "openrouter": {}, "api": {"base_url": BASE_URL}}[BACKEND]
    backend = make_backend(BACKEND, MODEL, **options)
    dev = train[is_dev].sample(DEV_ROWS, random_state=0)
    samples = list(dev.itertuples())
    dev["basic"], dev["mine"] = solve(backend, samples, Toolbox(tools)), solve(backend, samples, box)
    dev = dev[dev.basic.notna() & dev.mine.notna()].copy()  # เทียบเฉพาะข้อที่ได้คำตอบทั้งสองแบบ
    for name in ("basic", "mine"):
        dev[name] = [score_plan(p, g)["score"] for p, g in zip(dev[name], dev.plan)]
    print(len(dev), "ข้อ | ดีขึ้น", (dev.mine > dev.basic).sum(), "ข้อ | แย่ลง", (dev.mine < dev.basic).sum(), "ข้อ")
    print(dev.groupby("task")[["basic", "mine"]].mean().round(3))
    print("รวม", dev[["basic", "mine"]].mean().round(3).to_dict())
# %% [markdown]
# สองเครื่องมือตัวอย่างข้างบนทำให้คะแนน dev **ลดลง** ราว 0.02 ทั้งกับ Qwen3.5-9B และ Qwen4-35B-A3B เพราะครอบแค่บางกรณี
# model จึงใช้ `tidy_up` กับขยะบนพื้นด้วย คุณออกแบบให้ดีกว่านี้ได้ไหม
#
# ถ้าดีขึ้นกับแย่ลงมีจำนวนใกล้กัน แปลว่ายังสรุปไม่ได้ ให้เพิ่ม `DEV_ROWS` หรืออ่านข้อที่แย่ลงแล้วแก้คำอธิบายเครื่องมือ
#
# ## 5. สร้าง submission
# `check_plan` หาแผนที่เป็นไปไม่ได้ เช่น ชื่อที่ไม่มีในสนาม หรือวางของที่ยังไม่ได้หยิบ ข้อเหล่านี้ควรถาม model ซ้ำ
# (ไม่พบปัญหาไม่ได้แปลว่าตรงกับคำสั่ง)
# %%
if RUN_MODEL:
    part = test.head(int(os.getenv("WALKIE_TEST_ROWS", len(test))))
    plans = dict(zip(part.id, solve(backend, list(part.itertuples()), box)))
    print("ยังไม่ได้คำตอบ:", sum(p is None for p in plans.values()), "ข้อ")
    print("แผนที่เป็นไปไม่ได้:", sum(bool(check_plan(plans[r.id], arenas[r.arena], tools)) for r in part.itertuples()), "ข้อ")
    pd.DataFrame({"id": test.id, "plan": [json.dumps(plans.get(i) or []) for i in test.id]}).to_csv("submission.csv", index=False)
# %% [markdown]
# ## แบบฝึกหัด
# 1. สร้างเครื่องมือสำหรับปัญหา `trash` ใน finals แล้วดูว่า `calls_after` ลดลงเท่าไร
# 2. เทียบเครื่องมือใหญ่ 1 ตัวที่ทำได้หลายอย่าง กับเครื่องมือเล็ก 3 ตัวที่ทำอย่างเดียว แบบไหน model เรียกถูกกว่า
# 3. แก้เฉพาะคำอธิบาย ไม่แก้โค้ด แล้ววัดใหม่ คะแนนเปลี่ยนไหม
# 4. ส่งเข้าชิงรางวัลออกแบบเครื่องมือ ดูเกณฑ์ในแท็บ Overview
