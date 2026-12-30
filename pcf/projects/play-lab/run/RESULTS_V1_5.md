# Running plays, version 1.5: results (2026-12-30)

Rules: [`RULES_V1_5.md`](RULES_V1_5.md), committed before any code; code committed before the gate. The gate ran
once, with no fix after it. Full output: [`gate_v15.txt`](gate_v15.txt). Page for review: `viewer_run_v15.html`.
Positions: `positions_v15.txt`. One back, 5.5 yd/s (a working choice).

## Gate: 6 of 8
| Line | Range | 1.5 | 1.4 (5.5) |
|---|---|---|---|
| G1 linemen depth at 1.0 s (yd) | -0.2 to 1.5 | 0.43 pass | 0.45 |
| G2 linemen depth at 2.0 s (yd) | 0.5 to 3.5 | 1.08 pass | 1.41 |
| G3 linebacker starts to fill (s) | 0.35 to 0.9 | 0.55 pass (by construction) | 2.00 fail |
| G5 man-steps over top speed | 0 | 0 pass | 0 |
| G6 plays with a jammed free defender | to 5% | 0.3% pass | 0.4% |
| G8 front-side lineman moved back (yd) | 1.0 to 3.0 | 1.64 pass | 1.87 |
| G9 climber meets linebacker, depth (yd) | 3.0 to 5.0 | 1.78 **fail** | 2.75 fail |
| G10 runs of 30 yards or more | to 5% | 8.8% **fail** | 11.2% fail |

## Beside the CEO's 18 runs (reported, not gated, not fitted)
| | Lab | CEO |
|---|---|---|
| Snap to handoff | 0.85 s | 0.87 (median 0.81) |
| Snap to the line, median | 2.15 s | 2.05 |
| First hit, median | -0.25 yd | 1.0 |
| First hit, mean | 0.21 yd | 1.9 |
| First hit at or behind the line | 59% | 29% (5 of 17) |
| First hit by a second-level man who beat a block | **1%** | 24% (4 of 17) |
| First hit by a second-level man never blocked | **71%** | 18% (3 of 17) |

The times now match. **Who makes the first hit does not.**

> **Correction (2026-12-30, version 1.6).** The claim below that climbing linemen leave at 1.4 s is wrong: they left
> at a median 0.95 s. See [`RESULTS_V1_6.md`](RESULTS_V1_6.md).

**Why (traced after the gate, nothing changed).** A linebacker is got hold of on only 41% of his chances. Climbing
linemen still leave their double team at 1.4 s, a time I did not move when the handoff moved up, and linebackers now
step down before they arrive. Some are free by design: with seven or eight in the box nobody is assigned to one or
two. Of first hits by a never-blocked second-level man, only 20% had someone assigned to him. Most first hits are the
left linebacker (37%), the deep safety (20%) and the right end (20%).

## Which change did what (same 1,000 plays, same luck)
| | Stuffed | 30+ | Median yd | Mean yd |
|---|---|---|---|---|
| All on | 21.2% | 8.8% | 2.00 | 4.40 |
| Rule 3 off (linebackers wait) | 15.6% | 9.4% | 2.49 | 5.02 |
| Rule 4 off (linebackers beat blocks as linemen do) | 21.1% | 9.1% | 1.99 | 4.50 |

- **Rule 3:** early linebackers add 5.6 points of stuffed runs (95%: 2.8 to 8.4). The effect on 30+ runs is not
  clear (0.6 points, -1.7 to 2.9).
- **Rule 4 does almost nothing.** Stuffed moves 0.1 points and 30+ 0.3. Linebackers are rarely blocked long enough
  to beat one, so the number I chose hardly matters yet.
- Long runs fell from 11.2% to 8.8% since version 1.4. Neither switch explains it; the handoff and the start depths
  were not switched off.

## What else looks wrong
- **On zone the back now almost never cuts back:** front side 82%, cut back 2% (version 1.4: 37% and 38%). Judge
  lanes with that in mind. I have not traced it.

## Bets
| Bet | Odds | Result |
|---|---|---|
| I1840: passes all eight lines | 8% | No. 6 of 8 (middle 7) |
| I1841: time to the line within 0.25 s of 2.05 | 75% | Yes: 2.15 |
| I1842: rule 3 off adds 2 points or more of 30+ runs | 40% | No: +0.6 |
| I1843: rule 4 off lowers stuffed by 2 points or more | 25% | No: -0.1 |
| 30+ runs at most 5% | 15% | No: 8.8% |

## The case against
The handoff matches the CEO's runs because it was set to them, and the time to the line follows. Neither is evidence
the lab is right. The first-hit numbers, which nothing was set to, are far off.
