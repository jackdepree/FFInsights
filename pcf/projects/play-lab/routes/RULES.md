# One receiver against one defensive back: rules, targets and bets

**Written 2026-12-29, before any completion, interception or separation number was run against a real one.** Code: [`sim.py`](sim.py), [`real.py`](real.py). An exploration: no package code.

**Seen when written:** the eight tuned numbers and the inputs below; the route depths the simulator produces (used to draw the routes); its movement tests. **Not computed:** real completion on go routes against man, anything against zone, real average separation.

## The world
- One receiver, one defender, no line, no quarterback decisions. The ball arrives at a set instant and spot.
- **Movement** is the pocket's: speed up at his burst, slow or turn at 10 yd/s², contact can change his speed at 30 yd/s² at most, nobody runs through anybody. **Speeds from the combine** (median 40: WR 4.50, CB 4.49), never searched. Step **0.025 s** (at 0.05 s, halving moved completion by up to 1.5 points).
- **Routes**, five that differ most: hitch (7 yards and back), quick out (break at 3), slant (break at 3.5, 45 degrees), drag (break at 2.5, flat across), go.
- **When the ball arrives.** Go: when he reaches a depth drawn from real go air yards. Others: a set time after the break (0.45 to 0.9 s), earlier or later as a real throw on that route was. It is aimed where he would be with nobody on him, plus placement error that grows with distance.
- **Cushion:** drawn around the NGS average (input), spread 1.8 yards (by hand). Inside or outside leverage, half each.
- **Man coverage:** he runs a set time behind what the receiver is doing (`react`), so he is right while the route goes straight and late at a break. He backpedals (0.65 of his speed) until 2.5 yards of cushion are left or the receiver breaks, then runs. He watches the receiver and plays the ball only in its last 0.5 s.
- **Zone:** stays on top, moving toward a deep landmark, eyes on the quarterback, breaks on the throw. **Nothing in zone is tuned.**
- **The read of the break, the CEO's three outcomes:** good (half the delay), neutral, or poor (`bite` seconds more). Odds 25/50/25, moved by the defender's reaction against the receiver's route running.
- **At the ball:** he can catch within 1.5 yards. A defender right there may make a play (chance fading with distance), and some plays are interceptions. Otherwise a 5% drop.
- **Traits, five:** receiver quickness, route running, hands; defender quickness, reaction. Drawn at 0.7 of a "clearly good starter" spread.

## Inputs (real, 2023-2024, throws to wide receivers)
| Route | Share of the five | Man share | Time to throw, median | Air yards, median |
|---|---|---|---|---|
| Hitch | 31% | 35% | 2.3 s | 6 |
| Quick out | 22% | 50% | 2.0 s | 4 |
| Slant | 15% | 62% | 1.9 s | 6 |
| Drag | 13% | 50% | 2.7 s | 4 |
| Go | 20% | 66% | 2.5 s | 26 |

**Known mismatch:** the lab's receiver sprints his routes, so the ball leaves earlier than real (quick out 0.5 s against 2.0). Depth at arrival matches; the clock doesn't.

## Tuned: eight numbers, man coverage only
| | Caught | Intercepted | Throws |
|---|---|---|---|
| Hitch | 66.3 ±1.3 | 1.7 ±0.4 | 1,244 |
| Quick out | 72.5 ±1.3 | 1.0 ±0.4 | 1,243 |
| Slant | 61.2 ±1.5 | 2.3 ±0.5 | 1,087 |
| Drag | 65.5 ±1.7 | 1.8 ±0.5 | 736 |

(Percent; ± is one error bar.) **Six knobs searched** (ranges in `sim.RANGES`): placement error, reaction delay, the extra delay on a bad read, the chance of a play on the ball, how far that chance reaches, and the interception share. **A setting fits if all eight are within two bars.** Every fitting setting is kept; forecasts are their middle with their 10th to 90th percentile. If none fits, nothing held back is opened.

## Held back, opened once, after the kept settings are committed
| Forecast | Rule it must beat | Honesty note |
|---|---|---|
| Go against man: caught and picked | **A guess written now: 32% caught, 3.0% picked** (the four-route average would be far off and is no test) | The guess is Claude's football memory, so it is a high bar |
| Zone: caught on hitch, quick out, slant, drag | **"Zone is the same as man"** (the tuned numbers) | A fair plain rule: same data |
| Average separation at the throw's arrival (NGS, wide receivers) | **A guess written now: 2.9 yards**; the lab passes within 0.4 | I remember the league figure as about 3, so this is not blind |

**The selection:** NGS measures separation only where the quarterback chose to throw. The lab throws every route, so the same number is measured at arrival over all routes by real shares, and reported again with the tightest quarter of throws removed.

## Football it should show without tuning
1. Close coverage hurts short routes and does not hurt the go as much (F1005: close man draws deeper throws).
2. A receiver's separation repeats from one season to the next against new defenders (F1120, F1124). **Cushion following the receiver cannot be tested:** the lab's defense sets it by rule.

## The causal use
The same play and dice with one thing changed. Then a league of invented receivers and defenders, seen only as real data sees it (who was on the field, not who covered), to see which credit method recovers the truth.

## Bets (odds before any run)
| Idea | Claim | Odds | Middle and 80% range |
|---|---|---|---|
| I1810 | Some setting fits all eight | 60% | closest worst miss 1.6 bars (0.9 to 3.5) |
| I1811 | Go against man: lab closer than the guess on completion | 25% | lab miss 9 points (3 to 20) |
| I1812 | Zone: lab closer than "same as man", average over four routes | 35% | lab minus plain +1 point (-5 to +7) |
| I1813 | Separation within 0.4 yards of real | 30% | lab 3.4 yards (2.5 to 4.5) |
| I1814 | Football check 1 holds in most kept settings | 80% | short lose 4 points more than go per yard less cushion... middle 3 (0 to 6) |
| I1815 | Adding the on-field defenders to the credit model recovers receiver credit no better than the plain rate (correlation gain under 0.03) | 70% | gain 0.01 (-0.02 to 0.05) |
| I1816 | Kept settings disagree by 2 times or more on what a quicker defender is worth | 60% | 2.2 times (1.3 to 5) |

## Rules added after writing
None yet.
