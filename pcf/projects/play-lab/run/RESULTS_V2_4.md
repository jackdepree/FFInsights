# Running lab, version 2.4: results (2026-12-30): **missed. Box 6 fails; the switch stays off**

Rules and odds: [`RULES_V2_4.md`](RULES_V2_4.md), committed before the code. The lab stays at 2.2 (`MISS_P` 0, every play
identical). No second rule, no A or B re-run, no page. Search: [`search24.txt`](search24.txt), 200 settings, 21.6 minutes.

## Which box fails, and why
**Box 6.** Of the 15 best settings re-run on fresh plays, all 15 miss its 5+ share (62 to 70%, real 40%) and the cost of
the man from 6 to 7 (3.1 to 3.5 yd, bar 0 to 1). None meets every bar.

**Boxes 7 and 8 can be met** (39 of 215 results meet their 5+ and stuffed bars; the same settings had box 6 at 66% or
more).

| Best setting (17) | Box 6 | Box 7 | Box 8 | Real |
|---|---|---|---|---|
| 5+ yards | 67% | 34% | 26% | 40 / 36 / 31 |
| Stuffed | 18% | 13% | 15% | 14.5 / 16.7 / 20.0 |
| Mean yards | 7.28 | 4.21 | 3.52 | 4.86 / 4.61 / 4.26 |

Why: in a box of 6 no free man gets near most runs that get through (58% in the [trace](trace_v24.txt)), because the two
linebackers stand 1.8 yd either side of center. A chance to miss the play has nobody to act on there, and it only lets
more runs through.

## Don't believe the fitted values
- The best settings need `MISS_P` **0.53 to 0.68**: well over half of free defenders out of the play. That isn't
  football. It says the lab needs far more chances to fail than it has, not that this is how they fail.
- `MISS_P` and `BEAT_RATE` sit near the top of their ranges.
- **Held out, still wrong:** short tackles by safeties 3% (real 11%), corners 3% (8%).

## The plant test passed, weakly
The hidden setting was among the 15 re-run, but all 15 fell within the keep line (best 0.31, planted 0.55), so it could
not tell them apart.

## Teammate backs, real 2021-2024 ([`teammates_v24.txt`](teammates_v24.txt))
81 team-seasons, 167 back-seasons, 17,564 runs.

| | Seen spread | Luck alone | True spread (90%) |
|---|---|---|---|
| Success, 4+ yards | 5.4 points | 5.2 points | **1.2 points (0 to 3.0)** |
| Mean yards, counting no more than 5 | 0.23 yd | 0.23 yd | **0.00 yd (0 to 0.10)** |

Dealt at random the spread reads 0; a planted 4 points reads 3.9. So the check can see a spread the size of 4 points.
**Experiment A's gap** (about 34 points of success between a reading back and one who runs the called lane) is an order
of size beyond any difference between real teammates. Every NFL back reads, so this doesn't show reading is worth
nothing; it shows the lab can't be used to say what it is worth between real backs.

## Bets
| Bet | Odds | Result |
|---|---|---|
| Planted setting comes back | 85% | Yes, weakly |
| Some setting meets all bars | 3% | No |
| Boxes 7 and 8 alone meet 5+ and stuffed somewhere | 45% | **Yes** |
| The box that fails in the best setting is 6 | 90% | Yes |
| Teammate spread 4 points or less | 85% | Yes (1.2) |
