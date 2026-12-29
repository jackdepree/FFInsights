# Luck comparisons: the rules, written before any outcome was opened (2026-12-29)

Five tests where chance might decide which side a play lands on: I1676, I1677, H417, and two of Claude's own (I1710, I1711). Regular season, 2016-2024 only. Code: `common.py`, `plant.py`, `open.py`, `rebuild.py`.

## What had been seen when this was written

Counts only, nothing about what happens after the play.

| Group | Plays |
|---|---|
| Interceptable throws (FTN, 2022-2024, pass plays): caught, not caught | 1,084 and 1,206 (the task said 1,333 not caught; the 127 are probably penalty plays, which are left out) |
| Interceptions FTN did **not** mark interceptable | 151 |
| Offense's fumbles, share lost, by type: run, catch, sack, fumbled snap | 1,109 at 55% · 1,188 at 52% · 1,514 at 52% · 919 at 23% (79 others, none lost, dropped) |
| Fumbles that went out of bounds (always kept), by type | 9%, 20%, 4%, 3% |
| 1st and 2nd down at the 1; at the 2 | 1,328 and 981; 699 and 636. The extra first downs at the 1 already suggest penalties put the ball there |
| 3rd and 3 or less, quarters 1-3 (from the task) | 544 made exactly, 1,469 one short |
| Outside results | H4 (fumble recovery doesn't repeat), H25 and F88 (more plays early don't hurt a defense later) |

## Rules for every test

- **Family.** A test's readings are judged together. Labels are dealt again 2,000 times inside the strata named; each reading's gap is divided by its spread over the deals; a reading **clears zero** only if it beats the 95th percentile of the largest such value in the family.
- **Planted check first.** 200 draws: labels dealt again (the real link is gone), the expected size added to the "treated" side, the same test run. A reading is **found** when it clears the family bar in the planted direction. **Under 60% found: "can't see it", and the real answer for that reading is not opened.** False alarms are the share of draws with nothing added where anything clears.
- **Checks that must read zero** use the same code on the plays before the event. If a check clears the family bar, the matching reading is reported as "not trusted".
- **Words.** "Goes together", never "causes", unless the side is shown to be close to chance. Beside any reading that clears: how strong a hidden cause would have to be to erase it (the E-value for rates; the share of the treated that would have to be sorted in by hidden cause, from trimming, for the others).
- **Rebuild.** Every number a verdict rests on is rebuilt in `rebuild.py`, which does not import `common.py`.

## Test 1: I1676, a lucky bounce

**Sides.** (a) Interceptable throws caught (treated) against not caught, strata: season. (b) Fumbles lost (treated) against kept, run, catch, sack and snap compared within type, strata: season by type.

**After.** The team's plays on **later drives** of the same game (the drive the event is on is skipped for both sides, so a dropped ball's rest of the drive doesn't count). Passer readings use the next 10 dropbacks by the same quarterback (test a) or by the team (test b); call readings use the next 20 plays.

**Readings.** Each is the play's value minus what its situation predicts (down, distance, yard line, score, clock, season), minus the same quarterback's, team's or defense's season average with that game left out.
- D: depth of the next throws, yards
- C: pass calls over expected (nflverse `pass_oe`), points
- R: rushers the other team sends per dropback
- I: share of the next throws marked interceptable, points (test a only)

The gap is also adjusted for the event play: down, distance, yard line, score, clock, season, and depth of the throw (a) or fumble type (b).

**Before (must read zero):** the same readings on the same team's earlier drives in that game.

**Before the throw (must read zero):** caught against not on down, distance, yard line, score, clock, depth, middle of the field, rushers, pressure, shotgun, play action, the offense's spread. Fumbles lost against kept, within type, on down, distance, yard line, score, clock, spread. A gap is reported in standard deviations; any above 0.1 that also clears the family bar is named.

**The marking problem.** A charter may mark a throw interceptable because it was caught. So some caught throws would not be in the group had they dropped. Bounds by trimming (Lee): drop a share q = 10%, 20%, 30% of the caught side from the top, then from the bottom, of each reading, and report the range, plus the q that would erase a reading that clears. This assumes marking only ever adds caught throws. Fumbles have no such judgment in them.

**Expected size (planted), Claude's odds.** Middle for every reading is 0, per the row's "no change in the middle". If real, planted at:

| Reading | Planted | Claude's 80% range, caught or lost minus not |
|---|---|---|
| D | −0.5 yards a throw | −0.5 to +0.3 |
| C | −3 points | −3 to +3 |
| R | +0.10 rushers | −0.08 to +0.10 |
| I | −1.0 points | −1.0 to +0.8 |

Row odds, unchanged: 20% anything clears; 60% the planted check passes.

**Verdict words.** "The bounce changes [what]" only if the after reading clears, its before check doesn't, and for test a the sign holds at q = 20%. Otherwise "no change we can see beyond the planted size", or "can't see it".

## Test 2: I1677, the 1 against the 2

**Sides.** 1st and 2nd down run and pass plays at the 1 (treated) against the 2, strata: down by season. Kneels, spikes and fumbled snaps left out. A pass call is any dropback.

**Is the side close to chance?** Tested, not assumed. On how the ball got there: the play before (penalty, pass, run), the yard line it started from, down, score, clock, spread, and the team's pass rate and EPA in the rest of that season. Close to chance holds only if no gap is above 0.1 standard deviations and the family bar isn't cleared. Tested on all plays, then on spots reached by a scrimmage play with no penalty. If it fails in both, everything below is "goes together", adjusted for those facts.

**Readings.**

| Reading | Planted | Claude's middle, 80% range (1 minus 2) | What it is |
|---|---|---|---|
| Call: pass-call share | −8 points | −12 points (−20 to −4) | An answer if close to chance, else goes together |
| Touchdown share, all calls | +8 points | +12 points (+6 to +18) | Total effect of the spot, the direct yard and the call together |
| Run minus pass, touchdown share, at the 1 and at the 2 (strata: down by season, call dealt again) | +8 points | +6 points (−4 to +14) | **Goes together only:** the coach picked the call |
| The extra yard's worth to runs minus to passes | +8 points | +3 points (−8 to +12) | Goes together only |

**Bound, not answer.** A yard also changes the chance of scoring directly, so the spot can't be used as a clean instrument for the call. "Which call is better" is claimed only if run minus pass clears at that spot, keeps its sign after adjustment and has an E-value of 2 or more, and even then as "goes together".

Row odds, unchanged: 85% the call shifts to the run; 25% that it can say which is better.

## Test 3: H417, made by inches

**Sides.** 3rd and 4th and 1 to 3, quarters 1-3, run and pass plays, not goal to go, no turnover on the play. Made = gained exactly the distance; missed = one yard short. Unit: one defense in one game with at least one such play. The cause read is **how many of its close plays were made**, with the number of close plays held. Made and missed are dealt again among all close plays within season, down and distance.

**Held:** number of close plays, mix of distances, mean yard line of those plays, score margin entering the fourth quarter, season, the defense's fourth-quarter average in its other games. The score row is also reported without holding it.

**Readings, that defense's fourth quarter, per one more made instead of missed:**

| Reading | Planted | Claude's middle, 80% range |
|---|---|---|
| Pressure per dropback (a sack counts) | −1.0 points | 0 (−0.8 to +0.6) |
| Yards per designed run | +0.10 | 0 (−0.08 to +0.12) |
| Backups: share of defender slots outside the season's top 11 by snaps | +0.5 points | +0.2 (−0.3 to +0.8) |

**Must read zero:** the same three on the first quarter, for the close plays of quarters 2 and 3.

**How far from a coin flip:** the made share of (made + one short) by distance and by run or pass, and the gaps between the sides on yard line, score, clock and play type. Gaps are whole yards: "by inches" can't be seen, and at 3rd and 1 "one short" is any stop for no gain.

Row odds unchanged: the CEO 5%, Claude 7%.

## I1710 (Claude): coaches punish a lost fumble more than a recovered one

The post-shot design of Gauriot and Page, "Fooled by Performance Randomness: Overrewarding Luck" (Review of Economics and Statistics 101(4), 2019): soccer players whose shot off the post went in got more playing time than those whose shot bounced out. Ours: run and catch fumbles, lost (treated) against kept, strata: season by type. Reading: the fumbler's share of the team's carries and targets, minus the same player's share in the season's other games, (1) on later drives of that game, (2) in the team's next game. **Must read zero:** the share on earlier drives. Held: event down, distance, yard line, score, clock, type, and the player's usual share.

Planted: −3 points (later), −2 points (next game). Claude: 25% either clears; 65% the planted check passes for later drives; middle −1 point (−4 to +1) later, 0 (−2 to +1) next game.

## I1711 (Claude): the betting line is fooled by fumble luck

Luck in a game = fumbles a team recovered (its own and the other side's) minus what each type's league-wide rate expects. Reading: the same team's margin against the closing line in its **next** game, per one extra lucky recovery; strata: season. **Must read zero:** its margin against the line in the game **before**. **Must not read zero:** the same game's margin (if it does, the luck measure is broken).

Planted: −0.5 points. Claude: 8% it clears; 35% the planted check passes; middle 0 (−0.5 to +0.4).

## Sources checked

Gauriot and Page (above); Lee, "Training, Wages, and Sample Selection", Review of Economic Studies 76(3), 2009 (trimming bounds); Cattaneo, Frandsen and Titiunik, "Randomization Inference in the Regression Discontinuity Design", Journal of Causal Inference, 2015 (local randomization). Records and abstracts checked, not full texts.

## Added after the planted checks, before any real gap was opened

Planted results (`plant.json`): **can't see it** for the interception test's depth (46% found) and interceptable rate (44%), the extra yard's worth to runs against passes (36%), all three H417 readings (11%, 3%, 10%) and the betting line (45%). Those stay closed. All others passed.

One thing is added for H417, because its outcomes stay closed: **how big is the dose?** The defense's extra plays in quarters 1-3 per one more made instead of missed, with the same things held. It is arithmetic about the drive, not the fourth quarter the hunch is about.
