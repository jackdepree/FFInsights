# The whole coverage side, version 4: first results

**Date:** 2026-12-30 · **Rules, held-out split and odds:** [`RULES_V4.md`](RULES_V4.md) · **Code:** [`full.py`](full.py), [`test_full.py`](test_full.py), [`real_v4.py`](real_v4.py), [`run_v4.py`](run_v4.py) (output [`run_v4.txt`](run_v4.txt)) · **Page:** [`viewer_v4.html`](viewer_v4.html), positions in [`positions_v4.txt`](positions_v4.txt) · An exploration: no package code.

## In short
- **All twelve move:** five receivers run seven play calls against Cover 1 or Cover 3, and the quarterback reads them and throws. 5,000 plays take 4 to 8 seconds, so speed is no problem.
- **The bar is missed.** 12 of 16 catch rates are off by more than 8 points. Across all throws the lab catches **85.0%** against 67.2% real.
- **The other half of the bar passes:** slants are broken up 24.3% of the time, drags 4.0%, quick outs 9.1%. The size is too big.
- **No search was run** and no knob was tuned. Post, corner, all of 2021-2022 and NGS separation stay closed.

## Catch rate, lab against real (2023-2024), %
| Route | Man: lab / real | Zone: lab / real |
|---|---|---|
| Hitch | 78 / 67 | 83 / 80 |
| Quick out | 82 / 71 | 90 / 80 |
| Slant | 74 / 63 | 69 / 74 |
| Drag | 85 / 64 | 91 / 76 |
| In (dig) | 90 / 57 | 89 / 65 |
| Deep out | 79 / 54 | 75 / 56 |
| Go | 92 / 31 | 95 / 38 |
| Swing | 82 / 80 | 90 / 84 |

**Interceptions are nearly absent** (0.0 to 0.4% against 0.2 to 7.1%). Every breakup and interception figure is in `run_v4.txt`.

## Compared, fits nothing
Of the 8 fitted routes: share of targets within 5 points on 7 (**not independent**: the play calls were weighted by the real route mix), median depth within 2 yards on 4, median time to throw within 0.4 s on 4. Go routes are caught 32 yards downfield against 24, corners 30 against 19.

## Why it misses (my reading; only the second row was tested)
| Fault | What shows it |
|---|---|
| **Deep routes beat everyone** | Go routes caught 92 to 95%. No deep defender stays over them, and man corners trail |
| **Throws almost never miss** | 3% out of reach. On a real zone quick out 16% of passes are neither caught nor defended; in the lab 4%. With placement error at 1.38 (the middle of round three's kept settings, not a search) the catch rate is 69.7%, but 9 of 16 are still off by over 8 points |
| **Nobody waits for the in route** | 89 to 90% caught. The hook defenders lean on whoever is nearest, not on who is coming |
| **Defenders don't pass receivers on with any sense** | Cover 3's four underneath men follow a radius rule; man defenders never help each other |

## The page, checked play by play
| Play | Verdict |
|---|---|
| 1 Cover 1, quick out, caught | Reasonable. The deep safety wanders side to side |
| 2 Cover 1, in, caught | **Looks wrong.** The ball is held 5.5 s and the corner route runs on to 60 yards |
| 3 Cover 1, quick out, broken up | Reasonable |
| 4 Cover 3, in, broken up | Mostly reasonable; a deep receiver gets well past his man |
| 5 Cover 3, quick out, caught | Reasonable, though very open (6 yards) |
| 6 Cover 3, deep out, broken up | The throw is fine; **the go route runs past a deep safety 10 yards short of him** |

The page runs with no console errors. The six plays are the first three of one seed in each coverage, not picked.

## Rules changed after code, all to do with things looking wrong, none tuned to a number
Listed in `RULES_V4.md`: the quarterback's judge of room, slants sitting down, sideline geometry, and no throws past 40 yards. **The last one made go routes' catch rate worse** (66 to 92% in man): before it, many go balls flew so far that some fell incomplete. I stopped changing rules there.

## The join with the pocket
`play()` takes a throw time per play and the quarterback's spot, and returns `t_want`. Two changes to the design: the quarterback's clock is now drawn from real times (not set by the route), and an early throw under pressure can go to any of five receivers.

## Bets
| Idea | Claim | Odds | Result |
|---|---|---|---|
| I1960 | Every fitted catch rate within 8 points | 3% | Failed: 12 of 16 off, 7 by more than 15 |
| I1961 | Slants broken up more than drags and quick outs | 40% | Held (also held on the first run, 10.3 against 3.5 and 6.7) |
| I1962 | Zone catches more than man | 70% | Held (+3.7 points) |
| I1963 | Throw time within 0.4 s on 6 of 8 routes | 25% | Failed (4) |
| I1964 | Target share within 5 points on 6 of 8 | 45% | Held (7), weak: the mix is an input |
| I1965 | Depth within 2 yards on 6 of 8 | 55% | Failed (4) |
| I1966 | 5,000 plays under 60 s | 90% | Held |
| I1967 | Overall catch rate within 8 points | 45% | Failed (+18) |

## The case against
- **The play calls, routes and defender rules are all my figures.** Another fair set could give quite different numbers.
- **Slants passing the bar is partly built in:** they sit down about where the hook defenders stand.
- **The man defender is a rewrite** of round three's rules, not the same code, and it was not checked against it.
- **Defenders can pass through receivers' paths.** A receiver is never slowed by traffic.
- **One seed for the page, 20,000 plays per coverage for the numbers.**

## Next, in the order I'd do it
1. Deep coverage that stays over the top, and routes that end.
2. A pass that can miss: placement error that grows with distance, fitted to real incompletions that nobody touched.
3. Defenders who read the quarterback's eyes (needed for interceptions).
4. Only then the search.
