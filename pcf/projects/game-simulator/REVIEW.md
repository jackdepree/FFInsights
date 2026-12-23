# Review of the first simulator (the strategy chat, 2026-12-23)

Reviews `EXPLORATION.md` on branch `claude/game-simulator-1c3e37` (c9b50f33, not merged). The real scores and margins were recomputed from the final scores and match. The script is [`explore/review.py`](explore/review.py).

## The checks were too easy, and that was my plan's mistake
`PLAN.md` let the simulator be as far from real as one season is from another. But it was judged on six seasons together, where luck is much smaller. So "inside the mark" hid clear misses. **Sharper yardstick:** how much the real 2019-2024 numbers (1,599 games) would move by luck alone. A gap of more than about 3 of those is a miss. This yardstick was chosen after seeing the results, so the next round must use it from the start.

| Check | Sharper verdict | Real | No teams (A) | Two teams (B) |
|---|---|---|---|---|
| Comebacks | **looks real** (all 10 numbers within about 2) | from 10+ down at the half: 9.6% | 9.1% | 8.1% |
| Scores | A close, B misses | margin 11.2; by 3 or 7: 22.0%; 17+: 25.8% | 11.4; 17.9%; 25.5% | 12.4; 16.7%; 29.6% |
| Drives | misses | punts 35.8%; plays a drive 5.8; drives a game 21.8 | 38.1%; 5.6; 22.7 | 38.1%; 5.6; 22.8 |
| Big plays and turnovers | misses | turnovers a side 1.31; no big play 2.9% | 1.39; 1.6% | 1.39; 1.8% |
| Late game | misses (it "passed" before) | leader's seconds a play 27.9 | 26.2 | 26.4 |

A likely part of the drive misses: plays come from the six seasons before, when teams punted more and went for it less. Not tested.

## H324 (a blowout is one team being better that day)
The session's **failed** stands, and a separate check agrees. After the expected gap, does a team that beats expectations in the first half keep doing so in the second (2012-2024)?

| | First half to second half |
|---|---|
| Real games | **-0.12** (-0.16 to -0.09) |
| Fake games with no good or bad days | +0.01 |

Real teams give a little back. That is the opposite of a day that lasts. **What it can't rule out:** a real good day hidden by leaders easing off and trailing teams pressing.

## What the next round needs (Claude's view, not agreed)
1. The sharper yardstick, measure by measure.
2. Late plays drawn by the exact clock.
3. A softer team tilt, and each team's offense and defense apart: real games vary more in total points (13.8 against 12.9).
4. More weight on recent seasons.
5. Games that pull back together after halftime.
