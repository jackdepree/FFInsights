# Luck comparisons: results (2026-12-29)

Rules: [`RULES.md`](RULES.md), committed before any outcome was opened. Numbers: `results.json`, `plant.json`, `posthoc.json`, rebuilt in `rebuild.py` (`rebuild.json`). Regular season, 2016-2024.

## Short answer

- **A lucky bounce didn't change how either team played afterwards,** as far as we can see. After a lost fumble against a kept one, the same team's next throws, its play calls and the other team's rush look alike.
- **Interceptions are a worse test than they look.** Caught throws were already deeper than dropped ones when they left the hand, and if only 1 in 10 caught ones was marked "interceptable" because it was caught, the honest range is wider than any effect we hoped to find.
- **At the 1 teams run more, and score more.** Pass calls fall from 38% to 24% and touchdowns rise from 45% to 56%. **We can't say a run beats a pass at either spot.**
- **Made by inches (H417): can't see it, and it isn't a coin flip.** Only 29% of the plays that gained the distance or one yard short gained the distance. A conversion adds about 1.2 defensive plays, too little to show in one fourth quarter.
- **A back or receiver who loses a fumble gets less of the ball for the rest of the game** than one whose fumble was recovered: about 2 points of the team's touches. Some of that is the scoreboard, and the rest is thin.

## Claims

Gaps are "treated minus not". Brackets are the range a reading had to beat zero with, unless it says 95%.

| Claim | Gap | Verdict |
|---|---|---|
| Lost fumble: depth of the next throws | +0.21 yards (−0.14 to +0.56) | No change we can see beyond 0.5 yards |
| Lost fumble: pass calls over expected | 0.0 points (−1.0 to +1.0) | No change we can see beyond 3 points |
| Lost fumble: rushers the other side sends | −0.025 (−0.053 to +0.003) | No change we can see beyond 0.10. A by-game 95% range misses zero (−0.048 to −0.002): a lead at most, and tiny |
| Caught pick: pass calls | −0.8 points (−2.3 to +0.7) | No change we can see, with the marking caveat |
| Caught pick: rushers | −0.01 (−0.05 to +0.02) | The same |
| Caught pick: depth and interceptable rate of the next throws | not opened | **Can't see it** (planted 0.5 yards found 46%, 1 point found 44%) |
| At the 1: pass-call share | −14 points (−19 to −10); 24% against 38% | **Real**, on spots reached without a penalty |
| At the 1: touchdown share | +11 points (+6 to +15); 56% against 45% | **Real**, the yard and the call together |
| Run minus pass, touchdowns, at the 1 | +1 point (−6 to +8); raw 56% and 55% | Goes together only; no gap of 8 or more visible |
| Run minus pass, touchdowns, at the 2 | +1 point (−7 to +8); raw 46% and 45% | The same |
| The extra yard is worth more to runs than passes | not opened | **Can't see it** (36%) |
| H417: pressure, yards a carry, backups in the fourth quarter | not opened | **Can't see it** (11%, 3%, 10%) |
| I1710: fumbler's share of touches, later that game | −2.0 points (−3.3 to −0.7); earlier drives +0.7 (not clear) | Goes together; see below |
| I1710: fumbler's share, next game | −0.5 points (−1.4 to +0.3) | No change we can see beyond 2 points |
| I1711: the betting line and fumble luck | not opened | **Can't see it** (45%) |

## Test 1: the bounce

**Is it close to chance?** Fumbles, compared within type: yes on everything checked (down, distance, yard line, score, clock, spread: no gap above 0.06 standard deviations). Interceptable throws: **no** on one thing. Caught ones were thrown deeper (+0.30 standard deviations). Depth is held, but it shows the two groups are not the same throws.

**Plays before** read zero on every opened reading.

**The marking problem.** Trimming the caught side by 10% moves the pass-call gap anywhere from −2.9 to +2.2 points and the rushers from −0.08 to +0.04; by 20%, −4.8 to +3.9. This is the worst case, where the marks follow the result exactly, so it says what the data can't rule out, not what is likely. FTN left 151 interceptions unmarked, so it does not mark every pick.

**What a kept fumble means by type.** Offenses lose 52-55% of run, catch and sack fumbles and 23% of fumbled snaps, which the quarterback usually falls on. A catch fumble goes out of bounds, and so is kept, 20% of the time; a sack fumble 4%. Gaps by type (descriptive, none tested): depth +0.03 to +0.39 yards; pass calls −1.2 to +0.9 points.

**One imbalance after the play:** a team that lost the fumble had a later drive to measure more often (about 4 points more), because the current drive is skipped for both sides.

## Test 2: the 1 against the 2

**The side is not close to chance on all plays.** 25% of snaps at the 1 came from a penalty (end-zone interference spots the ball there) against 13% at the 2. Taking only spots reached by a scrimmage play with no penalty, every gap is under 0.09 and none clears: 1,677 snaps at the 1, 1,132 at the 2. All plays give almost the same answer (−14 and +12).

**How strong a hidden cause would erase it:** it would have to multiply both the chance of the spot and the chance of the call by about 2.5 (2.0 to reach the edge of the range), and for touchdowns by 1.8 (1.5).

**Which call is better: no answer.** The rule asked for a clear gap and an E-value of 2; the E-values are 1.1. The coach picks the call, so even a clear gap would only have gone together. Near-equal results are what a mixed strategy would give, but a tie with a range of ±7 points doesn't show one.

## Test 3: H417

Not opened: all three fourth-quarter readings failed the planted check.

**How far from a coin flip.** Third and fourth and 1 to 3, quarters 1-3, goal to go and turnovers left out: 698 gained exactly the distance and 1,744 one yard short (third down alone: 541 and 1,427). A coin would give half.

| | Made | One short | Share made |
|---|---|---|---|
| 1 to go | 455 | 1,222 | 27% |
| 2 to go | 150 | 345 | 30% |
| 3 to go | 93 | 177 | 34% |
| Runs | 593 | 1,149 | 34% |
| Passes | 105 | 595 | 15% |

At 1 to go, "one short" is any run or pass for nothing, incompletions included. The two sides are different plays, not two bounces of one play.

**The dose.** One more made instead of missed adds **1.2 defensive plays** in quarters 1-3 (95% 0.7 to 1.8). F88 found that 10 more first-half snaps move the second half's pass defense by +0.008 EPA a dropback, a tie.

**Why it failed, so nobody repeats it:** a fourth quarter is about a dozen dropbacks and runs for one defense, and the lottery moves about one play a game. A first-down conversion is too small a dose for a game-level fatigue reading. A test with a chance would need the next drive or two, or a much larger dose than one conversion.

## I1710: does the coach punish the bounce?

Lost against recovered, run and catch fumbles: the fumbler's share of carries and targets on later drives falls 2.0 points more (planted 3, found 99%). Next game the gap is gone (−0.5).

**Not registered, run afterwards** (`posthoc.py`): a lost fumble also leaves the team's later drives 4 points further behind, with 3 points more passing. Holding that later score, the gap is −1.2 (95% −2.4 to −0.04): run fumblers −1.0 (−2.9 to +1.0), catch fumblers −1.6 (−3.0 to −0.25). So about 40% is the scoreboard. Holding something the bounce itself changed is a rough split, not a clean one.

**Fragile to sorting:** if the 3% of lost fumblers with the biggest drop had been sorted in by something hidden (an injury on the play is the obvious one), the reading would no longer clear.

The name "coaches punish" is not earned: the data shows who got the ball, not why. A player hurt or shaken on a lost fumble would look the same.

## The odds, scored

| Claim | Odds | Happened |
|---|---|---|
| I1676: anything clears zero | 20% | No |
| I1676: planted check passes | 60% | For fumbles yes; for interceptions two of four |
| I1677: the call shifts to the run | 85% | Yes, 14 points (middle said 12) |
| I1677: it can say which call is better | 25% | No |
| I1710: either reading clears | 25% | Yes, later drives (middle −1, got −2) |
| I1710: planted check passes, later drives | 65% | Yes |
| I1711: planted check passes | 35% | No |
| H417 | CEO 5%, Claude 7% | Not opened |

## The case against

- **"No change" is only as strong as the planted sizes.** A 2-point change in pass calls or a 0.05-rusher change would pass unseen.
- **The permutation deals single plays, though events in a game share later plays.** By-game ranges are reported beside it; they agree on every verdict except the fumble rushers, which they would call clear.
- **Later drives only.** A change on the very next snaps of the same drive (after a kept fumble or a dropped pick) is not read.
- **The 1-yard line "answer" rests on balance in things we recorded.** The ball's spot is an official's judgment, and a team's short-yardage strength is only partly in its season pass rate and EPA.
- **I1710 could be injury,** and its worst-case range includes zero at 3%.

## What I'd doubt

The interception half most: the marking rule is unknown and nothing here tests it. Then I1710's split between coach and scoreboard. The goal-line call shift is the one result I'd lean on.

## Rebuild

`rebuild.py` reproduces the opened after and before gaps, the goal-line gaps (within 0.3 points; it holds fewer facts), the H417 counts and dose, and I1710's −2.0. Its first run differed on the pass-call readings because it dropped events with no later throw by the same passer; the rule says the team's next plays, so the rebuild was fixed, not the result. The planted checks were not rebuilt.
