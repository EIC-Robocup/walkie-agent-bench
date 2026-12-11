<!-- วางในแท็บ Overview ของการแข่ง -->

# Walkie Planner Challenge: เปลี่ยนคำสั่งเป็นแผนของหุ่นยนต์

## Description

ในการแข่งขัน RoboCup@Home หุ่นยนต์บริการต้องฟังคำสั่งอย่าง
*"take a drink from the cabinet and give it to the waving person in the kitchen"*
แล้วลงมือทำเองทั้งหมด สมองของหุ่นยนต์ต้องแปลงประโยคนี้เป็นลำดับการเรียกเครื่องมือก่อน

หน้าที่ของคุณคือสร้าง pipeline ที่รับข้อความหนึ่งข้อ แล้วตอบเป็นแผน

```json
[{"name": "navigate", "arguments": {"location": "cabinet"}},
 {"name": "find_object", "arguments": {"object": "drink"}},
 {"name": "pick", "arguments": {"object": "drink"}},
 {"name": "navigate", "arguments": {"location": "kitchen"}},
 {"name": "find_person", "arguments": {"person": "waving"}},
 {"name": "deliver", "arguments": {"object": "drink", "recipient": "waving"}}]
```

มีโจทย์สองแบบ

- **gpsr** คำสั่งเดียวจากผู้สั่งที่ยืนรออยู่ที่ `instruction point`
- **finals** ปัญหาในบ้าน 1–3 ข้อ เช่น ของตกพื้น ของอยู่ผิดที่ หรือมีคนขอให้ช่วย

ความท้าทาย: ข้อความบางส่วนมาจากระบบฟังเสียงที่ได้ยินเพี้ยน และ **ครึ่งหนึ่งของ test อยู่ในสนามที่ไม่มีใน train**

เริ่มที่โน้ตบุ๊ก *01 · เริ่มต้น* จะได้ submission แรกโดยไม่ต้องใช้ GPU

## Evaluation

คะแนนต่อข้อ = **0.5 × step_f1 + 0.5 × exact** และคะแนนรวมคือค่าเฉลี่ยทุกข้อ (0–1 ยิ่งมากยิ่งดี)

- **step_f1** เทียบทีละขั้นตามลำดับ ชื่อเครื่องมือถูกได้ 0.4 อาร์กิวเมนต์ถูกได้อีกสูงสุด 0.6
  ขั้นที่ขาด เกิน หรือผิดลำดับทำให้คะแนนลด `navigate` มีน้ำหนักครึ่งหนึ่งของเครื่องมืออื่น
- **exact** ได้ 1 เมื่อถูกทั้งแผน

ตัวพิมพ์ใหญ่เล็ก `_` กับเว้นวรรค และ a/an/the นำหน้า ไม่มีผล คำตอบที่ไม่ใช่ JSON ได้ 0 เฉพาะข้อนั้น
โค้ดให้คะแนนอยู่ใน `walkie_metric.py` ใช้ทดสอบเองได้

### Submission file

```
id,plan
test_00000,"[{""name"": ""navigate"", ""arguments"": {""location"": ""kitchen""}}]"
test_00001,[]
```

ใช้ `DataFrame.to_csv(index=False)` แล้วเครื่องหมายคำพูดจะถูกต้องเอง
