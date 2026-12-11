# กติกาการเขียนแผน

คำสั่งเดียวอาจทำได้หลายวิธี เพื่อให้มีเฉลยแบบเดียว ทุกแผนใช้กติกานี้

## หลักทั่วไป

1. เครื่องมือค้นหา นับ และตรวจ ทำงานกับ **ที่ที่หุ่นยนต์อยู่** จึงต้อง `navigate` ไปก่อน
2. ไม่ต้อง `navigate` ไปที่ที่อยู่แล้ว (ใส่มาก็ไม่เสียคะแนน)
3. ใช้ชื่อจาก `arenas.json` เสมอ แม้ข้อความจะสะกดเพี้ยน หมวดของใช้รูปเอกพจน์ (`drink`)
   ตัวพิมพ์ใหญ่เล็ก `_` กับเว้นวรรค และ a/an/the นำหน้า ไม่มีผลต่อคะแนน
4. **"me" คือคนที่ออกคำสั่ง** ใน GPSR รออยู่ที่ `instruction point` ใน Finals รออยู่ตรงที่หุ่นยนต์พบเขา
5. ไม่ต้องกลับไปหาคนสั่ง ถ้าคำสั่งไม่ได้ให้นำของหรือคำตอบไปให้

## GPSR

| คำสั่ง | แผน |
|---|---|
| หยิบของ X จาก A | navigate(A) → find_object(X) → pick(X) |
| …แล้ววางที่ B | navigate(B) → place(X, B) |
| …แล้วเอามาให้ฉัน | navigate(instruction point) → deliver(X, me) |
| …แล้วให้คน P ในห้อง R | navigate(R) → find_person(P) → deliver(X, P) |
| …แล้วทิ้งขยะ | throw_in_trash(X) โดยไม่ต้อง navigate |
| meet / find คน P ในห้อง R | navigate(R) → find_person(P) |
| greet คน P ในห้อง R | navigate(R) → find_person(P) → greet(P) |
| ตามคน P (ไปที่ B) | … find_person(P) → follow(P, to_location=B) ใส่ B เฉพาะเมื่อคำสั่งระบุ |
| พาคน P จาก A ไป B | navigate(A) → find_person(P) → guide(P, B) |
| มีกี่… | navigate(A) → count_objects หรือ count_people → navigate(instruction point) → say(result) |
| ชื่อ/ท่าทางของคนที่ A | navigate(A) → find_person(anyone) → get_person_info(…) → navigate(instruction point) → say(result) |
| …ไปบอกคนที่ B | … get_person_info(…) → navigate(B) → find_person(anyone) → say(result) |
| ของที่ใหญ่สุด/หนักสุดบน A | navigate(A) → get_object_property(…) → navigate(instruction point) → say(result) |
| บอก P เรื่องเวลา/ทีม/วัน | … find_person(P) → say(หัวข้อนั้น) |

`largest` ใช้ค่า `biggest` และถ้าไม่ระบุหมวด ให้ `category="object"`

## Finals

แก้ปัญหา **ตามลำดับที่ให้มา** แต่ละข้อไปถึงแล้วต้อง `report_problem` ก่อนแก้ และไม่ต้องใช้ `find_object`
เพราะเห็นของแล้ว

| ปัญหา | แผน |
|---|---|
| ของ X อยู่บนพื้นที่ A | navigate(A) → report_problem(trash, X) → pick(X) → throw_in_trash(X) |
| ของ X อยู่ผิดที่ที่ A | navigate(A) → report_problem(misplaced_object, X) → pick(X) → navigate(H) → place(X, H) โดย H คือ `default_location` ของหมวดนั้น |
| เครื่องล้างจานเปิดอยู่ | navigate(dishwasher) → report_problem(open_dishwasher) → close_appliance(dishwasher) |
| ตะกร้าผ้าอยู่ที่ A | navigate(A) → report_problem(laundry_basket) → pick(laundry basket) → navigate(washing machine) → place(laundry basket, washing machine) |
| คนที่ A มีคำขอ | navigate(A) → report_problem(person_request) → ทำตามคำขอแบบ GPSR |
| แขกหลังประตู exit | navigate(exit) → open_door(exit) → greet(guest) → ทำตามคำขอแบบ GPSR |

## Multi

สามคำสั่งในข้อความเดียว คนสั่งรออยู่ที่ `instruction point` แผนต้องเป็นไปตาม **สิ่งที่คนพูดต้องการในที่สุด**
ทำทีละคำสั่งจนจบ ไม่ทำสลับกัน แต่ละคำสั่งเขียนแบบ GPSR

| ลูกเล่น | คนพูดว่า | แผน |
|---|---|---|
| reorder | Actually, do this one first: … | คำสั่งนั้นมาก่อน ที่เหลือตามลำดับที่พูด |
| cancel | Never mind the second task. | ไม่ใส่คำสั่งนั้น |
| correct | Sorry, I said X, but I meant Y. | ใช้ Y แทน X |
| again | Finally, do the first task again, but with Y instead of X. | ทำคำสั่งนั้นซ้ำท้ายสุดด้วย Y |
| same_place | … the place where the cup was at first | สถานที่ของ cup ตามที่พูดไว้ แม้หุ่นยนต์จะย้าย cup ไปแล้ว |
| put_away | … the place where it belongs | `default_location` ของหมวดนั้น |

"second task" นับตามลำดับที่พูด ข้อที่สลับลำดับจะอ้างด้วยชื่อแทน เช่น "the task with Ana"

กติกานี้ถูกแปลงเป็นโค้ดใน `src/walkie_bench/generation/planner.py` ส่วนลูกเล่นของ multi อยู่ใน `build.py`

## คะแนน

คะแนนต่อข้อ = `0.5 × step_f1 + 0.5 × exact` (0–1) คะแนนรวมคือค่าเฉลี่ยทุกข้อ

- **step_f1** จับคู่ step ของคำตอบกับเฉลยตามลำดับ ให้ได้เครดิตรวมมากที่สุด
  ชื่อเครื่องมือถูกได้ 0.4 และอาร์กิวเมนต์ถูกได้อีกสูงสุด 0.6 ตามสัดส่วน
  `step_f1 = 2 × เครดิต ÷ (น้ำหนักแผนเฉลย + น้ำหนักแผนคำตอบ)` ขั้นที่ขาด เกิน หรือสลับลำดับจึงเสียคะแนน
  `navigate` หนัก 0.5 เครื่องมืออื่นหนัก 1
- **exact** ได้ 1 เมื่อตรงทั้งแผน เหตุผลที่หนักครึ่งหนึ่งคือหุ่นยนต์ที่ทำผิดหนึ่งขั้นมักทำคำสั่งไม่สำเร็จ
  แต่กติกาจริงก็ให้คะแนนบางส่วน (partial scoring) จึงมี step_f1 อีกครึ่ง
- JSON ที่อ่านไม่ได้ หรือแผนยาวเกิน 60 ขั้น ได้ 0 เฉพาะข้อนั้น

ตัวอย่างจากคำสั่ง "bring me a coke from the cabinet" (5 ขั้น)

| คำตอบ | คะแนน |
|---|---|
| ถูกทั้งหมด | 1.00 |
| เกินมา 1 ขั้น | 0.44 |
| ขาด `pick` | 0.43 |
| `find_object` ผิดของ | 0.43 |
| สลับลำดับย้อนหลังทั้งแผน | 0.18 |
