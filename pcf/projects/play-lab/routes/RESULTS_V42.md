# Version 4.2: depth is right, catch rates are worse

**Date:** 2026-12-30 · **Rules and odds, committed first:** [`RULES_V42.md`](RULES_V42.md) · **Code:** [`full.py`](full.py), [`need_v42.py`](need_v42.py) ([output](need_v42.txt)), [`run_v42.py`](run_v42.py) ([output](run_v42.txt)) · **Page:** [`viewer_v42.html`](viewer_v42.html), [positions](positions_v42.txt) · The last building round before the CEO looks.

## In short
- **Three of four bars miss on a fresh seed.** Only the depth of throws passes, and it was fitted.
- **4.2 catches worse than 4.1:** 2 of 16 cells within 8 points against 8. The quarterback who throws at the first open man throws too soon: **1.75 s against 2.5 real**.
- **On screen it is more like football in one way:** short throws are the usual ones and nothing is held 5 seconds.

## Bars, fresh seed
| Bar | Result |
|---|---|
| 20+ yard throws within 5 points of real (fitted) | **Met:** 13.7% against 13.1% |
| Catch rate within 8 points on 12 of 16 | **Missed: 2** (all throws 73.1% against 67.1%) |
| Go routes within 15 | **Missed:** -9 man, -20 zone |
| Slants broken up more than drags and quick outs | **Missed:** 4.4%, 8.0%, 1.3% |

**Held-out check:** throwaways 5.0% against 4.1% real. It was not fitted.

## Each switch on 4.1, same luck
| | 20+ yd | Cells | Go man / zone | Caught | Throw time | What it did |
|---|---|---|---|---|---|---|
| 4.1 | 43.5 | 8 | -6 / -13 | 59.2 | 2.40 s | |
| `sit` replaces `end` | 43.6 | 7 | -16 / -26 | 51.1 | 2.40 s | Worse |
| `read` | 12.9 | 3 | -9 / -14 | 73.6 | 1.75 s | Fixes depth, loses the catch rates and slants |
| `check` | 43.5 | 8 | -6 / -13 | 59.2 | 2.40 s | Nothing without `read`: someone is always open |
| `turn` | 43.6 | 8 | -6 / -13 | 59.2 | 2.40 s | Nothing |
| All (4.2) | 13.8 | 3 | -9 / -14 | 73.7 | 1.75 s | |

## The four questions
1. **The quarterback** now throws the real share of deep balls, with 0.050 yards of extra room needed per yard of depth on top of 2 yards. But he takes the first man open, so he throws early, before defenders have closed.
2. **Throwaways** work once he can find nobody open: 5.0%.
3. **Why ending routes hurt:** my rule turned running routes (go, in, corner) back into comebacks nobody drew, which moved which routes were thrown. Fixing that did not help the catch rates. `sit` stayed in because the rules said so.
4. **Looping paths:** the turn limit **did nothing** (3.8 and 7.7% of paths loop, before and after). In 4.2 the share drops to 0.7% only because plays are shorter. The cause of the loops is not found.

## The page: the same six luck draws
| Play | Verdict |
|---|---|
| 1 Cover 1, quick out, caught | **Looks wrong:** 5 yards open against man |
| 2 Cover 1, quick out, broken up | Reasonable, though the linebacker gets a hand from 3 yards off the receiver |
| 3 Cover 1, quick out, caught | Reasonable |
| 4 Cover 3, quick out, caught | Reasonable; the left deep man still swings wide |
| 5 Cover 3, slant, caught | **Looks wrong:** thrown at 0.9 s |
| 6 Cover 3, go, out of reach | Reasonable |

Four of six are quick outs. No console errors.

## What the lab can be asked
| Can | Why |
|---|---|
| "Does this look like a football play?" | 12 players move, and every play can be stepped through |
| "Which way does a change push things?" on the same luck | As a lead to test, never as a size |
| Join to the pocket lab | A throw time and a quarterback spot go in per play |
| Run many plays | 5,000 in seconds |

| Can't | Why |
|---|---|
| Catch, breakup or interception rates by route or coverage | Off by more than 8 points on 14 of 16 (4.2) or 8 of 16 (4.1) |
| How much credit a player is worth | Sizes are wrong, and the rules behind them are my figures |
| Man against zone | Not matched |
| When the ball comes out | 0.75 s early (4.2); drawn from real times but deep-heavy (4.1) |
| Which routes get targeted | Partly an input, partly the quarterback rule; hitch and deep out are far off |
| Slant against drag against quick out | 4.2 gets the order wrong |
| Anything about post, corner, 2021-2022 catches or separation | Never checked |
| Pass rush, blocking, runs after the catch | Not in this half |

## The case against
- **One fitted number sets most of 4.2's behaviour** (room per yard), and a single slope cannot match the depth mix: 10 to 15 yards is 6% in the lab against 13% real.
- **The first depth target was wrong** (19% at 20+) through a route-name mismatch; it was corrected and refitted before any catch rate was seen.
- **4.1's "about 10% real" deep share left out post and corner.** All targeted passes but screens give 13.1%.
- **No search was run,** so what the knobs could reach is unknown.

## If it goes on
1. A quarterback who waits for the route to develop: throw time and depth fitted together.
2. Find what causes the loops.
3. Then the small search.

**Which to show the CEO:** 4.2's page looks more like a real passing game; 4.1 has the better catch rates. Both pages are kept.
