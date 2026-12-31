# One receiver against one defensive back: results

**Date:** 2026-12-29 · **Rules and bets:** [`RULES.md`](RULES.md) · **Code:** [`sim.py`](sim.py), [`real.py`](real.py), [`search.py`](search.py), [`diagnose.py`](diagnose.py) · **Watch it:** [`viewer.html`](viewer.html) · An exploration: no package code.

## In short
- **It plays, but it does not match football.** No setting matches all eight real numbers (catch and interception rates on four routes against man). About 6,500 settings were tried and the best 300 re-run; the closest is 3.5 error bars off.
- **So nothing held back was opened:** go routes, zone coverage and separation are still unseen, and the causal tests were not run.
- **The plainest fault: the lab's incompletions come from bad throws, not from the defender.** Under the closest setting 24 to 35% of balls are out of reach and the defender breaks up about 1% or less. To get real catch rates it has to make the ball wild, and then there is almost nothing left to intercept.
- **The second fault: the drag is the lab's easiest route and is not in real life.** It is the only number that, dropped, lets any setting fit (5 of 6,500).
- **The movement holds up as physics:** 29 tests pass (top speed, contact, nobody runs through anybody, no seeing ahead of time), and halving the step moves completion under 0.4 points under the closest setting.

## The closest setting (10,000 plays a route)
| Against man | Caught: real / lab | Picked: real / lab |
|---|---|---|
| Hitch | 66.3 / 69.1 | 1.7 / 0.8 |
| Quick out | 72.5 / **68.0** | 1.0 / 0.5 |
| Slant | 61.2 / 60.1 | 2.3 / **0.9** |
| Drag | 65.5 / **71.6** | 1.8 / **0.2** |

Two knobs sit on their floors (the defender's chance of a play, and its reach), which is the search asking for a defender who does less and a passer who misses more.

## Why: what was checked
| Check | Result |
|---|---|
| Could the search have found a fit that was there? | Yes: with a lab setting's own numbers as targets, all 200 tries had one (median 168 settings) |
| Catch rates alone, all four | No setting |
| Interception rates alone, all four | 253 settings |
| Leave one number out | Only leaving out drag catch rate allows any (5) |
| Default knobs (an accurate passer) | Caught 78 to 90%: the defender breaks up 4 to 15% and is within 1.5 yards on 6 to 26% of throws |

**What is probably missing** (readings, none tested):
1. **A defender close enough to matter.** The average gap as the ball arrives is 2.3 to 4.1 yards on these routes. He plays off, backpedals, and never gets back.
2. **Help.** A drag runs across linebackers; the lab's receiver runs across empty grass.
3. **A quarterback's clock.** The lab's ball often leaves 0.3 to 1 s after the snap, against a real 1.9 to 2.7, because its receiver sprints every route and arrives early.
4. **Contact.** No jam at the line and no fight at the catch beyond one die.

## The bets
| Idea | Claim | Odds | What happened |
|---|---|---|---|
| I1810 | Some setting fits | 60% | **Failed:** 0 kept; closest 3.5 bars (expected 1.6) |
| I1811 to I1816 | Go, zone, separation, the football check, the credit exam, disagreement | | Not tested: they need a fit |

## The case against
- **The miss may be a hand-set number, not the idea.** Cushion spread, the 2.5 yards where the defender turns, the backpedal share, the 0.5 s late look, catch radius and ball speed were picked and never searched.
- **The bars are tight** (one bar is 1.3 to 1.7 points of catch rate). The closest setting is within about 6 points on every number, which is not far for a first version.
- **"Man coverage" is a team label** on the play. The charted receiver may not have been the one manned.
- **Throws to receivers only happen when the passer likes them.** Real numbers are already filtered for openness; the lab throws every route.
- **No ties to reality beyond the eight numbers were looked at,** so nothing here says the movement is right.

## What the causal tests would have done, and are ready to do
[`causal.py`](causal.py) replays each play with one thing changed, and runs a league where the true credit is known but the data shows only who was on the field. It runs; it has no results, because a split of credit inside rules that miss football would say nothing about VOE or WAR.

## What your eye could settle
1. **On a drag against man coverage, what usually stops the catch:** the man chasing, a linebacker in the middle, or the throw?
2. **In man coverage, when does the corner look for the ball:** as it leaves the quarterback's hand, or only off the receiver's eyes at the end? The lab has him watch the receiver until the last half second.
3. **The 20 plays:** does the defender play far too loose?

## Next, if it goes on
A version 2 with rules written first, one change at a time: a man defender who stays attached (turns earlier, or presses), then one underneath defender for the crossing routes, then a passer who waits. The held-back numbers are still fresh for it.

From the CEO for a version 2 (2026-12-30; supplied by them, not measured in our data): a corner looks for the ball only once hip to hip with the receiver; if he trails, he never looks and plays the hands.

## Run it
From `pcf/projects/play-lab/routes` with `PCF_DATA_DIR` set and `PYTHONPATH=.`: `real.py tune`, `search.py screen`, `search.py refine`, `search.py keep`, `diagnose.py`, `viewer.py`; tests with `pytest test_sim.py`. Outputs go to `data/interim/play_lab_next`.
