# Planned rest and the same secondary (I1675, I1680, I1731): the rules

Written 2026-12-29, before any outcome was opened. One try each; anything added later is labelled a second look.

## What has been seen

- **The first try** (I1671, branch `claude/rush-secondary-df3020`): behind a worse rush the same backs gave up +0.019 points a throw (90% 0.008 to 0.029), 0.026 a dropback, completion over expected +0.66. Two checks that had to read zero moved: shotgun -1.7 points a step, points on the play before +0.020. Hit or sack moved -1.4 points a step. Its planted check found +0.015 a throw 70% of the time.
- **Here, before this file:** column names, the values of the roster-status and report-status columns, 2016 participation's existence, one season's count of injury notes (941 in 2021) and three of their texts. No rest pattern, no instrument and no outcome.
- 2025 and 2026 are not read.

## Words

- **Rush rating:** the mean, over the front men on the field (DT, NT, DE, OLB, EDGE), of VOE's pass-rush value from the season **before** (the first try's rating, unchanged; a man with none gets last season's 25th percentile).
- **Step (U):** 0.00535 of rating, the first try's unit: roughly a good rush to a bad one. "Worse rush" is the rating turned round, in steps.
- **Held in every reading of tests 1 and 3:** same game, same defense, **same set of defensive backs** (compared only inside such a group); down, distance, third and long, field position, score, clock, quarter, offense personnel, defense package, the play's number in its drive, the defense's drive number in the game, and defensive snaps so far.
- **Range:** 90%. Its standard error is the largest of: grouped by game, grouped by defense-season, and the spread of the 200 shuffled copies.
- **Readings:** points a throw (EPA, no sacks) is **deciding**, planted at **+0.015**. Points a dropback with sacks in (+0.02) and completion over expected (+1.0 point) are reported apart.

## Test 1: I1675, planned rest

**The habit.** For each front man, from **earlier games only** (this season's, and last season's at 0.3 weight, same team):
- **S1, simple:** his share of snaps by the defense's drive number (1 to 9, 10 and later).
- **S2, the stint chain:** how often he stays on after 1, 2, 3 ... snaps in a row, and comes back after 1, 2, 3 ... snaps off, with a new drive told apart; each man pulled toward his team's front, the team toward the league. It is then **run forward from the opening snap over today's sequence of snaps**, so nothing today's coaches chose enters it.

**Who is eligible:** front men on the team's roster that week and not ruled out before kickoff (inactive, reserve, or listed out or doubtful).

**The instrument:** the predicted rush quality, the mean of the eligible men's values weighted by the habit's chance that each is on. **Which habit decides:** the one with the larger first-stage F. The first stage uses no outcome. The other is reported beside it.

**First stage, reported first:** how many steps the actual rush moves per step of predicted rush, with F. **F under 10: "the habit barely moves the rush" is the answer** and no outcome is opened.

**Estimator:** outcome on predicted rush (the reduced form), divided by the first stage.

**Also shown:** the same without drive number, snaps so far and quarter held. Not deciding.

**Planted check:** 200 copies with each season's rush values dealt out at random among the front men, the actual and predicted rush both rebuilt. The planted size times the dealt actual worse rush is added to the outcome. **Found:** the range on the dealt instrument is above zero. **False alarm:** nothing added, the range leaves zero.

**Must read zero:**
- **Shotgun.** The offense's choice before the snap.
- **The play before, rebuilt:** points on the play before (same drive), on today's predicted rush, **with the actual rush on the play before held**, and that earlier play's own down, distance, field position and package. The first try's version let the rush effect leak in, because the play before often has the same men. Holding the earlier play's actual rush closes that path, and the predicted rush takes nothing from what happened on it.
- Each is planted too, at the size the first try moved (shotgun -0.017, play before +0.020 a step). **A check that would find that under 60% of the time is "could not have moved", not a pass.** Both checks are read whether or not the main planted check passes; they are not the answer.

**Verdict.**
- **Can't see it:** F under 10, or points a throw found under 60%. The real number stays closed.
- **Held:** range above zero and both checks read zero (and could have moved). Wording: "a worse planned rush costs the same backs points".
- **Goes together:** range above zero, a check moved or could not have moved.
- **Failed:** the range's top is under +0.015.
- **Unclear:** anything else.

**How strong a hidden cause would have to be:** the bottom of the range, in points a throw per step of predicted rush, is what something tied to the habit and to the throw would have to add to erase it. Reported beside any range that clears zero.

**Odds (from the row, unchanged):** 45% both checks read zero; 35% the planted check passes; 0.015 points a throw (80% -0.02 to +0.05).

## Test 2: I1680, the top rusher ruled out before kickoff

- **Top rusher:** one per defense-season, chosen from before the season: among front men on its week-1 roster with 150 or more pass snaps last season, the highest rush value. 2017-2024.
- **Out:** on the team's roster or report that week as inactive, reserve, suspended, out or doubtful, and no defensive snap. **With:** he played a snap. Other games, and games after he left the team, are dropped. The last regular-season week is dropped (teams rest men by choice).
- **Unit:** plays. **Held:** defense-season; the opposing offense's points a throw in its other games that season; home; down, distance, field position, score, clock.
- **Two forms:** (a) same defense-season **and same defensive backs**, only groups that have both kinds of game; (b) same defense-season only, the simple one. **Which decides:** the one with the higher found share in the planted check.
- **Planted:** 200 copies that deal the "out" flag to random games of the same defense-season (same number of games), +0.02 points a throw added to those. Grouped by defense-season and by game.
- **Fake date:** the game before each missed spell is called "out", the real missed games dropped. Must read zero.
- **First stage:** rush rating and hit-or-sack with and without him.
- **Verdict.** **Can't see it:** found under 60%. **Held:** range above zero, the rush is worse without him (range past zero) and the fake date reads zero: "goes together" with his absence being announced, since injuries are not handed out at random. **Failed:** top under +0.02. **Unclear:** anything else.
- **Odds (from the row, unchanged):** 30% the planted check passes; if seen, 70% the secondary gives up more; 0.02 points a throw (80% -0.02 to +0.05).

## Test 3: I1731, a rusher hurt mid-game (Claude's own design)

A front man the play-by-play names as injured on a play, who then misses snaps: nobody chose the moment. It is the reversal design when he comes back.

- **Treated plays:** after the injury play, while he is off the field, to the game's end. Compared with the same game's other plays under the held list above.
- **Instrument, two forms:** simple, 1 while such a man is off; sized, his value less last season's 25th percentile, summed over the men off. **Which decides:** the larger first-stage F.
- **Planted:** 200 copies with each injury moved to a random play of a random game of the same defense-season (same number of plays missed, capped at the game's end), the planted size times the real first stage added. F under 10 or found under 60%: can't see it.
- **Must read zero:** shotgun; and the six snaps **before** the injury play (points a dropback), since nothing has changed yet.
- **Verdict:** as test 1.
- **Odds, Claude, 2026-12-29 (before any count of events):** 20% the planted check passes; if seen, 65% the backs give up more; 0.015 points a throw per step (80% -0.03 to +0.06).

## Method sources (checked 2026-12-29 by search, abstracts only)

- [Goldsmith-Pinkham, Sorkin and Swift, "Bartik Instruments" (AER 2020)](https://www.aeaweb.org/doi/10.1257/aer.20181047): a predicted-dose instrument rests on its shares, here the habits.
- [Borusyak and Hull, "Non-Random Exposure to Exogenous Shocks" (Econometrica 2023)](https://www.nber.org/papers/w27845): when exposure isn't random, subtract or hold the expected instrument. Here the parts of the habit that come from time in the game are held (drive number, snaps so far, quarter) and the comparison is inside one game.
