# Running plays, version 1.5: rules (committed before any v1.5 code or run)

2026-12-30. Asked for by the strategy session: a faster handoff, linebackers who fill sooner and linebackers who beat
more blocks. Everything in `RULES.md` and `RULES_V1_1.md` to `RULES_V1_4.md` holds unless it is changed here.
**Guess** = our number.

## The CEO's 18 timed runs (used for rough sizes only, not fitted)
One back (Jalen Wright), one game (2025 Week 14, Miami at the New York Jets), times by eye. The strategy session
opened this one game for building (branch `claude/run-times-e77644`, `run_times/`); no other 2025 data was read.

| | The CEO's runs |
|---|---|
| Snap to handoff | mean 0.87 s, median 0.81 (0.54 to 1.27) |
| Snap to the line | median 2.05 s, mean 2.00 (15 runs; not the wide run, the toss or the run that never crossed) |
| First hit | median 1 yd past the line, mean 1.9; at or behind it on 5 of 17 |

**Who made the first hit, read from the spoken notes** (my reading):
| Second-level defender (linebacker, corner or safety) | Runs | Count |
|---|---|---|
| Got past a blocker | 4, 8, 11 (a receiver's block), 12 (the pulling guard's) | **4** |
| Was never blocked | 7, 15, 18 | **3** |
| Was still being blocked | 6 | 1 |
| The notes do not say, a lineman, or no one | the other 10 | |

## Changes, each with its own switch
| # | Rule | Value | Mark |
|---|---|---|---|
| 1 | Handoff (`T_HANDOFF`) | **0.85 s**, was 1.2 | the CEO's runs |
| 1 | What moves with it | the back lines up 7 yd deep, was 8; the quarterback goes back to meet him; the back's latest plant is 2.55 s, was 2.9; the page takes the handoff time from the data | Guess |
| 2 | Press speed (`PRESS`) | **5.5 yd/s** only. A working choice: the CEO picked it both times they picked, four plays unanswered | CEO |
| 3 | Linebackers step downhill (`EARLY`) | from about 0.25 s (their read minus 0.2 s), the linemen's first move: 3 yd/s downhill, sideways with the linemen, to no closer than y = 1.5, until the handoff, and after it while they cannot see the back. Then as before | asked; numbers are a guess |
| 4 | Linebackers beating a block (`LB_BEAT`) | **0.35 a second** for an even block, their own number; linemen and others stay 0.09. The 0.8 s floor stays | **Guess** |

Left alone: corners, receivers, lane choice, safeties, tackles.

**G3 will now pass by construction.** It asks when linebackers first move downhill faster than 2 yd/s, and rule 3
makes them do that early. It is no longer a test of anything; its range is kept as asked.

## Gate: the same eight lines, one run, 1,000 plays, **seed 8206**, no fix
Reported beside it, not gated, next to the CEO's runs: handoff, time to the line, first-hit depth, hits at or behind
the line, and who made the first hit (got past a block, never blocked). A "hit" in the lab is the first tackle try
or lunge.

## Then: 3 and 4 off, one at a time
Same 1,000 plays, same luck as the gate. Report stuffed, runs of 30+ and median yards for: all on, rule 3 off, rule
4 off.

## Page
Six plays, **seed 8306**, none picked, one back, no A or B, the same buttons.

## Bets
| Bet | Odds | Middle (80% range) |
|---|---|---|
| I1840: v1.5 passes all eight lines | 8% | 7 of 8 (6 to 7) |
| I1841: median time to the line within 0.25 s of 2.05 | 75% | 2.0 s (1.85 to 2.2) |
| I1842: turning rule 3 off adds 2 points or more of 30+ runs | 40% | +1 point (-1 to +5) |
| I1843: turning rule 4 off lowers stuffed runs by 2 points or more | 25% | -1 point (-3 to 0) |
| 30+ runs at most 5% | 15% | 10% (7% to 14%) |

## Fixed before the gate
The quarterback starts 3 yd deep, not 1.5: from 1.5 he was still 1.6 yd from the back at the handoff.
