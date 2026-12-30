# The CEO's grades, version 1.4 (2026-12-30)

Pasted by the CEO from `viewer_run_v14.html`, word for word.

```
Play lab running plays, build run-v1.4
Play 1 (Inside zone, box 6): picked: B | believable: yes | line upfield: right | LB fill: too slow | right lane: no | corners and safeties: right
Play 2 (Gap run, guard pulls, box 7): picked: A | believable: yes | line upfield: right | LB fill: too slow | corners and safeties: right | decided by: back | worst: tackling | notes: i would expect some linebackers to beat the run blocking attempts more often.
Play 3 (Inside zone, box 8): believable: yes | corners and safeties: too good | decided by: line | worst: tackling
Play 4 (Gap run, guard pulls, box 6): believable: yes | line upfield: right | LB fill: too slow | corners and safeties: right | decided by: line
Play 5 (Inside zone, box 7): believable: yes | line upfield: right | LB fill: right | right lane: no | corners and safeties: too good | decided by: defense
Play 6 (Gap run, guard pulls, box 8): believable: yes | line upfield: right | LB fill: right | right lane: no | corners and safeties: right
Key (press speed, yd/s): play 1 A=4 B=5.5; play 2 A=5.5 B=4; play 3 A=5.5 B=4; play 4 A=4 B=5.5; play 5 A=4 B=5.5; play 6 A=4 B=5.5
```

## Tally
| Question | Answers |
|---|---|
| Believable | **yes 6 of 6** |
| Line upfield | right 5 |
| Linebacker fill | **too slow 3**, right 2 |
| Right lane | **no 3** (others not answered) |
| Corners and safeties | right 4, too good 2 |
| Which back | 5.5 yd/s 2 (plays 1 and 2), not answered 4 |
| Worst part | tackling 2 |

## Against the stage 1 gate (`CAUSAL_MAP.md`)
The gate: 5 of 6 believable, and no single part marked wrong in more than 2 of 6. **Believable passes (6 of 6).
Linebacker fill (3) and lane (3) are over.** Corners and safeties (2) are just inside. Cut timing and tackles
were not answered.

## Linebackers, traced
The note on play 2: linebackers should beat run blocks more often. **Version 1.3 caused part of this.** It halved
the chance of beating a block to keep the front out of the backfield, and the one number covers linebackers too.
On 1,000 plays (seed 99), 7% of blocked linebackers beat the block at 0.09 against 11% at 0.18 (3% against 5% by
3 s). Both are low, so putting the old number back for linebackers would not be enough on its own.

## What the grades can't say
On plays with no pick (3 to 6), the copied text does not say which back was on screen. The viewer now records it.
