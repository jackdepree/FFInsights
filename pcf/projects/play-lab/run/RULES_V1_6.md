# Running plays, version 1.6: rules (committed before any v1.6 gate code or run)

2026-12-30. Asked for by the strategy session: blockers get to linebackers. Everything in `RULES.md` and
`RULES_V1_1.md` to `RULES_V1_5.md` holds unless it is changed here. **Guess** = our number.
The cutback trace behind change 1 is in [`TRACE_V1_6.md`](TRACE_V1_6.md).

## Changes, each with its own switch
| # | Rule | Value | Mark |
|---|---|---|---|
| 1 | Linebackers read the back during the early step (`EYES`) | before the handoff, one who can see him moves sideways toward where he is heading (his x + 0.4 s of his speed + 0.6 of the linemen's), at up to 4 yd/s. Downhill speed unchanged. One who cannot see him copies the linemen, as in 1.5 | from the trace; 4 yd/s is a **guess** |
| 2 | Climb timing (`CLIMB`): the double-team helper leaves | once he has shoved the lineman for **0.3 s** and has a partner, when his linebacker is within **2.5 yd** of him or has come down to within **1 yd** of his depth; in any case at **1.0 s** (was 1.4) | **guesses** |

Left alone: linebacker block-beating, corners, receivers, safeties, the free-blocker rule.
The back starting 7 yd and the quarterback 3 yd stay (accepted).

## Gate: seven lines, one run, 1,000 plays, **seed 8207**, no fix
G1, G2, G5, G6, G8, G9, G10 as before. **G3 is reported as "not a test"**: the early step makes it pass.

## The real target: the CEO's runs (24 timed, updated sheet 206797f9)
Rows 3, 11, 21, 24 left out (wide runs and pitches); row 22's first-hit depth and hitter left out (his own lineman).

| | CEO | Lab 1.5 (seed 8206) | **Clearly closer** (the gap at least halved) |
|---|---|---|---|
| First hit at or behind the line | 33% (6 of 18) | 59% | **46% or less** |
| First hit by a linebacker or defensive back nobody got hold of | 16% (3 of 19) | 71% | **43% or less** |

The strategy session's note says 29%; that was the old 17-run sheet. With 20 runs it is 33%.
Also reported: handoff (CEO mean 0.86), time to the line (median 2.04), first-hit median (1.0 yd) and mean (1.75).

## Who makes the first hit (reported)
| Kind | Meaning | Ours to fix? |
|---|---|---|
| Extra box man | nobody is assigned to him at the snap, and nobody got hold of him | No: real football |
| Unassigned safety or corner | the same, deep or outside | No |
| **Missed or late** | a blocker was assigned and had not got hold, or lost him without the defender winning | **Yes** |
| Beat a block | he got off it | No |
| Still blocked | reached out from a block | No |

## Then: 1 and 2 off, one at a time
Same 1,000 plays, same luck. Report stuffed, 30+, median yards, zone cutback share and the two target lines for: all
on, rule 1 off, rule 2 off, both off (which is version 1.5).

## Page
Six plays, **seed 8307**, none picked, the same buttons.

## Bets
| Bet | Odds | Middle (80% range) |
|---|---|---|
| I1844: first hits at or behind the line are clearly closer (46% or less) | 30% | 51% (43 to 58) |
| I1845: never-got-hold first hits are clearly closer (43% or less) | 20% | 55% (42 to 66) |
| I1846: zone cutback 20% or more in the gate run | 85% | 32% (24 to 40) |
| I1847: passes all seven lines | 5% | 5 of 7 (5 to 6) |
| 30+ runs at most 5% | 10% | 9% (7% to 12%) |

## Added before the gate
Rule 1's sideways speed is 2 yd/s for each yard he is off the spot, up to 4, as in the trace.
