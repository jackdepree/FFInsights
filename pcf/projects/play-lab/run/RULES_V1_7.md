# Running plays, version 1.7: rules (committed before any v1.7 gate code or run)

2026-12-30. Asked for by the strategy session: aim at real runs ([`../REAL_RUNS.md`](../REAL_RUNS.md) on main: 32,937
runs, 2021-2024). Everything in `RULES.md` and `RULES_V1_1.md` to `RULES_V1_6.md` holds unless it is changed here.
**Guess** = our number. No 2025 table is computed.

## Changes, each with its own switch
| # | Rule | Value |
|---|---|---|
| 1 | Bodies (`BODIES`): a second tight end or a fullback replaces a receiver | box of 6: 7 blockers on 35% of plays; box of 7: 7 on 75%; box of 8: 7 on 81%, 8 on 19%. Averages 6.35, 6.75, 7.19, as real |
| 1 | Who goes, and his defender | the first extra replaces the slot receiver, the second the left receiver. Eleven a side, box count unchanged: the slot defender (or left corner) lines up at (-6.5, 3.0), outside the box. **Guess** |
| 1 | Who the extra blocks | box of 6: that outside man. Box of 7: the box man left over. Box of 8: first the sixth-yard safety (he lines up right of the tight end), then the last box man (the fullback, from the backfield) |
| 2 | The man left over (`EXTRA`) is the farthest from the run | the backside end, then the box safety; the left tackle takes the backside linebacker instead. (1.6 left that linebacker) |
| 2 | He cannot commit early | a box man nobody is assigned to stands his ground until **0.25 s** after the handoff, then chases. **Guess** |
| 3 | 1.6's shading rule is **off** (`EYES = False`) | it was tuned to 1.4's cutback share, which nothing real supports |
| 5 | A missed block can be tried again (`RETRY`) | a fresh die each try, as the 1 s wait intended. Linemen, tight ends and the fullback; receivers keep the fault |

**Rule 5 is a plain bug fix**, found in the trace below: the code waited a second to try again but reused the same
die, so no retry could ever succeed.

## Climb trace (before these rules; 1,000 plays, seed 8207, 1.6 without shading)
| What happens to a double-team helper's linebacker | Share |
|---|---|
| Got hold | 50% |
| Never got within 1.1 yd, though the linebacker was still in front when he left | 29% |
| Got there and missed, and could never try again (**the bug**) | 18% |
| Other | 3% |

The 29% is left alone: the blocker aims 0.2 s ahead of the man instead of cutting him off. That is a design weakness,
not a plain bug.

## Overall numbers (change 4)
Boxes of 6, 7 and 8 are weighted **45%, 40%, 15%**. The run is 3,000 plays, 1,000 per box, so each box is as sharp as
the others; overall figures are weighted. Each box is also reported alone.

## Gate: one run, **seed 8208**, no fix
Lab yards are rounded to whole yards first, as real runs are recorded.

| Line | Real | Pass |
|---|---|---|
| G1, G2, G5, G6, G8, G9 (movement, as before; G3 is not a test) | | as before |
| Stuffed (0 or less), box of 6 / 7 / 8 | 14.5% / 16.7% / 20.0% | within 5 points |
| Median, box of 6 / 7 / 8 | 4 / 3 / 3 | within 1 yd |
| Overall 5+ yards | 37% | within 6 points |
| Overall 10+ yards | 11.5% | within 4 points |
| Overall 30+ yards (replaces G10) | 1.2% | 3% or less |

15 lines. **These were aimed at, so passing them is not proof the lab is right.**

## Then: each switch off, one at a time
Same 3,000 plays, same luck: rules 1, 2 and 5 off, and the shading of rule 3 back on. All four off is version 1.6.
Also reported: cutback share (no aim), the CEO's-runs lines, and who makes the first hit.

## Page
Six plays, **seed 8308**, none picked, the same buttons.

## Bets
| Bet | Odds | Middle (80% range) |
|---|---|---|
| Lines passed, of 15 | | 8 (7 to 10) |
| I1848: stuffed within 5 points in all three boxes | 30% | box of 7: 18% (13% to 25%) |
| I1849: median within 1 yd in all three boxes | 15% | box of 6: 2.5 yd (1.5 to 3.5) |
| I1850: 30+ runs 3% or less | 5% | 7% (5% to 10%) |
| I1851: rule 2 off raises stuffed runs in boxes of 7 and 8 by 5 points or more | 35% | +3 points (-1 to +9) |
| I1852: rule 5 raises the share of climbers who get hold by 8 points or more | 80% | +11 points (7 to 15) |
