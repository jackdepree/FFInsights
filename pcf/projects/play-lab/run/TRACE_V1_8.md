# Why nobody catches a loose back (traced 2026-12-30, before the v1.8 rules)

1.7's rules and its gate plays (seed 8208, 3,000). Script: [`trace18.py`](trace18.py); output:
[`trace_v18.txt`](trace_v18.txt). Real numbers: `../REAL_RUNS.md` on main. Lab ends are counted as linemen (no
outside linebackers in the lab). The lab stops a run at 30 yards, so every 30+ run shows no tackler.

## Who tackles (lab / real)
| Gain | Linemen | Inside LB | Corner | Safety |
|---|---|---|---|---|
| 0 or less | 59 / 42+18 edge | 40 / 21 | 1 / 8 | 0 / 10 |
| 1-2 | 34 / 61 | 22 / 21 | 4 / 8 | **40 / 10** |
| 3-4 | 19 / 56 | 16 / 22 | 10 / 8 | **56 / 13** |
| 5-9 | 14 / 38 | 12 / 26 | 19 / 14 | **54 / 23** |
| 10-19 (37 runs) | 12 / 15 | 0 / 15 | 51 / 20 | 37 / 49 |

| Ends within 5 more | Lab | Real |
|---|---|---|
| from 5 yd | 58% | 69% |
| from 10 yd | **5%** | 55% |
| from 15 / 20 yd | 5 / 3% | 48 / 36% |

**Once past 10 the lab's back is gone.** There is no third layer.

## Why the 30+ runs (291) got away
| Cause, from the man with the best chance when the back reached 5 | Share |
|---|---|
| Nobody close enough, even running perfectly | **34%** |
| Only blocked men were close enough | **31%** |
| Got there and missed | 16% |
| Bad angle | 12% |
| Got within a yard, no try | 5% |
| Stopped chasing | 1% |
| Stuck on a body | 0% |

## The safeties are a second linebacker, not a last line
- The back reaches a safety's depth at 3.2 yd, with the safety 1.7 yd to the side, moving 3.4 yd/s.
- A safety had already missed before the back reached 5 on 58% of these runs.
- So at 5 yd only 17% of free safeties are still ahead of him.

## Blocks downfield
When the back reaches 5 on a 30+ run, 1.0 corners a play are held by receivers and 1.75 inside linebackers by
linemen. A corner or safety comes off a block at 0.09 a second, however close the back is.

## Second contact works
After a broken tackle or a missed lunge the next man gets a try 85-90% of the time, 0.4 s later (2,817 cases).
