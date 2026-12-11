# กติกาการเขียนแผน

คำสั่งหนึ่งทำได้หลายวิธี แต่เฉลยมีแบบเดียว บทนี้คือกติกาที่ทำให้ทุกคนเขียนแผนตรงกัน

## หลักห้าข้อ

1. **ต้องไปก่อนจึงทำได้** เครื่องมือค้นหา นับ และตรวจ ทำงานเฉพาะที่ที่หุ่นยนต์ยืนอยู่ จึงต้อง `navigate` ไปก่อน
2. **ไม่ต้องไปที่ที่อยู่แล้ว** ถ้าใส่ `navigate` ซ้ำที่เดิมก็ไม่เสียคะแนน
3. **ใช้ชื่อจากสนาม** แม้ข้อความจะสะกดเพี้ยน และหมวดของใช้รูปเอกพจน์ เช่น `drink` ไม่ใช่ `drinks`
4. **รู้ว่า "me" อยู่ที่ไหน** me คือคนที่ออกคำสั่ง
5. **ไม่ทำเกินคำสั่ง** ทำงานเสร็จแล้วไม่ต้องเดินกลับ ถ้าไม่มีของหรือคำตอบต้องนำไปให้

ข้อ 4 ต้องระวังเป็นพิเศษ เพราะ me ของสอง task อยู่คนละที่

![คำสั่งให้นำของมาให้ me เส้นสีน้ำเงินคือขาไปหยิบ เส้นสีส้มคือขากลับ ใน gpsr กลับไปที่ instruction point ใน finals กลับไปหาคนที่ขอ](fig/ch2_who_is_me.svg)

ภาพขวามาจาก `train_00852`: คนที่ armchair ขอว่า *"get a dish from the bed and give it to me"* แผนจึงไปที่ bed แล้วกลับมาที่ armchair
ไม่ใช่ instruction point

## เครื่องมือ 18 ตัว

| เครื่องมือ | อาร์กิวเมนต์ | ใช้เมื่อ |
| --- | --- | --- |
| `navigate` | `location` | ไปห้อง สถานที่ หรือ `instruction point` |
| `find_object` | `object` | หาของ ก่อนหยิบใน gpsr |
| `pick` | `object` | หยิบของ |
| `place` | `object`, `location` | วางของ ต้อง navigate ไปที่นั่นก่อน |
| `deliver` | `object`, `recipient` | ยื่นของให้คน |
| `throw_in_trash` | `object` | ทิ้งขยะ หุ่นยนต์หาถังเอง ไม่ต้อง navigate |
| `find_person` | `person` | หาคน ก่อนทำอะไรกับคนนั้น |
| `greet` | `person` | ทักทาย |
| `follow` | `person`, `to_location` | เดินตาม ใส่ `to_location` เฉพาะเมื่อคำสั่งบอกปลายทาง |
| `guide` | `person`, `to_location` | พาคนไปส่ง |

| เครื่องมือ | อาร์กิวเมนต์ | ใช้เมื่อ |
| --- | --- | --- |
| `count_objects` | `category` | นับของในหมวด |
| `count_people` | `person` | นับคนตามลักษณะ |
| `get_person_info` | `info` | ดูชื่อ ท่า หรือ gesture: `name`, `pose`, `gesture` |
| `get_object_property` | `property`, `category` | หาของที่ใหญ่สุด หนักสุด ฯลฯ |
| `say` | `topic` | พูดตามหัวข้อที่กำหนด หรือ `result` คือคำตอบที่เพิ่งหาได้ |
| `report_problem` | `problem`, `object` | finals: บอกว่าเจอปัญหาอะไร |
| `open_door` | `door` | เปิดประตู |
| `close_appliance` | `appliance` | ปิดเครื่องใช้ไฟฟ้า |

### ค่าที่มีรายการตายตัว

| อาร์กิวเมนต์ | ค่าที่ใช้ได้ |
| --- | --- |
| `person` | ชื่อคน · เสื้อผ้า เช่น `blue t shirt` · `anyone` ถ้าไม่บอกลักษณะ · หรือท่าทาง: `waving`, `raising_left_arm`, `raising_right_arm`, `pointing_left`, `pointing_right`, `sitting`, `standing`, `lying_down` |
| `property` | `biggest`, `smallest`, `heaviest`, `lightest`, `thinnest` (คำว่า largest ให้ใช้ `biggest`) |
| `category` | ชื่อหมวดเอกพจน์ของสนาม หรือ `object` ถ้าคำสั่งไม่ระบุหมวด |
| `topic` | `result`, `about_yourself`, `time`, `today`, `tomorrow`, `team_name`, `team_country`, `team_affiliation`, `day_of_week`, `day_of_month` |
| `problem` | `trash`, `misplaced_object`, `person_request`, `laundry_basket`, `open_dishwasher` |
| `recipient` | `me` หรือค่าเดียวกับที่ใช้ใน `find_person` |

## รูปแบบแผนของ gpsr

ในตาราง A, B คือสถานที่ P คือคน X คือของ และ IP คือ `instruction point`

| คำสั่งบอกให้ | แผน |
| --- | --- |
| หยิบ X จาก A | navigate(A) → find_object(X) → pick(X) |
| … แล้ววางที่ B | navigate(B) → place(X, B) |
| … แล้วเอามาให้ me | navigate(IP) → deliver(X, me) |
| … แล้วให้ P ในห้อง B | navigate(B) → find_person(P) → deliver(X, P) |
| … แล้วทิ้ง | throw_in_trash(X) |
| meet หรือ find P ที่ A | navigate(A) → find_person(P) |
| greet P ที่ A | navigate(A) → find_person(P) → greet(P) |
| พา P จาก A ไป B | navigate(A) → find_person(P) → guide(P, B) |

| คำสั่งถามว่า | แผน |
| --- | --- |
| มีกี่อย่างที่ A | navigate(A) → count_objects → navigate(IP) → say(result) |
| ชื่อหรือท่าของคนที่ A | navigate(A) → find_person(anyone) → get_person_info → navigate(IP) → say(result) |
| ของที่ใหญ่สุดบน A | navigate(A) → get_object_property → navigate(IP) → say(result) |
| ให้ไปบอกคนที่ B แทน | … → navigate(B) → find_person(anyone) → say(result) |

### ตัวอย่างทีละขั้น

`train_00099` เป็นแบบ `transcript` ในสนาม `template2026`

> er please go to the bathroom find an ice tea and then pick it up and take it to the office and give it to the person raising there left um arm

1. ไปที่ห้องน้ำ: `navigate(bathroom)`
2. หาของ *ice tea* สนามนี้เรียกว่า **iced tea**: `find_object(iced tea)`
3. หยิบ: `pick(iced tea)`
4. ไปห้องทำงาน: `navigate(office)`
5. หาคน *raising there left um arm* คือยกแขนซ้าย: `find_person(raising_left_arm)`
6. ยื่นของให้คนเดิม: `deliver(iced tea, raising_left_arm)`

> **ระวัง** `meet` แปลว่าไปหาให้เจอ ใช้แค่ `find_person` ส่วน `greet`, `salute`, `say hello to` และ `introduce yourself to`
> ต้องมี `greet` ต่อท้ายด้วย

## รูปแบบแผนของ finals

แก้ปัญหา **ตามลำดับที่ให้มา** ไปถึงแต่ละจุดแล้วต้อง `report_problem` ก่อนลงมือ ของที่เป็นปัญหาไม่ต้อง
`find_object` เพราะเห็นอยู่แล้ว แต่ถ้าคนขอให้ไปหยิบของ ให้ทำแบบ gpsr คือต้อง `find_object` ก่อน `pick`

![ปัญหาส่วนใหญ่ใน finals เริ่มด้วยสองขั้นเดียวกัน แล้วแยกตามชนิดปัญหา](fig/ch2_finals_pattern.svg)

| เห็นว่า | แผนหลัง navigate |
| --- | --- |
| X อยู่บนพื้น | report_problem(trash, X) → pick(X) → throw_in_trash(X) |
| X อยู่ผิดที่ | report_problem(misplaced_object, X) → pick(X) → navigate(ที่เก็บ) → place(X, ที่เก็บ) |
| เครื่องล้างจานเปิดอยู่ | report_problem(open_dishwasher) → close_appliance(dishwasher) |
| ตะกร้าผ้าวางอยู่ | report_problem(laundry_basket) → pick(laundry basket) → navigate(washing machine) → place(laundry basket, washing machine) |
| มีคนขอความช่วยเหลือ | report_problem(person_request) → ทำตามคำขอแบบ gpsr |
| แขกรอหลังประตู exit | open_door(exit) → greet(guest) → ทำตามคำขอแบบ gpsr |

กรณีแขกเป็นข้อยกเว้นเดียวที่ **ไม่ต้อง** `report_problem` เพราะรู้ตำแหน่งอยู่แล้ว และ me ของแขกอยู่ที่ `exit`

### ตัวอย่างทีละขั้น

`train_00019` ในสนาม `salvador2025`: tangerine อยู่บนพื้นใน office และ mayo อยู่ผิดที่บน bedside table

1. `navigate(office)` → `report_problem(trash, tangerine)` → `pick(tangerine)` → `throw_in_trash(tangerine)`
2. `navigate(bedside table)` → `report_problem(misplaced_object, mayo)` → `pick(mayo)`
3. mayo อยู่หมวด food ซึ่งเก็บที่ cabinet: `navigate(cabinet)` → `place(mayo, cabinet)`

> **ลองทำ** เขียนแผนของข้อนี้เอง (`train_00188` สนาม `germanopen2026`) แล้วเทียบกับคอลัมน์ `plan`
>
> A person at the drawer is raising their hand. They say: "Let me know which object on the sink is the smallest."

## รูปแบบแผนของ multi

คนสั่งยืนรอที่ `instruction point` เหมือน gpsr และพูดสามคำสั่งรวดเดียว คิดสองจังหวะ

1. สรุปก่อนว่า **สุดท้ายแล้วคนพูดต้องการอะไร** ตามลำดับไหน
2. เขียนแผนทีละคำสั่งแบบ gpsr แล้วต่อกัน ทำให้จบคำสั่งหนึ่งก่อนจึงเริ่มคำสั่งถัดไป ห้ามทำสลับกัน

| `kind` | คนพูดว่า | ต้องทำ |
| --- | --- | --- |
| `reorder` | Actually, do this one first: … | ย้ายคำสั่งนั้นมาไว้หน้าสุด |
| `cancel` | Never mind the second task. | ไม่ใส่คำสั่งนั้นในแผนเลย |
| `correct` | Sorry, I said milk, but I meant coke. | ใช้ค่าใหม่แทนค่าเก่า |
| `again` | Finally, do the first task again, but with Ana instead of Maria. | ทำคำสั่งนั้นซ้ำตอนท้ายด้วยค่าใหม่ |
| `same_place` | … the place where the cup was at first | ใช้สถานที่ของ cup ตามที่พูดไว้ในคำสั่งก่อนหน้า |
| `put_away` | … the place where it belongs | ใช้ `default_location` ของหมวดนั้น |

หนึ่งข้อมีลูกเล่นได้ 1 ถึง 3 อย่าง คำว่า "second task" นับตามลำดับที่ **พูด** ถ้าข้อนั้นมีการสลับลำดับ คนพูดจะอ้างด้วยชื่อแทน
เช่น "the task with Adel"

### ตัวอย่างทีละขั้น

`train_02968` ในบทที่ 1 มีทั้ง `reorder` และ `cancel`

1. ย้ายข้อสามมาหน้าสุด แล้วตัดข้อของ Adel ออก เหลือ red wine แล้วตามด้วยของที่หนักที่สุด
2. `navigate(living room)` → `find_object(red wine)` → `pick(red wine)` → `navigate(storage rack)` → `place(red wine, storage rack)`
3. `navigate(pantry)` → `get_object_property(heaviest, object)` → `navigate(instruction point)` → `say(result)`

> **สรุป** ไปก่อนจึงทำได้ ใช้ชื่อจากสนาม และถามตัวเองเสมอว่า me อยู่ที่ไหน
