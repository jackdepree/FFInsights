# Version 4.1: deep coverage fixed, two of three bars met

**Date:** 2026-12-30 · **Rules and odds, committed first:** [`RULES_V41.md`](RULES_V41.md) · **Code:** [`full.py`](full.py) (four switches), [`real_v41.py`](real_v41.py), [`fit_v41.py`](fit_v41.py) ([output](fit_v41.txt)), [`run_v41.py`](run_v41.py) ([output](run_v41.txt)) · **Page:** [`viewer_v41.html`](viewer_v41.html), [positions](positions_v41.txt) · An exploration: no package code.

## In short
- **Deep balls are no longer free.** Go routes are caught 6 points under real against man and 13 under against zone (were 60 and 56 over).
- **One bar still misses:** 8 of 16 catch rates are within 8 points; the bar is 12. All throws: 59.2% caught against 67.1% real.
- **The new biggest fault:** 43% of lab throws travel 20 yards or more, against about 10% real.
- **With all four switches off, version 4 replays exactly.** 12 tests pass.

## Bars
| Bar | Result |
|---|---|
| Catch rate within 8 points on at least 12 of 16 | **Missed: 8** |
| No go route off by more than 15 | Met: -6 man, -13 zone |
| Slants broken up more than drags and quick outs | Met: 17.1%, 8.7%, 4.4% |

Only one bar misses, so the stop-and-list rule is not triggered. The causes are listed anyway.

## Each switch alone, then together (same luck, 10,000 plays per coverage)
| | Cells within 8 (of 16) | Go off, man / zone | All throws caught | Picked (real 2.0) | What it did |
|---|---|---|---|---|---|
| Version 4 | 4 | +60 / +56 | 85.2 | 0.1 | |
| Deep over the top | 5 | +16 / +4 | 78.0 | 1.1 | Fixed most of the go fault |
| Routes end | 2 | +43 / +44 | 84.7 | 0.2 | **Made cells worse** |
| Passes miss | 10 | +6 / +1 | 63.9 | 0.8 | The largest gain |
| Zone men move | 3 | +60 / +56 | 85.5 | 0.2 | Almost nothing |
| All four | 8 | -6 / -13 | 59.2 | 2.0 | |

"Passes miss" alone scores better than all four. I kept all four, as asked, and did not pick a combination by its score.

**Pass error:** spread = 0.63 + 0.092 x depth in yards, fitted only to real incompletions nobody touched. It matches within 4 points in every depth band up to 30 yards. Past 30 it gives 36% against 48% real.

**The 40-yard rule is removed:** with deep-over-the-top, routes-end and passes-miss on, 0.3% of throws go past 45 yards, under the 1% written in advance.

## The misses left (lab minus real, points)
Quick out +13 man and +13 zone · in +13 man and +15 zone · swing +10 man · go -13 zone · hitch -9 man · deep out +9 man.

## Causes (my reading)
| Cause | What shows it |
|---|---|
| **The quarterback goes deep** | 43% of throws 20+ yards, about 10% real. He takes the first man 2 yards open in his order and has no liking for the short, sure throw |
| **Someone is always open** | 100% of targets had 2+ yards of room, so "nobody open" never happens and **throwaways are 0.0% against 4% real**. The rule is written but never fires |
| **Underneath defenders lag the out and the in** | Both still over by 9 to 15. Moving zone men toward the receiver changed little |
| **Deep incompletions are short of real** | 30+ yards: 36% untouched against 48% |

## The page: the same six plays as version 4, same luck
| Play | Verdict |
|---|---|
| 1 Cover 1, quick out, caught | Reasonable. The safety still drifts side to side |
| 2 Cover 1, corner, broken up | The safety now gets over it. **Still a 5.5 s throw** with everyone milling about |
| 3 Cover 1, quick out, broken up | Reasonable |
| 4 Cover 3, corner, caught | **Looks wrong:** the deep corner runs past the spot and loops back |
| 5 Cover 3, quick out, caught | Very open (5 yd); the underneath men circle |
| 6 Cover 3, go, broken up | The deep man stays over it. The ball is off target and he gets a hand on it 44 yards out |

No console errors. **Defenders' looping paths are the main thing that looks unnatural.**

## Not done
- **No search.** It was allowed, not required. With a quarterback who throws deep this often, a search would fit knobs around the fault.
- Post, corner, 2021-2022 and separation stay closed. Nothing about them was computed.

## Bets
| Idea | Claim | Odds | Result |
|---|---|---|---|
| I1968 | All three bars met | 8% | Failed |
| I1969 | Go within 15 in both coverages | 20% | **Held** |
| | Deep-over-the-top alone cuts go catches 15+ | 55% | Held (44 and 52) |
| | Routes-end alone moves all-throws catch under 5 | 65% | Held (-0.5) |
| | Passes-miss alone brings all throws within 8 | 60% | Held (-3) |
| | Zone-men alone cuts zone in catches 10+ | 50% | Failed (-2) |
| | Interceptions stay under half real | 90% | **Failed** (2.0 against 2.0) |

## The case against
- **Meeting the go bar partly rests on the pass error,** which was fitted to real passes. Deep-over-the-top alone left man go at +16.
- **The pass-error fit used all four switches,** so it is tied to where this quarterback throws.
- **Interceptions matching is not evidence:** they were not fitted or judged, and by route they were not checked.
- **All figures behind the four rules are mine,** one setting each.
- **The fit ran about 33 settings at 20,000 plays each,** over 600,000 plays in all, though no single run passed 20,000.

## Next
1. A quarterback who prefers the short, open man and can find nobody open.
2. Defenders who turn without looping.
3. Then the small search, with a planted setting.
