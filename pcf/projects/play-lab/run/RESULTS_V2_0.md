# Running plays, version 2.0: results (2026-12-30)

Rules: [`RULES_V2_0.md`](RULES_V2_0.md), committed before the code; code committed before the gate. The gate ran
once, seed 8211, no fix. Output: [`gate_v20.txt`](gate_v20.txt). Trace: [`trace20.py`](trace20.py),
[`trace_v20.txt`](trace_v20.txt). Page: `viewer_run_v20.html`. **222 plays a second** on 4 processes.

## Gate: 14 of 17
| Line | Real | Lab | |
|---|---|---|---|
| G1, G2, G5, G6, G8 (movement) | | | 5 pass |
| G9 climber meets linebacker, depth | (3 to 5 yd, judgment) | 2.0 | **fail** |
| Stuffed, box of 6 / 7 / 8 | 14.5 / 16.7 / 20.0% | 9.8 / 10.4 / 12.9% | pass / **fail** / **fail** |
| Median, box of 6 / 7 / 8 | 4 / 3 / 3 yd | 5 / 3 / 2 | 3 pass |
| 5+ yards | 37% | 42.9% | pass, by 0.1 |
| Tackler on 4 yd or less: linemen | 58.9% | 64.9% | pass |
| inside linebackers | 21.4% | 28.1% | pass |
| corners | 8.0% | 5.3% | pass |
| safeties | 11.1% | 1.7% | pass, by 0.6 |

**10+, 30+ and "down within 5 more" are dropped:** the answer past 5 yards is put in from real runs, so they would
test nothing. (The overall 10+ of 10.1% and 30+ of 1.2% are the table showing through.) The box-of-6 pass at 9.8%,
the 5+ pass and the safety pass are all within a hair of the line.

## Furthest off: G9 (0.96 of half its range), then stuffed against a box of 8 (0.42)
- **G9 is mostly the early downhill rule.** With linebackers holding until they read it, climbers meet them at a
  median 3.0 yd (46% inside 3 to 5) against 2.0 (2% inside) with it on. A linebacker lined up 4.5 yd deep who steps
  down from the first move cannot be met 3 to 5 yd deep by a climber who arrives at 1.4 s. **The range no longer
  makes sense** beside that rule. It was judgment, and free data cannot measure it. I would stop counting it as a
  test; that is your call, and it is left in the gate.
- **Stuffed, box of 8 (12.9% against 20%), two likely causes:**
  1. A back hit at or behind the line often gets out of it: he is first hit there on 19% of plays, and only 47% of
     those end at 0 or less.
  2. A tackle carries him forward about 0.4 yd, so 28% of tackles made with his body at or behind the line are
     recorded as a gain.

  Not tested: whether too few defenders get there early (19% in a box of 8 against 28% in a box of 6, which is
  backwards).

## Bets
| Bet | Odds | Result |
|---|---|---|
| Lines passed, of 17 | 12 (10 to 13) | 14, above the range |
| Stuffed 7 and 8 both pass | 10% | No: 10.4, 12.9 |
| Median box of 6 passes | 15% | Yes: 5, at the edge |
| 5+ passes | 70% | Yes: 42.9% |
| All four tackler lines pass | 40% | Yes |

## What to look at on the page
Play 5 (box of 7) takes 4.25 s to gain 5 yards, with seven blocks beaten and three lunges missed. It looks like the
kind of play a viewer would question. Known faults still in: linebackers met shallow (G9), almost no cutbacks on
zone (1%), and safeties who make hardly any tackles near the line.

## The case against
The draw ignores the box and where the defenders are, so the 5+ line now tests only how often the back reaches 5,
and the median in a box of 6 rests partly on the table.
