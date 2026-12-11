<!-- วางในแท็บ Data ของการแข่ง ส่วนกติกาคัดลอกจาก docs/PLAN_RULES.md -->

## ไฟล์

- **train.csv** 3,200 ข้อพร้อมเฉลย
- **test.csv** 600 ข้อ
- **sample_submission.csv** ตัวอย่างรูปแบบคำตอบ
- **arenas.json** ห้อง สถานที่ ชื่อคน และของในแต่ละสนาม
- **tools.json** เครื่องมือ 18 ตัวที่เรียกได้
- **walkie_metric.py** โค้ดให้คะแนน · **walkie_prompting.py** ตัวช่วยเขียน prompt · **walkie_backends.py** เลือกรัน model บน GPU หรือ OpenRouter · **walkie_rules.py** baseline แบบกฎ · **walkie_toolbox.py** สร้างเครื่องมือของตัวเอง · **walkie_checks.py** หาแผนที่เป็นไปไม่ได้

## คอลัมน์

- `id` · `task` (`gpsr`, `finals` หรือ `multi`) · `arena` ชื่อสนามใน arenas.json · `input` ข้อความที่ให้มา
- `plan` เฉลย เป็น JSON list ของ tool call (เฉพาะ train)
- `kind` ชนิดคำสั่ง และ `style` (`official`, `reworded`, `transcript`) ไว้วิเคราะห์ผล (เฉพาะ train)

## กติกาการเขียนแผน

คำสั่งเดียวอาจทำได้หลายวิธี เพื่อให้มีเฉลยแบบเดียว ทุกแผนใช้กติกานี้

### หลักทั่วไป

1. เครื่องมือค้นหา นับ และตรวจ ทำงานกับ **ที่ที่หุ่นยนต์อยู่** จึงต้อง `navigate` ไปก่อน
2. ไม่ต้อง `navigate` ไปที่ที่อยู่แล้ว (ใส่มาก็ไม่เสียคะแนน)
3. ใช้ชื่อจาก `arenas.json` เสมอ แม้ข้อความจะสะกดเพี้ยน หมวดของใช้รูปเอกพจน์ (`drink`)
   ตัวพิมพ์ใหญ่เล็ก `_` กับเว้นวรรค และ a/an/the นำหน้า ไม่มีผลต่อคะแนน
4. **"me" คือคนที่ออกคำสั่ง** ใน GPSR รออยู่ที่ `instruction point` ใน Finals รออยู่ตรงที่หุ่นยนต์พบเขา
5. ไม่ต้องกลับไปหาคนสั่ง ถ้าคำสั่งไม่ได้ให้นำของหรือคำตอบไปให้

### GPSR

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

### Finals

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

### Multi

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

ที่มา: คำสั่งสร้างด้วย CommandGenerator ทางการของ RoboCup@Home และคำศัพท์สนามจาก repo การแข่งขันของ RoboCupAtHome
สนาม `bangkok_home` เป็นสนามสมมติ
