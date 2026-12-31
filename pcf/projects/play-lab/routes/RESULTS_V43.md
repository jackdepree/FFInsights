# Version 4.3: results

**Run 2026-12-30** on the strategy chat's go-ahead, from the CEO's grades ([`CEO_PLAYS_V42.md`](CEO_PLAYS_V42.md)). Rules and odds first: [`RULES_V43.md`](RULES_V43.md). Numbers: [`run_v43.txt`](run_v43.txt). Page: [`viewer_v43.html`](viewer_v43.html), **not yet seen by the CEO**.

## The plain answer
The movement faults are fixed. **The quarterback is not:** he now compares open men, and that sends the ball to the back far too often. Two of four bars met (fresh seed), against one for 4.2.

| Complaint | 4.3 |
|---|---|
| Linebacker's false first step | **Fixed:** he follows the back's way after a reaction delay. He is still 5 to 6 yd behind at 2 s |
| Defenders froze at the throw | **Mostly fixed:** nobody jogs to arrive on time. Some still slow to a walk for about half a second while turning round or starting from rest |
| Corner recovers from a beating | **Only partly.** A hard cut now costs speed, but on play 3 Z's corner still closes from 7 to 4 yd as Z slows |
| Passed up an open man | **Fixed, and overshoots** (below) |
| Very risky slant | **Not fixed.** Play 5 still leaves at 0.9 s; the path test that would answer it failed. X had 8 yd of room |
| Coverage too loose | **Not fixed** beyond the jog. The flat defender's rule is unchanged |
| Late throw, play 6 | **Not explained.** Play 6 is now a throw to the back, so the page no longer tests it, or the freeze on a deep ball |

## One switch at a time (same luck)
| | 20+ yd throws | Cells within 8 of 16 | Go, man / zone | Caught |
|---|---|---|---|---|
| **real** | **13.1%** | | | **67.1%** |
| 4.2 | 13.8% | 3 | -9 / -14 | 73.7% |
| `mirror` | 14.1% | 3 | -9 / -14 | 73.6% |
| `rally` | 13.8% | 4 | -5 / -9 | 74.0% |
| `cut` | 15.9% | 3 | -4 / -12 | 73.3% |
| `pick` | 9.6% | 4 | +2 / -6 | 83.1% |
| **4.3 (all four)** | 15.9% | 4 | +12 / -10 | 80.6% |
| **4.3, fresh seed** | **16.3%** | **5** | **+12 / -3** | **79.9%** |

| Bar (fresh seed) | |
|---|---|
| 20+ yd throws within 5 points of real | **Met** (16.3 against 13.1) |
| 12 of 16 catch rates within 8 points | Missed (5) |
| Go routes within 15 points in both coverages | **Met** |
| Slants broken up more than drags and outs | Missed (4.6, 12.8, 1.8) |

**Also off:** the back's swing is 27% of targets (real 4.9%), 10 to 20 yd throws are about 6% (real 23%), thrown away 1.5% (real 4.1%).

## The CEO's call: when two men are open
The swing's share comes from **"the first in his order, unless another is far more open"** (Claude's placeholder, "far" = more than 5 yd). The lab's back is often that much freer than anyone else. On a quick check with 4.2's fit, the back's targets went from **39% with the rule to 4% without** (real 4.9%), but 20+ yd throws then doubled to 24%. **Not tuned:** it is a football call.

## The quarterback's path test: stopped
"Nobody can get into the ball's path" failed twice and is off ([first](run_v43_try1.txt), [second](run_v43_try2.txt)). It called most 10 to 15 yd zone routes covered. A version that judges how *likely* a defender is to get there is the next thing to try, not a third tweak of this one.

## Bets
| Idea | Odds | Result |
|---|---|---|
| I1970: 5 of 6 believable | 12% | Open, the CEO's to mark |
| I1971: all four bars | 3% | Failed (2) |
| I1972: `rally` lowers catch 5+ points | 50% | Failed (+0.3) |
| I1973: `cut` raises man catch 2+ points | 55% | Failed (+1.4) |
| I1974: median throw 2.0 s or later | 50% | Failed (1.65) |
| I1975: 20+ yd within 5 points with `qb` | 55% | Failed on the first try (20.9), held on the second (10.0): scored failed |
| I1976: 12 of 16 cells | 5% | Failed (5) |

## The case against
The page shows a quarterback who checks down far more than any real one, with a placeholder I chose the size of. If the CEO's complaint is about the back getting the ball, that is this rule and not the movement fixes. Six plays cannot show whether the freeze is gone on deep balls.

## What the lab can and can't be asked
As in [`RESULTS_V42.md`](RESULTS_V42.md): it can show movement and compare rules on the same luck. It still **can't** be asked for catch rates, target shares or credit sizes.
