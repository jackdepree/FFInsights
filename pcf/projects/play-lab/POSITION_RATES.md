# Does VOE favor some front positions? (2026-12-30)

**No change to VOE.** The play lab's experiment C, with every player made equal, showed VOE's run defense giving ends and tackles different values. On real players the tilt is small, and judging each man against his own position makes VOE worse.

**Seasons 2016-2024, regular season.** Odds were committed first (I1980, I1981). Code: [`position_rates.py`](position_rates.py), about 15 seconds.

| Position | Tackles for loss per 100 run snaps | Sacks and hits (weighted) per 100 pass snaps |
|---|---|---|
| Ends (DE) | 1.10 | 4.86 |
| Interior (DT, NT) | 1.00 | 3.29 |
| Outside linebackers | 1.19 | 3.95 |
| Inside linebackers | 1.01 | 1.38 |

- **I1980 failed at its size.** Ends make 10% more tackles for loss than the interior (90%: 1 to 21%), not 20% or more. Within the line, the shipped and finer run defense values correlate at 1.00.
- **I1981 failed, clearly.** Points of VOE's next-season defense score, finer groups against shipped (90%, by team):

| Judged against his own position | Change | Seasons better |
|---|---|---|
| Both jobs | -2.26 (-4.41 to -0.11) | 1 of 6 |
| Run defense only | -0.10 (-0.39 to +0.21) | 1 of 6 |
| Pass rush only | -2.04 (-4.03 to -0.13) | 1 of 6 |

- **What it says:** part of a pass rusher's value is the job he plays. Taking the position out throws away something that helps forecast the defense.
- **The case against:** the position is the roster's listing. A 3-4 outside linebacker and a 4-3 end do much the same job under two names, so the finer groups are partly wrong. A split by where he lines up might do better, and free data can't see that.
- **What it doesn't say:** for ranking ends against ends and tackles against tackles, compare within a position. The shipped values mix the man with his job.
