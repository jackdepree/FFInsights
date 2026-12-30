# Receiver against coverage, version 2.1: results

**Date:** 2026-12-30 · **Rules and odds:** [`RULES_V2.md`](RULES_V2.md), "Version 2.1" · **Code:** [`sim.py`](sim.py) (switches `sit`, `stay`, `face`), [`gate_v21.py`](gate_v21.py), [`search_v21.py`](search_v21.py), [`trace_v21.py`](trace_v21.py), [`page_v21.py`](page_v21.py) · **Watch it:** [`viewer_v21.html`](viewer_v21.html) · An exploration: no package code.

## In short
- **Man coverage did not move clearly, so it stops here.** The closest setting misses its worst number by **4.48 error bars** on thrown plays (bar set before: 4.4 or less; version 2: 5.4). Every play counted: 4.78.
- **Slants are still broken up about as often as quick outs.** The lab's gap is +0.9 points (every play: +2.1) against +10.3 real. The bar was +3.
- **The three faults are fixed on the measures set before,** though single plays on the page still show tails of two of them.
- **The jog is not why slants and quick outs come out level.** Making the receiver run faster makes it worse.
- **No zone, nothing held back opened.** Go routes, zone, NGS separation and 2021-2022 are unseen.

## The three fixes (closest setting, thrown-plays search)
| Fault | Version 2 | 2.1 | Fixed at |
|---|---|---|---|
| Off corner's depth beyond the receiver at arrival, slant (median) | 2.9 yd | **0.7 yd** | 2.5 or less |
| Same, hitch and quick out | 0.7, 0.6 | 1.0, 0.7 | 2.5 or less |
| Press corner past a hitch (median) | 2.1 yd | **0.8 yd** | 1.5 or less |
| Trailing corner looks back | by a distance rule | never, when between receiver and line | by rule, tested |

- **A real fault found on the way:** a slant runs at exactly 45 degrees, and version 2's break test never saw it. That is why off corners backed up through slants.
- **The press rule took two goes.** The first wording (no running upfield past a receiver, when already over the top) left 2.2 yd: the beaten corner passes the receiver from behind. The second brakes them to stop at the hip from either side.

## Which plays count as thrown
The quarterback gets two looks at a route and throws to the more open one. Written before it was run, with no number in it. At default knobs it takes catches from 59 to 69% and breakups from 32 to 24%. **It also throws to the plays nobody can intercept:** in the closest setting picks are 0.2 to 0.5% against 1.0 to 2.2% real, where version 2 had matched them.

## Gate: closest setting, man coverage
| Route | Caught: real / thrown / every play | Picked | Broken up |
|---|---|---|---|
| Hitch | 67.0 / 63.0 / 65.4 | 1.5 / 0.5 / 0.7 | 13.0 / 10.5 / 11.1 |
| Quick out | 72.8 / 77.3 / 78.8 | 1.0 / 0.2 / 0.4 | 6.5 / 10.8 / 10.9 |
| Slant | 62.4 / 66.2 / 67.5 | 2.2 / 0.4 / 0.8 | 16.8 / 11.8 / 13.0 |
| Drag | 66.0 / 59.7 / 57.8 | 1.8 / 0.2 / 0.5 | 9.6 / 6.2 / 7.0 |

Percent. The two columns are two searches, each at its own closest setting. No setting of 900 fits in either. With and without the thrown rule, switch by switch: [`gate_v21.txt`](gate_v21.txt).

## The jog ([`trace_v21.txt`](trace_v21.txt))
- **Real slants are caught 6 yards deep and quick outs 4, whether thrown at 1.6 s or 2.3 to 2.8 s.** A receiver who kept running would be caught deeper on later throws.
- **At full speed our slant is caught 19 yards deep.** Breaking at 1, 2 or 5 yards instead of 3.5 gives 17 to 20. So the drawing's break depth is not it.
- **What forces the jog is a route that never settles** against that real depth and throw time. A receiver who sits down or throttles in a window would be the drawing change; it is not tested.
- **It is not why the breakups are level.** At the closest setting, slant minus quick out breakups is +1.6 with the jog, +0.4 at half speed, -1.4 at three quarters and -5.3 flat out.

## What the lab cannot represent
These are gaps in the code. That they explain the misses is **my reading, not tested**.
1. **The throwing lane.** Only where the ball comes down counts. A defender between the quarterback and a slant, inside, can do nothing to the ball on its way through.
2. **Ball placement.** The quarterback aims at the receiver, with error the same in every direction. They never throw an out away from the corner.
3. **A receiver who adjusts.** They never settle, stem or wait, which is why they jog.

Quick outs and slants differ mostly in the first two: an out is thrown away from the man, a slant through traffic. Knobs cannot supply that.

## Faults you can see on the page
| Play | What looks wrong |
|---|---|
| 1, drag vs press | The corner drifts over the top and trails by 4.4 yd (26% of press drags end with the corner 2 yd or more deeper; median 0.9) |
| 2 and 3, go vs press | The beaten corner catches up because the receiver jogs until the ball is thrown |
| 4, hitch vs off | The corner backs to 4 yd beyond the receiver before they can tell the receiver is stopping, then drives down |
| 5, quick out vs off | A badly read break: the corner backs up for a second after it and the receiver is 9 yd open. 15% of thrown off-coverage outs end with the corner 4 yd or more deeper, 33% of hitches |

Plays 2 and 3 are near twins (same 2.1 s throw). Play 1 is a drag and play 2 is a press play because you asked for both; the other routes are drawn at real shares.

## The case against
- **The stop rests on 0.08 of an error bar.** 4.48 against a bar of 4.4, from one random search of 900 settings. A wider search might pass it. The bar was fixed before, so it stands, but it is not evidence that no setting does better than 4.4.
- **The improvement from 5.4 is partly the changed comparison:** every play counted, it is 4.78.
- **"Fixed" is judged by medians;** the tails above are what a grader will see.
- **The thrown rule is one choice.** Another could move catches and breakups by several points either way.

## Bets
| Idea | Claim | Odds | Result |
|---|---|---|---|
| I1901 | A reading off corner gets a setting to fit all 12 | 15%, then 10% | Failed |
| I1902 | Off corner 2.5 yd or less over on a slant | 80% | Held (0.7) |
| I1903 | Press corner 1.5 yd or less past a hitch, first wording | 70% | Failed (2.2) |
| I1904 | `sit` takes 0.5 yd off the gap | 70% | Failed (0.2) |
| I1905 | `face` adds 2 points of breakups | 55% | Failed (+0.1) |
| I1906 | Slant breakups 3 points over quick outs | 30% | Failed (+0.9) |
| I1907 | Closest worst miss 4.4 bars or less | 40% | Failed (4.48) |
| I1908 | Thrown rule adds 3 points of catches | 70% | Held (+10) |
| I1909 | The jog is forced by throw time against depth, not the drawing | 70% | Half: break depth does not matter; a route that settles would |
| I1910 | Press rule, second wording, 1.5 yd or less | 55% | Held (0.8) |
