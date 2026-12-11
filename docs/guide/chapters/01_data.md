# โจทย์และข้อมูล

บทนี้ตอบว่าแต่ละไฟล์มีอะไร โจทย์มีกี่แบบ และทำไมชุด test จึงยากกว่าชุด train

## ไฟล์ที่ได้

| ไฟล์ | มีอะไร |
| --- | --- |
| `train.csv` | 3,200 ข้อ พร้อมเฉลย |
| `test.csv` | 600 ข้อ ไม่มีเฉลย |
| `sample_submission.csv` | ตัวอย่างรูปแบบไฟล์ที่ต้องส่ง |
| `arenas.json` | ห้อง สถานที่ ชื่อคน และของในแต่ละสนาม |
| `tools.json` | เครื่องมือ 18 ตัวที่เรียกได้ |

นอกจากนี้มีไฟล์ Python หกไฟล์ที่ import ใช้ได้ทันที

| ไฟล์ | ใช้ทำอะไร |
| --- | --- |
| `walkie_metric.py` | โค้ดให้คะแนน ตัวเดียวกับที่ Kaggle ใช้ |
| `walkie_rules.py` | baseline แบบกฎ ไม่ใช้ model |
| `walkie_prompting.py` | ประกอบ prompt และดึงแผนออกจากคำตอบ |
| `walkie_backends.py` | เลือกว่าจะรัน model บน GPU หรือผ่าน API |
| `walkie_toolbox.py` | สร้างเครื่องมือของตัวเอง (บทที่ 7) |
| `walkie_checks.py` | หาแผนที่เป็นไปไม่ได้ |

### คอลัมน์

| คอลัมน์ | ความหมาย | มีใน test |
| --- | --- | --- |
| `id` | รหัสข้อ เช่น `test_00000` | มี |
| `task` | `gpsr`, `finals` หรือ `multi` | มี |
| `arena` | ชื่อสนาม ใช้เปิดดูใน `arenas.json` | มี |
| `input` | ข้อความที่ให้มา | มี |
| `plan` | เฉลย เป็นข้อความ JSON | ไม่มี |
| `kind`, `style` | ชนิดของคำสั่ง และลักษณะสำนวน | ไม่มี |

`kind` กับ `style` มีไว้ให้วิเคราะห์ว่า pipeline พลาดตรงไหน ใช้เป็น input ตอนทำนายไม่ได้ เพราะ test ไม่มีให้

## โจทย์สามแบบ

**gpsr** (General Purpose Service Robot) เป็นคำสั่งเดียวจากคนสั่งที่ยืนรออยู่ มี 1,700 ข้อใน train

```text
train_00005   Please bring Charlie a dish from the pantry, they are in the office.
```

**finals** เป็นรายการปัญหาในบ้าน 1 ถึง 3 ข้อ บางข้อเป็นคำขอจากคนซึ่งหน้าตาเหมือนคำสั่งของ gpsr มี 700 ข้อใน train

```text
train_00019   1. There is a tangerine on the floor in the office.
              2. There is a mayo on the bedside table, but it does not belong there.
```

**multi** เป็นสามคำสั่งในข้อความเดียว คนพูดอาจเปลี่ยนใจกลางทาง มี 800 ข้อใน train และเป็น **ครึ่งหนึ่งของ test** (300 ข้อ)

```text
train_02968   First, greet Adel in the bedroom and say your teams affiliation. After that,
              tell me what is the heaviest object on the pantry. Actually, do this one first:
              find a red wine in the living room then take it and place it on the storage rack.
              Never mind the task with Adel.
```

คำสั่งที่สามต้องทำก่อน และไม่ต้องทำคำสั่งแรกเลย บทที่ 2 บอกลูกเล่นทั้งหมดที่อาจเจอ

![ความยาวของแผนใน train gpsr ใช้ 3 ถึง 6 ขั้น ส่วน finals และ multi ยาวได้ราว 20 ขั้น](fig/ch1_plan_lengths.svg)

แผนของ gpsr ยาวเฉลี่ย 4.0 ขั้น finals 9.4 ขั้น และ multi 12.5 ขั้น ยิ่งแผนยาว โอกาสผิดสักขั้นก็ยิ่งมาก

## สนามคือคำศัพท์ของโจทย์ข้อนั้น

แต่ละสนามมีห้อง สถานที่ คน และของไม่เหมือนกัน ข้อมูลทั้งหมดอยู่ใน `arenas.json` ตัวอย่างบางส่วนของ `salvador2025`:

```json
{"arena": "salvador2025",
 "instruction_point": "instruction point",
 "rooms": ["bedroom", "kitchen", "office", "living room"],
 "locations": [{"name": "bedside table", "placement": true}, ...],
 "names": ["Maria", "Ana", ...],
 "categories": [..., {"plural": "foods", "singular": "food",
                      "default_location": "cabinet",
                      "objects": ["corn flour", "ketchup", "broth", "oats", "mayo", "tuna"]}, ...]}
```

ช่องที่สำคัญที่สุดคือ `default_location` บอกว่าของหมวดนั้นเก็บที่ไหน ในข้อ `train_00019` ข้างต้น mayo อยู่หมวด food
จึงต้องนำไปเก็บที่ `cabinet` ประโยคโจทย์ไม่ได้บอกเรื่องนี้ ต้องเปิดดูจากสนามเอง

![จำนวนข้อในแต่ละสนาม สองสนามล่างไม่มีใน train เลย แต่มีมากกว่าครึ่งของ test](fig/ch1_arenas.svg)

จาก 600 ข้อใน test มี 320 ข้อ (53.3%) อยู่ในสนาม `incheon2026` และ `bangkok_home` ที่ไม่มีตัวอย่างให้ดู
เหมือนวันแข่งจริงที่ทีมเพิ่งรู้รายชื่อของและสถานที่ไม่นานก่อนลงสนาม

> **ระวัง** pipeline ที่จำชื่อของหรือสถานที่จาก train จะพังในสนามใหม่ ต้องอ่านจาก `arenas.json` ตามค่าในคอลัมน์ `arena` ทุกครั้ง

## สำนวนสามแบบ

คำสั่งเดียวกันอาจมาได้สามลักษณะ ดูได้จากคอลัมน์ `style`

| `style` | ลักษณะ | ตัวอย่างจริงจาก train |
| --- | --- | --- |
| `official` | ประโยคจาก generator ของการแข่งจริง | guide the sitting person from the trashbin to the office |
| `reworded` | เปลี่ยนสำนวน ความหมายเดิม | Please find the person who is pointing right at the desk and guide them to the couch table. |
| `transcript` | เหมือนผลจากระบบฟังเสียง | could you go to the trashbin um to meet axle then uh look for them in the bedroom |

แบบ `transcript` อาจมีคำติดปากอย่าง uh และ um มีคำซ้ำ และมีคำที่ฟังเพี้ยน ใน gpsr และ multi จะไม่มีเครื่องหมายวรรคตอนเลย
ส่วน finals ยังมีเลขข้อและเครื่องหมายคำพูดอยู่ เพี้ยนเฉพาะถ้อยคำข้างใน ในตัวอย่าง *axle* คือ **Axel** ซึ่งรู้ได้เพราะชื่อ Axel อยู่ในรายชื่อคนของสนามนั้น แผนต้องใช้ชื่อที่ถูกจากสนามเสมอ

สำนวนใน test แต่งขึ้นคนละชุดกับ train คะแนนบน leaderboard จึงน่าจะต่ำกว่าที่วัดเองจาก train (บทที่ 4 มีตัวอย่างจริง)

> **สรุป** ข้อมูลหนึ่งข้อคือ `input` บวกกับสนามของมัน test ยากกว่า train สองทาง คือสนามใหม่และสำนวนใหม่
> บทถัดไปบอกว่าแผนที่ถูกต้องต้องเขียนอย่างไร
