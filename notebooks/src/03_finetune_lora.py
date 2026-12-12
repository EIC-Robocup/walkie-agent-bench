# %% [markdown]
# # 03 · Fine-tune model ของตัวเองด้วย LoRA (ไม่บังคับ)
#
# **โน้ตบุ๊กนี้เป็นส่วนเสริม จะข้ามก็ได้** โน้ตบุ๊ก 01, 02 และ 04 พอสำหรับการแข่งและรางวัลทั้งสองแบบ
# ทำเมื่อมีเวลาและโควตา GPU เหลือ
#
# แทนที่จะอธิบายกติกายาว ๆ ใน prompt เราสอน model ด้วยข้อมูล train แทน
# **LoRA** ฝึกเฉพาะเมทริกซ์เล็ก ๆ ที่แปะเพิ่ม จึงฝึกบน GPU ฟรีของ Kaggle ได้
#
# โน้ตบุ๊กนี้ต้องใช้ GPU (การฝึกทำผ่าน OpenRouter ไม่ได้)
#
# **ตั้งค่าก่อนรัน**: Accelerator = GPU T4 x2 · Internet = On
# %%
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "0"  # ใช้ GPU ตัวเดียว เลี่ยง DataParallel

import json
import sys
from pathlib import Path

import pandas as pd
import torch

try:
    from peft import LoraConfig, get_peft_model
except ImportError:
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "peft"], check=True)
    from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

roots = [Path("/kaggle/input"), Path("../dist/kaggle/competition_data"), Path("dist/kaggle/competition_data")]
DATA = next(p.parent for r in roots if r.exists() for p in r.rglob("walkie_metric.py"))
sys.path.insert(0, str(DATA))
from walkie_backends import LocalModel
from walkie_metric import score_plan
from walkie_prompting import describe_arena, extract_plan

MODEL = os.getenv("WALKIE_MODEL", "Qwen/Qwen3-1.7B")
EPOCHS = 2
MAX_STEPS = int(os.getenv("WALKIE_MAX_STEPS", -1))         # -1 = ฝึกครบตาม EPOCHS
TRAIN_BATCH = int(os.getenv("WALKIE_TRAIN_BATCH", 2))       # หน่วยความจำไม่พอให้ใช้ 1
BATCH = int(os.getenv("WALKIE_BATCH", 8))                  # batch ตอนทำนาย
DEV_ROWS = int(os.getenv("WALKIE_DEV_ROWS", 120))
TEST_ROWS = int(os.getenv("WALKIE_TEST_ROWS", 0)) or None  # None = ทั้งหมด

train = pd.read_csv(DATA / "train.csv")
test = pd.read_csv(DATA / "test.csv")
arenas = json.loads((DATA / "arenas.json").read_text())
is_dev = train.index % 5 == 0
fit, dev = train[~is_dev], train[is_dev].sample(DEV_ROWS, random_state=0)
# %% [markdown]
# ## Prompt แบบสั้น
# ไม่มีคำอธิบายเครื่องมือและกติกาแล้ว เพราะ model จะเรียนจากข้อมูล
# แต่ **ต้องมีคำศัพท์ของสนาม** เพราะ test มีสนามที่ไม่เคยเห็น
# %%
device = "cuda" if torch.cuda.is_available() else "cpu"
tokenizer = AutoTokenizer.from_pretrained(MODEL)

def messages_for(row):
    return [
        {"role": "system", "content": "Turn the input into the robot's tool calls, as a JSON list.\n\n" + describe_arena(arenas[row.arena])},
        {"role": "user", "content": f"[{row.task}] {row.input}"},
    ]

def prompt_for(row):
    return tokenizer.apply_chat_template(messages_for(row), tokenize=False, add_generation_prompt=True, enable_thinking=False)

print(prompt_for(next(fit.itertuples())))
# %% [markdown]
# ## เตรียมข้อมูลฝึก
# ค่า label `-100` แปลว่า "ไม่คิด loss" เราให้ model เรียนเฉพาะส่วนคำตอบ ไม่ใช่ส่วนคำถาม
# %%
def encode(row):
    prompt = tokenizer(prompt_for(row), add_special_tokens=False)["input_ids"]
    answer = tokenizer(row.plan + tokenizer.eos_token, add_special_tokens=False)["input_ids"]
    return {"input_ids": prompt + answer, "labels": [-100] * len(prompt) + answer}

def collate(rows):
    width = max(len(r["input_ids"]) for r in rows)
    def pad(key, value):
        return torch.tensor([r[key] + [value] * (width - len(r[key])) for r in rows])
    ids = pad("input_ids", tokenizer.pad_token_id)
    mask = torch.tensor([[1] * len(r["input_ids"]) + [0] * (width - len(r["input_ids"])) for r in rows])
    return {"input_ids": ids, "labels": pad("labels", -100), "attention_mask": mask}

encoded = [encode(r) for r in fit.itertuples()]
print(len(encoded), "ตัวอย่าง | ยาวสุด", max(len(e["input_ids"]) for e in encoded), "token")
# %% [markdown]
# ## ใส่ LoRA แล้วฝึก
# %%
model = AutoModelForCausalLM.from_pretrained(
    MODEL, torch_dtype=torch.float16 if device == "cuda" else torch.float32
).to(device)
model = get_peft_model(model, LoraConfig(
    r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "up_proj", "down_proj", "gate_proj"],
))
for p in model.parameters():
    if p.requires_grad:
        p.data = p.data.float()  # ส่วนที่ฝึกต้องเป็น fp32 ไม่เช่นนั้น fp16 training จะ error
model.print_trainable_parameters()
model.enable_input_require_grads()  # จำเป็นเมื่อใช้ gradient checkpointing คู่กับ LoRA

trainer = Trainer(
    model=model,
    args=TrainingArguments(
        output_dir="lora", num_train_epochs=EPOCHS, max_steps=MAX_STEPS,
        per_device_train_batch_size=TRAIN_BATCH, gradient_accumulation_steps=8 // TRAIN_BATCH, learning_rate=2e-4,
        lr_scheduler_type="cosine", warmup_steps=10, logging_steps=10, save_strategy="no",
        fp16=device == "cuda", gradient_checkpointing=True, remove_unused_columns=False, report_to="none",
    ),
    train_dataset=encoded,
    data_collator=collate,
)
trainer.train()
model.save_pretrained("walkie-lora")
# %% [markdown]
# ## วัดผลบน dev
# %%
model.config.use_cache = True
model.gradient_checkpointing_disable()
backend = LocalModel(model, tokenizer, batch_size=BATCH)

def predict(rows):
    return [extract_plan(a) for a in backend.generate([messages_for(r) for r in rows])]

dev = dev.assign(pred=predict(list(dev.itertuples())))
dev["score"] = [score_plan(p, g)["score"] for p, g in zip(dev.pred, dev.plan)]
print("dev score:", round(dev.score.mean(), 3))
dev.groupby(["task", "style"]).score.agg(["mean", "size"]).round(3)
# %% [markdown]
# คะแนน dev มักสูงกว่า leaderboard เพราะ dev มีสนามและสำนวนแบบเดียวกับ train
# ถ้าอยากวัดให้ใกล้ของจริง ให้กันสนามหนึ่งออกจาก `fit` ทั้งสนามแล้ววัดบนสนามนั้น
# %%
part = test.head(TEST_ROWS) if TEST_ROWS else test
plans = dict(zip(part.id, predict(list(part.itertuples()))))
pd.DataFrame({"id": test.id, "plan": [plans.get(i, "[]") for i in test.id]}).to_csv("submission.csv", index=False)
pd.read_csv("submission.csv").head()
# %% [markdown]
# ## แบบฝึกหัด
# 1. กันสนาม `germanopen2026` ออกจาก `fit` แล้วดูว่าคะแนนบนสนามใหม่ตกเท่าไร
# 2. เพิ่มข้อมูลเอง: สลับชื่อคน ของ และสถานที่ในแถว train ให้เป็นสนามใหม่ (ต้องแก้ทั้ง `input` และ `plan`)
# 3. เทียบ `r=4` กับ `r=32` และ Qwen3-0.6B กับ 1.7B ทั้งคะแนนและเวลา
# 4. ใช้ตัวตรวจคำตอบจากโน้ตบุ๊ก 02 ต่อท้าย model ที่ฝึกแล้ว
