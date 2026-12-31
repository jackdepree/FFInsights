# Running plays, version 1.1: rules (committed before any v1.1 code or run)

2026-12-30. Version 1 ([`RULES.md`](RULES.md), [`RESULTS.md`](RESULTS.md)) ran its gate and its result stands.
Everything in `RULES.md` holds unless it is changed here.

**Marks:** **CEO-supplied** = reference answers supplied by the CEO, **not measured in our data** (relayed by the
strategy session). **Fix** = v1 broke its own rule. **Guess** = ours.

## The CEO-supplied answers
| Topic | Answer |
|---|---|
| Timing | The back commits about 2.75 to 3.0 s after the snap (1.2 to 1.8 s after the handoff). He presses the line at 75-80% speed so defenders must declare, then cuts. Gap run: he commits almost at once behind the puller. Zone: 2-3 pressing steps, then plants and goes upfield |
| Line crossing | 2.8 to 3.2 s. The text said "from handoff to crossing the line", which cannot fit the commit time. **We read it as from the snap (the strategy session's reading, not the CEO's)** |
| A linebacker fills the hole | Cut back (most common on zone, when he over-runs and leaves the backside open); lower the shoulder (gap runs, short yardage, or he fills squarely; saves 2-4 yards); bounce outside (last resort, rarely works: edge men and safeties wait) |
| Blocking when the back reaches the line | Front-side defensive linemen moved back 1 to 3 yd; a double team moves a tackle 1.5 to 2, or turns his hips to seal him. The climbing lineman meets the linebacker 3 to 4 yd past the line (3 to 5 overall) |

## One thing that cannot all be true here
At 75-80% of top speed (about 8 yd/s) a back 5 yards deep at the handoff reaches the line near 1.9 s, not
2.8-3.2. We keep the **times** (they are what the gate measures) and press at **2.75 yd/s**. This is a departure
from the CEO-supplied speed, and it is stated on the page and in the results.

## The back
| Rule | Value | Mark |
|---|---|---|
| Start and handoff | 8 yd deep; 3 yd/s to the handoff at 1.2 s | Guess, to fit the times |
| Press | 2.75 yd/s toward his lane until he plants | see above |
| Plant (zone and gap) | when 1.5 yd from the line, or a seen free defender is within 2 yd, or at 2.9 s; then full speed | CEO-supplied "presses, then cuts"; triggers Guess |
| Zone | he keeps looking while pressing; the plant is his commit and last look before the line | CEO-supplied |
| Gap | he picks his lane once, at the handoff, from what he sees behind the puller; that is his commit | CEO-supplied |
| Lower the shoulder | at a look, if no lane has room (best room under 0) and a seen free defender is within 2.5 yd, square to him (under 0.75 yd off his path), he goes straight at him. Caught, he falls forward 2 + 2 × (speed / top) yd; breaks it 0.15 of the time | CEO-supplied 2-4 yd; the trigger and numbers Guess |

Nothing scripts a choice by run type. Cut back, shoulder and bounce come from what he sees.

## The defense and the blocks
| Rule | Value | Mark |
|---|---|---|
| Linebackers read the blocks, not the call | target x = back's x + 0.4 s of his sideways speed + 0.6 s of the seen linemen's average sideways speed | **Fix**: v1 used the called aim |
| Linebackers flow, then attack | after reading they move at 45% speed, no shallower than 3.5 yd, until the back is within 1.5 yd of the line; then attack | Guess, so that they can be climbed to at 3-5 yd and can over-run |
| Deep safety | never stops: stays on the back's x, 7 yd or more past him; attacks on an interception path once the back reaches the line | Guess |
| An end nobody blocks at the snap (the kicked end) | stays at the line (y = -0.5, a yard inside his spot) until the back is within 4 yd | Guess; the question is with the CEO |

## Picture gate v1.1 (run once, 1,000 plays, seed 8202, smart back)
| Line | Measured | Passes if | Mark |
|---|---|---|---|
| G1 | linemen mean depth at 1.0 s | -0.2 to 1.5 yd | v1 |
| G2 | the same at 2.0 s, plays still going | 0.5 to 3.5 yd | v1 |
| G3 | median time a linebacker first moves toward the line faster than 2 yd/s | 0.35 to 0.9 s | v1 |
| G4 | median time the back reaches the line | 2.8 to 3.2 s | CEO-supplied |
| G5 | man-steps over top speed | none | v1 |
| G6 | plays with a free defender jammed over 1 s | at most 5% | v1 |
| G7 | zone runs: median time the back plants | 2.75 to 3.0 s | CEO-supplied |
| G8 | median yards a front-side defensive lineman (zone: DT, RE; gap: DT) has been moved back when the back reaches the line | 1 to 3 yd | CEO-supplied |
| G9 | median depth of the linebacker when a climbing blocker gets hold of him | 3 to 5 yd | CEO-supplied |
| G10 | runs of 30 yards or more | at most 5% | Guess; closes v1's hole |

A plain bug may be fixed with a stated reason. Ranges are not loosened. A fail is recorded.

## Reported, not gated
By run type, for the smart back: how often he **cuts back** (crosses the line more than 1.5 yd behind the called
aim), **lowers his shoulder**, **bounces** (crosses outside x = ±5.2) or takes the front side; for all plays and for
plays where a linebacker fills the hole at the plant (within 1.5 yd of the aim sideways and under 3.5 yd deep).
Compare with the CEO-supplied order: zone, cut back first; shoulder on gap; bounce last.
Also the doubled tackle's yards moved. Positions are printed at 0.5, 1.0, 1.5, 2.5 and 3.0 s.

The page's six plays: seed 8302, the same order of runs and boxes.

## Bet
| Bet | Odds | Middle |
|---|---|---|
| I1833: v1.1 passes all ten gate lines at its first run | 4% | 6 of 10 (4 to 8) |
