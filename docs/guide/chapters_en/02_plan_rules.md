# How to write a plan

A command can be carried out in many ways, but there is only one answer. These rules make everyone write the same plan.

## Five principles

1. **Go there first.** Tools that search, count or inspect work only where the robot is standing, so `navigate` first
2. **Do not go where you already are.** A repeated `navigate` to the same place costs nothing, though
3. **Use the arena's names**, even if the text misspells them. Categories are singular: `drink`, not `drinks`
4. **Know where "me" is.** "Me" is the person who gave the command
5. **Do no more than asked.** When the job is done, do not go back unless there is an object or an answer to bring

Take special care with number 4, because "me" is in a different place in each task.

![Commands that bring something to me. Blue is the way out, orange is the way back: to the instruction point in gpsr, to the person who asked in finals](fig/ch2_who_is_me.svg)

The right side is `train_00852`. A person at the armchair says *"get a dish from the bed and give it to me"*, so the plan goes to
the bed and returns to the armchair, not to the instruction point.

## The 18 tools

| Tool | Arguments | Use it to |
| --- | --- | --- |
| `navigate` | `location` | go to a room, a location or the `instruction point` |
| `find_object` | `object` | look for an object, before picking it up in gpsr |
| `pick` | `object` | pick up an object |
| `place` | `object`, `location` | put an object down; navigate there first |
| `deliver` | `object`, `recipient` | hand an object to a person |
| `throw_in_trash` | `object` | throw away; the robot finds the bin, no navigate needed |
| `find_person` | `person` | find a person before doing anything with them |
| `greet` | `person` | greet a person |
| `follow` | `person`, `to_location` | follow; give `to_location` only if the command names it |
| `guide` | `person`, `to_location` | lead a person somewhere |

| Tool | Arguments | Use it to |
| --- | --- | --- |
| `count_objects` | `category` | count the objects of a category |
| `count_people` | `person` | count people who match a description |
| `get_person_info` | `info` | read a `name`, `pose` or `gesture` |
| `get_object_property` | `property`, `category` | find the biggest, heaviest, ... object |
| `say` | `topic` | talk about a set topic, or `result`: the answer just found |
| `report_problem` | `problem`, `object` | finals: say which problem was found |
| `open_door` | `door` | open a door |
| `close_appliance` | `appliance` | close an appliance |

### Arguments with fixed values

| Argument | Allowed values |
| --- | --- |
| `person` | a name · clothing such as `blue t shirt` · `anyone` if not described · or a pose or gesture: `waving`, `raising_left_arm`, `raising_right_arm`, `pointing_left`, `pointing_right`, `sitting`, `standing`, `lying_down` |
| `property` | `biggest`, `smallest`, `heaviest`, `lightest`, `thinnest` (for "largest" use `biggest`) |
| `category` | a singular category of the arena, or `object` if the command names none |
| `topic` | `result`, `about_yourself`, `time`, `today`, `tomorrow`, `team_name`, `team_country`, `team_affiliation`, `day_of_week`, `day_of_month` |
| `problem` | `trash`, `misplaced_object`, `person_request`, `laundry_basket`, `open_dishwasher` |
| `recipient` | `me`, or the same value used in `find_person` |

## Plan patterns for gpsr

In these tables A and B are places, P is a person, X is an object and IP is the `instruction point`.

| The command says to | Plan |
| --- | --- |
| get X from A | navigate(A) → find_object(X) → pick(X) |
| ... and put it on B | navigate(B) → place(X, B) |
| ... and bring it to me | navigate(IP) → deliver(X, me) |
| ... and give it to P in room B | navigate(B) → find_person(P) → deliver(X, P) |
| ... and throw it away | throw_in_trash(X) |
| meet or find P at A | navigate(A) → find_person(P) |
| greet P at A | navigate(A) → find_person(P) → greet(P) |
| take P from A to B | navigate(A) → find_person(P) → guide(P, B) |

| The command asks | Plan |
| --- | --- |
| how many at A | navigate(A) → count_objects → navigate(IP) → say(result) |
| name or pose of the person at A | navigate(A) → find_person(anyone) → get_person_info → navigate(IP) → say(result) |
| the biggest object on A | navigate(A) → get_object_property → navigate(IP) → say(result) |
| to tell the person at B instead | ... → navigate(B) → find_person(anyone) → say(result) |

### Worked example

`train_00099` is a `transcript` row in the arena `template2026`.

> er please go to the bathroom find an ice tea and then pick it up and take it to the office and give it to the person raising there left um arm

1. Go to the bathroom: `navigate(bathroom)`
2. Find the *ice tea*, which this arena calls **iced tea**: `find_object(iced tea)`
3. Pick it up: `pick(iced tea)`
4. Go to the office: `navigate(office)`
5. Find the person; *raising there left um arm* means the left arm is raised: `find_person(raising_left_arm)`
6. Hand it to the same person: `deliver(iced tea, raising_left_arm)`

> **Watch out** `meet` means go and find the person, so only `find_person`. But `greet`, `salute`, `say hello to` and
> `introduce yourself to` also need a `greet` after it.

## Plan patterns for finals

Solve the problems **in the order given**. At each one, `report_problem` before acting. The object that is the problem needs no
`find_object`, because the robot already sees it. If a person asks for an object, though, work as in gpsr: `find_object` before `pick`.

![Most finals problems start with the same two steps, then branch by type of problem](fig/ch2_finals_pattern.svg)

| You see | Plan after navigate |
| --- | --- |
| X on the floor | report_problem(trash, X) → pick(X) → throw_in_trash(X) |
| X in the wrong place | report_problem(misplaced_object, X) → pick(X) → navigate(default location) → place(X, default location) |
| the dishwasher is open | report_problem(open_dishwasher) → close_appliance(dishwasher) |
| a laundry basket | report_problem(laundry_basket) → pick(laundry basket) → navigate(washing machine) → place(laundry basket, washing machine) |
| a person asks for help | report_problem(person_request) → do the request as in gpsr |
| a guest waits behind the exit door | open_door(exit) → greet(guest) → do the request as in gpsr |

The guest is the one exception that needs **no** `report_problem`, because you already know where they are. The guest's "me" is at the `exit`.

### Worked example

`train_00019` in the arena `salvador2025`: a tangerine is on the office floor, and a mayo is in the wrong place on the bedside table.

1. `navigate(office)` → `report_problem(trash, tangerine)` → `pick(tangerine)` → `throw_in_trash(tangerine)`
2. `navigate(bedside table)` → `report_problem(misplaced_object, mayo)` → `pick(mayo)`
3. Mayo is a food, kept in the cabinet: `navigate(cabinet)` → `place(mayo, cabinet)`

> **Try it** Write the plan for this row yourself (`train_00188`, arena `germanopen2026`), then compare it with the `plan` column.
>
> A person at the drawer is raising their hand. They say: "Let me know which object on the sink is the smallest."

## Plan patterns for multi

As in gpsr, the person waits at the `instruction point`, but gives three commands in one go. Work in two stages.

1. First decide **what the speaker finally wants**, and in which order
2. Plan each command as in gpsr and join the plans. Finish one command before starting the next, never interleave them

| `kind` | The speaker says | What to do |
| --- | --- | --- |
| `reorder` | Actually, do this one first: … | move that command to the front |
| `cancel` | Never mind the second task. | leave that command out completely |
| `correct` | Sorry, I said milk, but I meant coke. | use the new value instead of the old one |
| `again` | Finally, do the first task again, but with Ana instead of Maria. | repeat that command at the end with the new value |
| `same_place` | … the place where the cup was at first | use the place given for the cup in an earlier command |
| `put_away` | … the place where it belongs | use the category's `default_location` |

A row has 1 to 3 of these twists. "The second task" counts in the order **spoken**. When a row also changes the order, the speaker
points to a command by name instead, as in "the task with Adel".

### Worked example

`train_02968` from chapter 1 has both `reorder` and `cancel`.

1. Move the third command to the front and drop the one with Adel. What is left is the red wine, then the heaviest object
2. `navigate(living room)` → `find_object(red wine)` → `pick(red wine)` → `navigate(storage rack)` → `place(red wine, storage rack)`
3. `navigate(pantry)` → `get_object_property(heaviest, object)` → `navigate(instruction point)` → `say(result)`

> **Summary** Go there first, use the arena's names, and always ask yourself where "me" is.
