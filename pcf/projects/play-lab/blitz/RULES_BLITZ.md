# The blitz fix: rules, LOCKED before any run of step 2

**Status:** locked 2026-12-29. Step 1 (why) had been run; nothing in step 2 had. The strategy chat gave the go-ahead as a technical call ("lock the blitz rules with the starting spots unchanged"), **not the CEO's approval**. The CEO has not answered how blitzers come.

## The fault
Version 1.2 ([`../RESULTS.md`](../RESULTS.md) on the pocket branch) fits four-man rushes and gives 28% and 27% pressure with five and six rushers against a real 37% and 43%.

## Step 1: why a free linebacker doesn't get home
[`why.py`](why.py): one linebacker left unblocked in every play of a five-man rush, the throw held back, 1,000 plays at each of 18 fitting settings. Time until he is within pressure range of the quarterback:

| One change | Median arrival | Under 2.5 s | Not there by 8 s |
|---|---|---|---|
| As version 1.2 (2.2 wide, 4.5 deep) | 4.60 s | 0% | 17% |
| Walked up in the same gap | 5.53 s | 0% | 29% |
| From depth, off the edge (5.8 wide) | 3.45 s | 2% | 12% |
| Walked up, off the edge | 1.80 s | 100% | 0% |
| As 1.2, but no body can stop him | 1.80 s | 100% | 0% |

**It is the bodies, not the distance.** With nothing to run into, the same start gets there in 1.8 s. He steers only a little around blockers, never around other rushers, and is stopped dead behind the pile. Starting him closer in the same spot makes it worse. Only a path that is clear from the start fixes it.

## Step 2: the one change
**A free rusher picks a lane.** "Free" means he has beaten his blocker, or nobody took him. At each step:
1. **Bodies still ahead of him** are the other players (not the quarterback) nearer the goal line than 0.35 yards behind him and in front of the quarterback.
2. If the straight line to the quarterback passes no body closer than 0.7 yards, he runs it.
3. Otherwise he compares ways through: round either end of those bodies (1 yard outside the widest one) and through any gap of at least 1.4 yards between two neighbours. Each way aims half a yard past the deeper of its bodies. Its length is to that point and then to the quarterback.
4. He takes the shortest, and keeps it unless another is at least 1 yard shorter.

The same rule for every free rusher. No new searched number. He uses only where bodies are now.

**Starting spots: unchanged from version 1.2** (linebackers 2.2 wide, 4.5 deep). This is **our default, not the CEO's**.

**Open assumption, unanswered by the CEO:** a missed man cannot be blocked for the rest of the play ([`../RULES_V3.md`](../RULES_V3.md)). Kept.

## Order
1. **The step-1 table again, with the lane rule.** **Stop rule:** if the free linebacker's median arrival is still 2.5 s or more, report it and stop. The lane numbers (0.7, 1, 1.4, 0.5) are not tuned to pass.
2. **Re-tune the four-man numbers** as in version 1.2 (same targets, bars and fit rule: ten numbers within two bars, pressure under 2.0 s above 2%), with the `snap` knob dropped. Eight knobs.
3. **Movement checks** on every fitting setting, 3 to 6 rushers, as 1.2: halving the step moves pressure and sack under 1 point, no one over top speed, no body through another. A failing setting is dropped; more than 1 in 5 failing sinks it. Also count **how often a free man switches lanes** (switching could make him dither).
4. **Commit the final settings, then forecast.**

## Forecasts (never tuned to; both seen or unseen as said)
**Pressure, 3, 5 and 6 rushers, 2023-2024.** Already seen, so **not fresh**. Real numbers and weighting as 1.2's blitz table (all throws, moved to the four-man mix of down and distance). Score: average miss in points over 3, 5 and 6; the middle of the final settings is the forecast.
- **Plain rules:** a straight line in rushers (four-man pressure x rushers / 4; 1.3 points) and version 1 (2.1).
- **Tie goes to the line:** the lab beats it only if the 90% range of (lab miss minus line miss), resampling games, is wholly below zero.

**Sack yards, 5 and 6 rushers, 2016-2024.** **Not seen by rusher count** by this session when written.
- **Number:** mean yards lost per sack, regular season, against exactly 5 and exactly 6 charted rushers. In the lab: how far behind the line the quarterback is when sacked.
- **Plain rule:** the mean sack yards against 4 rushers, same seasons, said for both.
- **Score:** average miss in yards over the two. **Tie goes to the plain rule:** the lab beats it only if the 90% range of (lab miss minus plain miss), resampling games, is wholly below zero.

**Side run, deciding nothing:** the same final settings with the linebackers **walked up and off the edge** (5.8 wide, at the line), 5 and 6 rushers. If the CEO later gives a start of their own, that is a new version with its own rules, not an edit to this one.

## Bets (Claude, before any run of step 2; the last two added at locking)
| Claim | Odds | Middle | 80% range |
|---|---|---|---|
| With the lane rule alone, a free linebacker's median arrival is under 2.5 s | 65% | 2.2 s | 1.9 to 3.2 |
| The re-tuned four-man numbers still fit | 75% | | |
| Five-rusher pressure lands within 4 points of 36.7% | 30% | 32% | 28 to 37 |
| Six-rusher pressure lands within 4 points of 43.0% | 20% | 34% | 29 to 41 |
| The lab beats the straight line on pressure | 5% | lab miss minus line +4 | +1 to +8 |
| The lab beats the plain rule on sack yards | 20% | lab miss minus plain +0.3 yd | -0.3 to +1.5 |

## Only after this
The quarterback's answer to a free rusher ([`../QB_UNDER_PRESSURE.md`](../QB_UNDER_PRESSURE.md) on `main`): one "decisions" trait with the CEO's two lists as its ends, using only what he can see.
