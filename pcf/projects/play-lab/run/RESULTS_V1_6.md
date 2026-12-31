# Running plays, version 1.6: results (2026-12-30)

Rules: [`RULES_V1_6.md`](RULES_V1_6.md), committed before the gate code; code committed before the gate. The gate
ran once, with no fix after it. Full output: [`gate_v16.txt`](gate_v16.txt). Cutback trace:
[`TRACE_V1_6.md`](TRACE_V1_6.md). Page: `viewer_run_v16.html`. Positions: `positions_v16.txt`.

## The target was missed, and moved the wrong way
| | CEO | 1.5 | 1.6 | Clearly closer was |
|---|---|---|---|---|
| First hit at or behind the line | 33% | 59% | **68%** | 46% or less: **no** |
| First hit by a linebacker or back nobody got hold of | 16% | 71% | **78%** | 43% or less: **no** |
| First hit, median yd | 1.0 | -0.25 | -0.76 | |
| Snap to line, median s | 2.04 | 2.15 | 2.20 | |

## Who makes the first hit
| Kind | All first hits | Ours to fix? |
|---|---|---|
| Extra box man | **55%** (boxes of 7 and 8: 82%) | No |
| Unassigned safety or corner (box of 6) | 16% | No |
| Missed or late blocker | **8%** | Yes |
| Beat a block | 7% | No |
| Still blocked | 15% | No |

- **The part that is our fault is already small.** In the CEO's runs I read 2 of 19 as a missed or late blocker (11%:
  runs 7 and 15) and 1 as a man left on purpose (run 18).
- **The extra man is the gap.** With seven or eight in the box it is almost always the left linebacker, about 1.4 yd
  behind the line. With six, where nobody is extra, the lab is close: 36% at or behind, median 0.8 yd (a look after
  the gate, not a test).
- So the target and "keep the extra man" cannot both hold as the lab stands. Real offenses do something about him
  (the quarterback's keep, play-action, a different count). Ours has no tool for it.

## Gate: 5 of 7 (G3 is no longer a test)
| Line | Range | 1.6 |
|---|---|---|
| G1 linemen depth at 1.0 s (yd) | -0.2 to 1.5 | 0.47 pass |
| G2 linemen depth at 2.0 s (yd) | 0.5 to 3.5 | 1.13 pass |
| G3 linebacker starts to fill (s) | not a test | 0.60 |
| G5 man-steps over top speed | 0 | 0 pass |
| G6 plays with a jammed free defender | to 5% | 0.2% pass |
| G8 front-side lineman moved back (yd) | 1.0 to 3.0 | 1.69 pass |
| G9 climber meets linebacker, depth (yd) | 3.0 to 5.0 | 1.90 **fail** |
| G10 runs of 30 yards or more | to 5% | 9.9% **fail** |

## Which change did what (same 1,000 plays, same luck)
| | Stuffed | 30+ | Median yd | Zone cutback | At or behind | Never got hold |
|---|---|---|---|---|---|---|
| All on | 33.6% | 9.9% | 1.73 | 39% | 68% | 78% |
| Rule 1 off (no eyes) | 20.2% | 7.6% | 1.96 | 1% | 60% | 72% |
| Rule 2 off (old climb) | 34.0% | 9.9% | 1.71 | 37% | 68% | 78% |
| Both off (1.5) | 22.6% | 7.3% | 1.90 | 1% | 61% | 71% |

- **Rule 1** brings the zone cutback back (1% to 39%) but adds 13.4 points of stuffed runs (95%: 10.1 to 16.7) and
  about 2 points of 30+ runs (0.0 to 4.6).
- **Rule 2 does nothing**, and its premise was wrong, which was my error. I wrote in 1.5 that climbing linemen still
  left the double team at 1.4 s. They did not: under the old rule they left at a median 0.95 s. The new rule leaves
  at 1.05 s.
- **The climb's real fault is reaching, not leaving.** A climber gets hold of his linebacker 47% of the time, at
  1.5 s. I have not traced why.

## Bets
| Bet | Odds | Result |
|---|---|---|
| I1844: at or behind the line 46% or less | 30% | No: 68% |
| I1845: never got hold 43% or less | 20% | No: 78% |
| I1846: zone cutback 20% or more | 85% | Yes: 39% |
| I1847: passes all seven lines | 5% | No: 5 of 7 |
| 30+ runs at most 5% | 10% | No: 9.9% |

## The case against
The cutback came back because I picked a rule by trying variants until the share returned to 1.4's. 1.4's share was
never checked against anything real. It may be the wrong number to return to, and the rule that returns it costs a
third of runs stuffed.
