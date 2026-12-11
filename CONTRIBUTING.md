# การทำงานกับ repo นี้

## Branch

| Branch | ใช้ทำอะไร | เข้ามาทางไหน |
|---|---|---|
| `main` | รุ่นที่เสถียร ใช้วัดผลจริงได้ | PR จาก `dev` เท่านั้น |
| `dev` | รวมงานที่กำลังทำ | PR จาก branch ด้านล่าง |
| `feat/<เรื่อง>` `fix/<เรื่อง>` | งานทั่วไปของ bench | แตกจาก `dev` |
| `pipeline/<ชื่อ>` | ทดลอง pipeline หนึ่งตัว เช่น `pipeline/walkie-v2` | แตกจาก `dev` และ merge เมื่อจะเก็บไว้ใช้ |
| `workshop/kaggle-v1` | สื่ออบรมที่ตรงกับการแข่งบน Kaggle **หยุดแก้หลังเปิดแข่ง** ยกเว้นแก้ข้อผิดพลาด | แตกจาก `dev` ตอนพร้อมเปิด |

## ข้อมูลมีเวอร์ชัน

- `data/v1` เปลี่ยนไม่ได้หลังเปิดแข่ง คะแนนต่างเวอร์ชันเทียบกันไม่ได้ ถ้าต้องแก้เฉลยหรือกติกา ให้สร้าง `data/v2`
- ติด tag `data-v1` ที่ commit ที่ใช้เปิดแข่ง

## ห้าม commit เฉลย

repo นี้เป็น **public** ทุกอย่างใน `private/` ต้องอยู่นอก git: `solution.csv`, `test_labelled.csv`,
`test_config.json` (seed) และ `phrases_test.json` ใครได้ seed กับคลังสำนวนไปก็สร้างเฉลยใหม่ได้

## ก่อนเปิด PR

```bash
uv run walkie-bench fetch     # ครั้งแรกครั้งเดียว
uv run pytest
uv run python scripts/build_notebooks.py --run   # ถ้าแก้โน้ตบุ๊ก (ต้อง walkie-bench bundle ก่อน)
```
