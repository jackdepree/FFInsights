# Running plays, version 2.0: rules (committed before any v2.0 code or run)

2026-12-30. Asked for by the strategy session, from decision 0164 on main: the lab plays the first 5 yards, then
finishes the run from real data. The CEO can veto it, so it is a switch. Everything in `RULES.md` to `RULES_V1_9.md`
holds unless changed here.

## Changes
| # | Rule | Value |
|---|---|---|
| 1 | **Handover** (`REAL_FINISH`) | when the back's body reaches **5 yards** past the line, before any tackle in that step, the play stops. His gain is drawn from real runs of 5 or more yards. One die per play, its own stream, so the same luck stays the same luck |
| 2 | Settings | last man (`LAST_MAN`) off, far corner (`FAR_CUT`) off, come off the block (`COME_OFF`) on, **1.8's 10-yard safety (`LAST_LINE`) back on** |

No other rule changes. A tackle before 5 yards that falls forward past 5 stays a tackle.

**The table:** [`real_gains.csv`](real_gains.csv), counts by gain, made by [`make_gains.py`](make_gains.py):
2021-2024, `REAL_RUNS.md`'s filter, 12,199 runs of 5+. The script matches 32,955 runs against that file's 32,937;
the shares agree to the digit shown. 2025 is not read. The draw ignores box, run type, the back and the defenders.

## Gate: one run, **seed 8211**, no fix. 17 lines
| Lines | Pass |
|---|---|
| G1, G2, G5, G6, G8, G9 | as before |
| Stuffed and median by box (6 lines) | as before |
| 5+ yards | 31 to 43% (real 37) |
| Tackler on gains of 4 yards or less: linemen with edge / inside LB / corner / safety | each within 10 points of **58.9 / 21.4 / 8.0 / 11.1%** (the first three rows of the tackler table, weighted by their runs: 5,370, 7,720, 7,812) |

**Dropped:** 10+, 30+ and "down within 5 more". The answer is now put in, so they test nothing.

## Then: trace, no fix
The line furthest off, as the miss divided by half the width of its range, with the one or two likeliest causes in the
first 5 yards. And whether G9's 3 to 5 yard range still makes sense with linebackers starting downhill early.

## Page
Six plays, **seed 8311**, none picked. A handed-over run stops at 5 yards; its caption gives the drawn gain and says
it was drawn. The page asks the CEO to judge only up to there.

## Bets
(The idea ids set aside for this lab are used up, so these have none.)
| Bet | Odds | Middle (80% range) |
|---|---|---|
| Lines passed, of 17 | | 12 (10 to 13) |
| Stuffed, box of 7 and box of 8, both pass | 10% | 10.5% and 13% |
| Median, box of 6, passes (3 to 5) | 15% | 6 yd (5 to 7) |
| 5+ passes | 70% | 39% (34 to 44) |
| All four tackler lines pass | 40% | linemen 67, LB 24, corner 6, safety 3% |
