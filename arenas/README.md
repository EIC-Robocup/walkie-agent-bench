# Arenas

One JSON per arena: rooms, locations (`placement: true` = things can be put there),
person names, and object categories with the place each category belongs to.

Vocabulary facts come from the official RoboCup@Home competition repos (see each file's
`source`). We keep clean JSON rather than calling the upstream markdown parser, because
that parser drops rows on some of these files. Corrections made:

| Arena | Correction |
|---|---|
| all | test-only classes (`carry_my_luggage`, `laundry`, ...) removed; `_` in object names -> space |
| salvador2025 | location `-` removed; accents folded (`Antônia` -> `Antonia`, `Patrícia` -> `Patricia`) |
| germanopen2026 | `utiliy room` -> `utility room`; only the first 20 of the ~100 names kept |
| incheon2026 | `cooking table` row is missing a `\|` upstream: read as a placement location that stores cleaning supplies; storage `foods` matched to category `food` |
| bangkok_home | **fictional**, written for this benchmark so one arena exists nowhere else |
