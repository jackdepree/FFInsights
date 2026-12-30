# The blitz fix: stopped at its first gate

**Date:** 2026-12-29 · **Rules, locked before the run:** [`RULES_BLITZ.md`](RULES_BLITZ.md) · **Code:** `lane.py`, `sim4.py`, `why.py` · An exploration: no package code.

> **Correction (2026-12-30).** `explore/sim3.py` and `sim4.py` never mark a rusher with no blocker as free, so he cannot sack, blockers do not go after him, and the quarterback and he are kept apart until there is pressure. Pocket sack rates from 1.2 on, including any behind this page, are too low. The arrival times here are distances, not sacks, but the unblocked linebacker they time is exactly the man affected: with the fix blockers would chase him, so **3.05 s and "bodies, not distance" could change**. Not re-run. See [`pocket_shape/RULES_SHAPE8.md`](../pocket_shape/RULES_SHAPE8.md).

## In short
- **The lane rule is not enough.** A free linebacker's median time to the quarterback went from 4.60 s to **3.05 s**. The locked line was under 2.5 s, so this stops here.
- **Nothing was re-tuned and nothing was forecast.** Four-man numbers, five and six rushers and sack yards were not run with the new rule. The lane widths were not changed.
- **The cause found in step 1 stands:** bodies, not distance.

## The table again, with the lane rule
One linebacker left unblocked in every play of a five-man rush, throw held back, 1,000 plays at each of 18 fitting 1.2 settings ([`why_lane.txt`](why_lane.txt)).

| Start | Median arrival: before / with the rule | Under 2.5 s with it | Not there by 8 s |
|---|---|---|---|
| **Version 1.2's (the gate)** | 4.60 / **3.05 s** (settings 2.40 to 5.15) | 1% | 8% |
| Walked up in the same gap | 5.53 / 5.10 s | 0% | 14% |
| From depth, off the edge | 3.45 / 2.15 s | 99% | 0% |
| Walked up, off the edge | 1.80 / 1.70 s | 100% | 0% |
| 1.2's start, no body can stop him | 1.80 / 1.85 s | 100% | 0% |

The other rows decide nothing. They are not a licence to move the start and pass: the rules say a different start is a new version.

## Why it falls short (one traced play, so a reading and not a proof)
He gets through, but he cuts inward from 2.2 wide across the pocket and brushes bodies on the way. The movement rule slows any man closing on another, so he drops from 5.8 to 3.6 yd/s in the thick of it and does not pass 6.3 yd/s (his top is 10.1). The rule picks the **shortest** way, not the **clearest**, and does not check that the run to the gap is itself open.

He also changed lanes 4.3 times a play (middle of the settings). That count covers the whole 8 s, including after he arrives, so it overstates any dithering.

## The bet
| Claim | Odds | What happened |
|---|---|---|
| I1817 With the lane rule alone, median arrival under 2.5 s | 65% | **Failed:** 3.05 s (inside the 80% range, 1.9 to 3.2) |

The other five bets in the rules are untested.

## The case against stopping
2.5 s was a line I drew, and 8% never arriving against 17% is real progress; a re-tune might have absorbed the rest. But the fault being fixed is pressure from the fifth and sixth man, and a free man who takes 3 s mostly arrives after the ball.

## What a next version could be (not started; new rules first)
- **Clearest way, not shortest:** score each way by the time it costs, counting the slowing near bodies, and check the run to the gap.
- **Start spots from the CEO.** How a blitzer usually comes may matter more than the path: in the table, only an off-the-edge start gets home.

The quarterback's part was not started.

For a next version, from the CEO (2026-12-30; supplied by them, not measured in our data): blitzing linebackers usually start 4 to 5 yards deep and go at or just before the snap, so 1.2's 4.5 yards stands, but he should have a running start aimed at an open gap. Walked-up middle looks are mostly third and medium or long.
