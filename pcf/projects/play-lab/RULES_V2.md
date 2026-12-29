# Play lab 1.1 and 2: rules (written 2026-12-29, before any version 1.1 tuning run)

Brief: [`V2_BRIEF.md`](V2_BRIEF.md). Version 1 ([`RULES.md`](RULES.md), `explore/sim.py`) stays as scored; version 1.1 is `explore/sim2.py`.

**Seen when written:** everything from version 1 (including 3, 5 and 6-rusher pressure), the 2024 Commanders sack times and their summary. **Not seen:** the Ravens 2023 sack times.

## Part A: the four fixes
| Fault | Fix |
|---|---|
| No speed limit | Every body's speed is at most its own top speed, blocked or free. A held man's push is also capped by the blocker's top speed |
| Stops and turns in an instant | Speed changes at most by his burst when speeding up, 10 yd/s² when braking or turning, 30 yd/s² when contact forces it |
| Time step | Contacts act on speeds, not by moving bodies after the step. A man may close on another no faster than he could brake from, so nothing depends on how far one step carries him |
| Sight | A lineman takes his man only once he has seen him (ahead or beside him, not hidden behind a body), plus 0.25 s. Until then he drops to his set spot |
| Running through | Follows from the closing-speed limit, and is tested |

All new numbers (10, 30 yd/s², 0.25 s) are fixed by hand. The same seven knobs are searched; ranges may be widened, no knob is added.

## Targets for tuning
1. The seven four-man numbers of version 1, same error bars.
2. **Time to sack,** 2024 Commanders, 46 sacks: the 10th, 50th and 90th percentile. Error bar: twice the sampling error, at least 0.25 s. The sim's sack times use the Commanders' mix of 4, 5 and 6 rushers. The CEO stops the watch at first hands; the sim at a free rusher within 0.9 yd who brings him down.

A setting is **kept** if all ten are within two error bars (version 1's bar); the count within one is reported.

**Overlap:** the hold clock is drawn from throws plus charted sacks and scrambles (2023-2024, about 100 plays). Those charted sack times shape when a ball would leave; the Commanders' times check when the rusher arrives. They are partly the same kind of information, from different plays and seasons.

## Part A passes if, on the kept settings, before any scored number
1. No body exceeds its top speed, at any step (every play checked).
2. No body's speed changes faster than 30 yd/s².
3. Halving the step moves pressure and sack rates by under 1 point each at 3, 4, 5 and 6 rushers. A kept setting that fails is dropped; if more than 1 in 5 fail, part A fails.
4. No rusher passes within 0.3 yd of a blocker's centre in any checked play.
5. At least one setting is kept.

**If part A fails: stop, report, add no knobs, and leave the Ravens file sealed.**

## Part B (only if A passes)
Real weights (momentum) and combine speeds, one addition at a time, re-tuned the same way. An addition is kept only if an untuned number gets closer: the average miss on 3, 5 and 6-rusher pressure, sack rate and curve. These have been seen, so this chooses between versions and proves nothing new. The Ravens are not used to choose.

## The fresh test (once, only for the final version)
- Settings committed first. Then `explore/ravens.py` opens the sealed file, once.
- Score: average gap, in seconds, between the sim's and the Ravens' 10th, 25th, 50th, 75th and 90th percentiles. Each sack uses its own number of rushers. Range by resampling games.
- **Plain rule:** the Commanders' 46 times, unchanged. The sim beats it only if the 80% range of (sim gap − plain gap) is below zero. A tie goes to the plain rule.

## Bets (Claude's, before any run)
| Idea | Claim | Odds | Middle | 80% range |
|---|---|---|---|---|
| I1760 | Part A passes as a whole | 35% | 5 kept settings | 0 to 60 |
| I1761 | The step test passes at every rush size | 70% | worst shift 0.6 points | 0.3 to 3 |
| I1762 | Speed, burst and no-run-through tests all pass | 85% | 0 breaks | 0 to 0.1% of plays |
| I1763 | Some setting fits four-man pressure and sack times together (two bars) | 40% | closest worst miss 2.2 bars | 1.2 to 5 |
| I1764 | Sight moves 5-rusher pressure by 1 point or more | 50% | +1 point | -1 to +4 |
| I1765 | The sim beats the Commanders rule on the Ravens' sack times | 25% | sim gap minus plain gap +0.1 s | -0.1 to +0.4 |
| I1766 | The CEO calls more than 14 of the 20 new plays believable | 45% | 14 | 10 to 18 |
| I1767 | Real weights and speeds bring an untuned number closer (if part B runs) | 35% | -0.3 points of average miss | -2 to +0.5 |

## Settled while building, before any tuning run
From property checks only; no real number was compared.

| Choice | Why |
|---|---|
| A man closes on another no faster than he could stop from at 8 yd/s², starting 3 yd out | At 12 yd/s², and starting later, rushers occasionally passed within 0.3 yd of a blocker |
| Contacts are settled one pair at a time, and the man doing the charging is the one stopped | When a beaten rusher took the whole correction, a chasing blocker ran through him |
| No rule giving a rusher back his speed as he slides round a man | It put back the closing speed the contact had just removed |

## Bet on the new viewer, written before the CEO watched it
`explore/viewer2.html`, version 1.1 under the setting closest to fitting, seed 4026: **16 of 20 believable, 80% range 12 to 19.** Version 1 got 14 of 19. I1766 (made before any run: more than 14, 45%) is scored as it was written.
