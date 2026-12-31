# Version 1.4 (written 2026-12-30, before any 1.4 code)

From the CEO's [review of the 1.3f page](REVIEW_1.3f.md). **Building it is the strategy chat's technical call**, under the CEO's standing instruction to keep the labs going. The CEO has **not** answered whether a clean snap winner should usually get the sack. **Seen when written:** everything up to that review and the trace of plays 4 and 6. **Not seen:** any 1.4 number. Every number below is ours; none is tuned.

## The changes (switches in `sim6.py`, numbers in `shape7.py`; the rest is 1.3f)
| Switch | Rule |
|---|---|
| `cost` | **Getting through a block costs speed:** for 0.4 s after he beats his blocker a rusher runs at 3 yd/s at most. **He gathers himself:** an unheld rusher's speed is at most the square root of 8 x (distance to the quarterback - 0.9), never under 4.5 yd/s, so that he can still turn onto him |
| `counter` | **The end cuts inside when there is room.** After 1 s, an edge rusher held by one man, within 7 yd of the quarterback and at least 0.5 yd in front of him, is through on the inside when for 0.2 s: the blocker is 0.5 yd or more wider than he is, and no other blocker is within 1.2 yd of his straight line to the quarterback. No dice |

Inside push and edge depth are not touched.

## What is run, in this order
1. **Replay the six reviewed plays** (seed 9461, same luck, 3.5 s): report plays 1, 4 and 6.
2. **Sacks, four rushers,** real 2023-2024 throw times, the gate's ten settings, 10,000 plays each, before (1.3f) and after: sack rate against the real four-man 6.3%, and sack times (10th, 50th, 90th percentile) against the 2024 Commanders' 2.4, 3.2, 4.7 s ([`../RESULTS.md`](../RESULTS.md)). No sealed sheet is opened. These settings were fitted to older rules, so a gap is not only this version's. **If sacks are too high, that is reported, not tuned.**
3. **Gate: one run, no fix,** the seven lines. If "passes behind" fails, the depth alone behind him is reported beside it. The line is not changed.
4. **Each switch off once,** same luck (measurements, not gate runs).

## The page
Six new plays, seed **1404**, four rushers, the gate's first setting, sacks on, cut at 3.5 s, same buttons. Picked, in draw order: the first play with a snap winner, the first with a counter, then the first others with an edge rusher going outside. The page's notes say so.

## Bets (Claude, before any 1.4 code)
| Id | Bet | Odds | Middle (80% range) |
|---|---|---|---|
| I1870 | All seven gate lines pass | 8% | 6 of 7 (5 to 6) |
| I1871 | Plays with a snap winner end in a sack more often than under 1.3f | 85% | +15 points (+3 to +35) |
| I1872 | The four-man sack rate is 4.3 to 8.3% | 30% | 9% (5 to 16%) |
| I1873 | The CEO calls 4 or more of the 6 new plays believable | 45% | 3 (2 to 5) |
| I1874 | In the replay, the snap winner gets within 1.2 yd of the quarterback by 3.5 s in both plays 4 and 6 | 60% | |
