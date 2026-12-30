# Running plays, version 1.7: results (2026-12-30)

Rules: [`RULES_V1_7.md`](RULES_V1_7.md), committed before the gate code; code committed before the gate. The gate
ran once, with no fix after it. Full output: [`gate_v17.txt`](gate_v17.txt). Page: `viewer_run_v17.html`. Positions:
`positions_v17.txt`. Real numbers: `../REAL_RUNS.md` on main (2021-2024). No 2025 table was computed.

## Gate: 10 of 15
| Line | Real | Lab | |
|---|---|---|---|
| G1, G2, G5, G6, G8 (movement) | | | 5 pass |
| G9 climber meets linebacker, depth | 3 to 5 yd | 2.0 | **fail** |
| Stuffed, box of 6 | 14.5% | 10.5% | pass |
| Stuffed, box of 7 | 16.7% | 11.0% | **fail** |
| Stuffed, box of 8 | 20.0% | 11.8% | **fail** |
| Median, box of 6 / 7 / 8 | 4 / 3 / 3 yd | 3 / 3 / 3 | 3 pass |
| 5+ yards, overall | 37% | 26.9% | **fail** |
| 10+ yards, overall | 11.5% | 11.4% | pass |
| 30+ yards, overall | 1.2% | 9.8% | **fail** |

**These lines were aimed at, so passing them is not proof the lab is right.** The 10+ and median passes in
particular hide a wrong shape.

## What the failures say
- **The lab has too few middle gains and far too many long ones.** Of runs that gain 5 or more, 36% go 30 or more.
  In real football it is 3.2%. Between 5 and 29 yards the lab has 17% of runs; real runs have 36%. Past the line,
  the back is either tackled at once or gone.
- **The box barely matters.** Stuffed runs go 10.5%, 11.0%, 11.8% from six to eight men; real runs go 14.5%, 16.7%,
  20.0%.

## Which change did what (same 3,000 plays, same luck)
| | Stuffed 6 / 7 / 8 | 5+ | 30+ | Climbers who get hold |
|---|---|---|---|---|
| All on | 10.5 / 11.0 / 11.8% | 26.9% | 9.8% | 65% |
| 1 off: bodies | 10.4 / 13.6 / 13.4% | 22.7% | 7.6% | 64% |
| 2 off: the extra man | 10.5 / 29.7 / 27.0% | 22.7% | 9.7% | 54% |
| 3 off: shading back on | 11.7 / 15.9 / 19.8% | 24.0% | 7.1% | 60% |
| 4 off: no retry | 10.5 / 11.1 / 11.9% | 26.3% | 9.3% | 58% |
| All off (1.6) | 11.8 / 44.8 / 46.7% | 19.6% | 9.2% | 45% |

- **Rule 2 is the big lever on stuffed runs:** without it, boxes of 7 and 8 gain 17 points (95%: 15 to 19). Its
  0.25 s wait is my guess, so the stuffed rate rests largely on a guess.
- **Rule 1** lowers stuffed runs in heavy boxes by about 2 points and adds 2.7 points of 30+ runs.
- **Rule 3:** with shading back on, stuffed runs would be nearer real (boxes of 7 and 8 up 6.5 points) and 30+ lower
  (7.1%). It was switched off because what it was tuned to had no support, and that has not changed. These are now
  real numbers, so it could be judged against them later; I did not.
- **Rule 4** (the bug fix) raises climbers who get hold from 58% to 65%, and adds 0.6 points of 30+ runs.

## Also reported
- **Cutback share** (no aim): zone 1%, gap 23%. On zone the back crosses the front side 77% of the time.
- **Beside the CEO's runs:** first hit median 1.1 yd (CEO 1.0); at or behind the line 22% (33%, now too low); first
  hit by a linebacker or back nobody got hold of 53% (16%). In the box of six that is mostly a deep safety, whom no
  one is ever assigned to.

## Climb trace
29% of climbing linemen never get within reach, because they trail the linebacker and do not cut them off (left
alone). 18% got there, missed and could never try again (a bug, fixed by rule 4). Figures from before this version.

## Bets
| Bet | Odds | Result |
|---|---|---|
| Lines passed | middle 8 (7 to 10) | 10 |
| I1848: stuffed within 5 points in all three boxes | 30% | No: 7 and 8 too low |
| I1849: median within 1 yd in all three boxes | 15% | Yes: 3, 3, 3 |
| I1850: 30+ runs 3% or less | 5% | No: 9.8% |
| I1851: rule 2 off adds 5 points or more of stuffed runs in 7 and 8 | 35% | Yes: +17 |
| I1852: rule 4 raises climbers who get hold by 8 points or more | 80% | No: +6.7 |

## The case against
The medians pass while the shape under them is wrong, so a gate on medians and two tails can be satisfied by a lab
that does not play like football. The stuffed rates hang on one guessed number.
