# ข้อมูล v1

| ไฟล์ | คอลัมน์ |
|---|---|
| `train.csv` | `id, task, arena, input, plan, kind, style` |
| `test.csv` | `id, task, arena, input` |
| `sample_submission.csv` | `id, plan` |
| `arenas.json` | ต่อสนาม: ห้อง สถานที่ (`placement` = วางของได้) ชื่อคน หมวดของและที่เก็บประจำ |
| `tools.json` | เครื่องมือ 18 ตัว ในรูปแบบ function calling ของ OpenAI |

- `task`: `gpsr` = คำสั่งเดียว, `finals` = ปัญหาในบ้าน 1–3 ข้อ บางข้อเป็นคำขอจากคน
- `plan`: JSON list ของ `{"name": ..., "arguments": {...}}`
- `kind`: template ของ generator (GPSR) หรือชนิดปัญหา (Finals)
- `style`: ลักษณะข้อความ
  - `official` ประโยคจาก generator ตรง ๆ ใน Finals หมายถึงเฉพาะคำขอของคน
  - `reworded` เปลี่ยนสำนวน ความหมายเดิม
  - `transcript` เหมือนผลจากระบบฟังเสียง: ไม่มีวรรคตอน มีคำติดปาก มีคำที่ฟังเพี้ยน

## สร้างอย่างไร

1. **GPSR** เรียก `CommandGenerator` ทางการ และบันทึกว่าแต่ละช่องสุ่มได้คำอะไร (`generation/recorder.py`)
   มี test ยืนยันว่า seed เดียวกันได้ประโยคตรงกับของทางการ
2. **Finals** ใช้รูปแบบปัญหาจาก `EgpsrCommandGenerator` และเพิ่มตะกร้าผ้า ประตูเครื่องล้างจาน และแขกหน้าประตู
   ตาม[กติกา Finals](https://github.com/RoboCupAtHome/RuleBook/blob/master/tasks/Finals.tex)
3. **เฉลย** แปลงจากค่าที่บันทึกไว้ด้วยกฎใน [docs/PLAN_RULES.md](../docs/PLAN_RULES.md)
4. **เปลี่ยนสำนวน** ด้วยคลังประโยค (`phrases/`) ไม่ได้ใช้ LLM อย่างที่กรรมการใช้ในวันแข่ง
   ข้อดีคือเฉลยไม่เพี้ยน ข้อเสียคือหลากหลายน้อยกว่าของจริง test ใช้คลังคนละชุดกับ train

## สิ่งที่ต่างจากการแข่งจริง

- generator ทางการออกคำสั่งขึ้นต้น "go to" บ่อยมาก เราจำกัดจำนวนแต่ละแบบเพื่อให้แบบที่หายากถูกวัดด้วย
- ตัดคำสั่งที่ให้พาคนไปยังที่ที่เขาอยู่แล้ว และสิ่งของที่อยู่ถูกที่อยู่แล้ว
- ไม่มีการรับ 3 คำสั่งพร้อมกันแล้วทำสลับกัน (interleaving)
- ใน Finals บอกปัญหาเป็นข้อความ ส่วนหุ่นยนต์จริงต้องหาเอง
- ไวยากรณ์แปลก ๆ เช่น "a peanuts" มาจาก generator ทางการ
