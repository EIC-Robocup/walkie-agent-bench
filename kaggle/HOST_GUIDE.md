# คู่มือผู้จัด: เปิดการแข่งบน Kaggle

ต้องทำในหน้าเว็บ Kaggle ด้วยบัญชีผู้จัด ชื่อปุ่มบนเว็บอาจต่างจากนี้เล็กน้อย

## 1. เตรียมไฟล์

```bash
uv run walkie-bench bundle
```

| โฟลเดอร์ | ใครเห็น |
|---|---|
| `dist/kaggle/competition_data/` | ผู้เข้าแข่งทุกคน |
| `dist/kaggle/host_only/` | **ผู้จัดเท่านั้น** มีเฉลย `solution.csv` |

คำสั่งนี้ต้องมี `private/` ซึ่งอยู่เฉพาะในเครื่องที่สร้างข้อมูล **สำรองโฟลเดอร์นี้ไว้ในที่ส่วนตัว**

## 2. สร้างการแข่ง

1. kaggle.com/competitions → Host a Competition → Community ตั้งการเข้าถึงเป็นเฉพาะผู้มีลิงก์เชิญ
2. **Data**: อัปโหลดไฟล์ทั้งหมดใน `competition_data/`
3. **Evaluation**
   - สร้าง metric ใหม่จาก `host_only/walkie_metric.py` (วางทั้งไฟล์ ฟังก์ชันที่ Kaggle เรียกคือ `score`)
   - อัปโหลด `host_only/solution.csv` ตั้ง `id` เป็น row ID และ `Usage` เป็นตัวแบ่ง Public/Private (40/60)
   - อัปโหลด `sample_submission.csv`
   - ตั้งทิศทางคะแนนเป็น **มากกว่าดีกว่า**
4. **Overview / Data / Rules**: วางข้อความจาก `overview.md`, `data.md`, `rules.md`

## 3. ตรวจก่อนเปิด (ห้ามข้าม)

metric ผ่าน test ในเครื่องแล้ว แต่ยังไม่เคยรันบน Kaggle จริง

- [ ] ส่ง `sample_submission.csv` ต้องได้ **0.000**
- [ ] ส่ง `solution.csv` ที่ลบคอลัมน์ `Usage` ออก ต้องได้ **1.000** แล้วลบ submission นี้หรือใช้บัญชีผู้จัดเท่านั้น
- [ ] รัน Notebook 01 บน Kaggle แล้วส่ง คะแนนรวม public กับ private ควรเฉลี่ยใกล้ **0.328**
- [ ] รัน Notebook 02 และ 03 บน GPU T4 ให้จบ จดเวลาและคะแนนลงตารางใน README
- [ ] เปิดด้วยบัญชีอื่นที่ไม่ใช่ผู้จัด ต้องไม่เห็น `solution.csv`

## 4. โน้ตบุ๊ก

อัปโหลด `notebooks/*.ipynb` ไปที่แท็บ Code ของการแข่ง แนบข้อมูลของการแข่งเป็น input
โน้ตบุ๊กหาโฟลเดอร์ข้อมูลเอง ไม่ต้องแก้ path

## 5. หลังเปิด

- ห้ามแก้ `data/v1` ถ้าเจอเฉลยผิด ให้ประกาศ แก้ solution บน Kaggle แล้ว rescore
- ติด tag `data-v1` ที่ commit ที่ใช้
- แผนอบรมอยู่ที่ [docs/WORKSHOP.md](../docs/WORKSHOP.md)
