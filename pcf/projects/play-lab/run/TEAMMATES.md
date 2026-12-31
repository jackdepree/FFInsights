# How far teammate running backs differ (real data, 2021-2024)

Code [`teammates24.py`](teammates24.py), output [`teammates_v24.txt`](teammates_v24.txt). Measured 2026-12-30. No 2025.

## Finding
Backs on the same team in the same season **barely differ per run**: the true spread of success rate (a gain of 4 or
more) is **1.2 points** (90% range 0 to 3.0), and of mean yards counting no more than 5 it is **0.00 yd** (0 to 0.10).

## Method
- **Runs:** as in the lab's real target (runs by RB or FB, 40 or more yards of field ahead, 5 to 9 in the box; no kneels,
  scrambles or two-point tries).
- **Who:** backs with 50 or more runs for one team in one season, on teams with two or more such backs: 81 team-seasons,
  167 back-seasons, 17,564 runs.
- **Spread:** the variance between teammates' rates, less the variance that a finite number of runs would give by luck
  (each back's own sampling variance), weighted by the number of backs less one; then the square root, floored at 0.
- **Range:** 2,000 resamples of team-seasons.

| | Seen spread | Luck alone | True spread (90%) |
|---|---|---|---|
| Success | 5.4 points | 5.2 points | 1.2 (0 to 3.0) |
| Mean yards, capped at 5 | 0.23 yd | 0.23 yd | 0.00 (0 to 0.10) |

## Noise check (300 draws each)
- **Nothing planted** (each team-season's runs dealt back to its backs at random): success spread reads 0.00 in the
  middle, 2.65 at the 95th of 100.
- **A planted 4 points** reads 3.9 (90% 2.3 to 5.1). A planted 0.25 yd reads 0.25 (0.19 to 0.31).
- So it can see a 4-point spread; it can't tell 1 point from zero.

## Where it does not reach
- Teammates share a line and a scheme but not their situations: a short-yardage back and a third-down back get
  different runs. Nothing is adjusted for that.
- Only backs trusted with 50 runs. Backs who differ a lot may not get them.
- It says nothing about reading a lane as such: every NFL back reads.
