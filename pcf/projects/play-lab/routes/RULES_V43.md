# Version 4.3: the faults the CEO saw

**Written 2026-12-30, before any 4.3 code.** The strategy chat's go-ahead, not the CEO's, on the faults in [`CEO_PLAYS_V42.md`](CEO_PLAYS_V42.md). Figures marked *hand* are Claude's judgments and are not tuned to catch rates. 4.3 is 4.2 plus four switches; with them off, 4, 4.1 and 4.2 replay (tested).

## The two complaints not traced before, checked now
| Complaint | Found |
|---|---|
| Coverage too loose | **Real.** In zone (play 4) the flat defender takes the inside man near his spot and leaves the outside hitch 6 to 9 yd open. In man (play 1) the slot corner trails the out by 3 yd and then jogs after the throw (5 yd at the catch). **4.3 fixes only the jog**; the flat rule is not changed |
| Late throw, play 6 | **Not explained.** It left at 1.8 s for a spot 34 yd downfield and sailed past the receiver. Nothing else looks wrong in the data |

## The switches
| Switch | Rule |
|---|---|
| `mirror` | The man on the back lines up over him and follows him after an ordinary reaction delay (the lab's 0.23 s). No inside shade, no backpedal. He never moves sideways against the way the back is going |
| `rally` | Once a defender sees the throw, he runs at full speed at the ball, braking only to stop on it. In man, any defender who can get there goes, not only the man on the target |
| `cut` | A defender changing direction hard must slow first, to the speed a receiver keeps at that angle in our route table: 70% of top speed at 45 degrees, 47% at 90, 20% at 180 (*hand*, read off the table) |
| `qb` | **Open** means no defender can get to the ball's path (where it is low enough to reach) before it gets there, counting a reaction and half of top speed (*hand*). **No throw before the route's break.** Between two open men: **the first in his order, unless another is more than 5 yd more open** (*hand*). **That choice is Claude's placeholder until the CEO answers;** it is one function, `choose`, easy to swap. With nobody open at his clock he throws it away |

**Fits, before any catch rate:** how much clearance he wants per yard of depth, to the 2021-2024 depth mix as in 4.2 (it may be negative); then the pass spread once; then the clearance again.

## Bars, reported but not blocking
The four from 4.2 on a fresh seed. **The aim is the CEO calling 5 of 6 believable.** The page replays plays 2, 3, 5 and 6 on the same luck and adds two, with no more than two quick outs.

## Bets
| Idea | Claim | Odds |
|---|---|---|
| I1970 | The CEO calls 5 of the 6 new plays believable | 12% |
| I1971 | All four bars met on the fresh seed | 3% |
| I1972 | `rally` alone lowers all-throws catch by 5 points or more | 50% |
| I1973 | `cut` alone raises the man catch rate by 2 points or more | 55% |
| I1974 | With `qb`, the median throw is 2.0 s or later | 50% |
| I1975 | With `qb`, 20+ yard throws land within 5 points of real | 55% |
| I1976 | At least 12 of 16 cells within 8 points | 5% |

## Amendment: `qb`, second try (written after the first try's scores, before the second's code)
**The first try failed** ([`run_v43_try1.txt`](run_v43_try1.txt), [`need_v43_try1.txt`](need_v43_try1.txt)). The path test included the catch point and **replaced** the room test. In zone, 10 to 15 yd routes came out clear 11% of the time, the back's swing took 31% of targets (real 4.9%) and 10 to 20 yd throws all but vanished (2% against 23%).

**Now:** open means 4.2's room test (2.0 yd plus a fitted amount per yard of depth) **and** nobody can get to the ball's path **before the catch point** (25%, 50% and 75% of the way, where it is low enough to reach). "Far more open" compares room. The break rule and the choice placeholder are unchanged.

This is the second and last round on this step. If it does not move the route mix, it is reported, not tuned.

## The path test is stopped (written after the second try's scores, before the next code)
The second try ([`run_v43_try2.txt`](run_v43_try2.txt)) did not move the route mix: swing 33% of targets (real 4.9%), 10 to 20 yd 5% of throws (real 23%), and the fit ran to the edge of its range. **Two rounds, so the step stops here.** `qb` stays in the code, off.

**The page's quarterback is `pick`:** 4.2's idea of open (room), plus the two parts that never depended on the path test: no throw before the break, and the first in his order unless another is more than 5 yd more open (still the placeholder). So **4.3 = 4.2 + `mirror`, `rally`, `cut`, `pick`**. The risky-slant complaint (play 5) is therefore only partly answered. Depth and spread are refitted the same way, once.
