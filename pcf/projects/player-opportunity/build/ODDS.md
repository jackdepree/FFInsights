# player-opportunity's build: the odds, written before any result

> Written 2026-11-30, before the build ran anything. Nothing here is changed after a result; results go in `RESULTS.md` beside these lines. Sizes are a middle and an 80% range (W15), shaped by what's tested (W19: a method on the same data gets a low end below zero; a new column of information gets a high end at least twice its middle). Gains are shares of the simpler side's squared error unless named otherwise.

## The ladder (the brief's B1-B8, copied unchanged from `BRIEF.md`, "The build's odds")

| # | Bet | Odds | Size |
|---|---|---|---|
| B1 | Rung 1 (snaps × opportunities per snap × team plays) beats his last-8 counts on next game's opportunities | 65% | +0.6% (80% −0.2% to +1.5%) |
| B2 | Rung 1's opportunities per snap count on the receiving board beside participation | 80% | +0.7% (80% +0.2% to +1.4%) |
| B3 | The same on the rushing board | 80% | +1.1% (80% +0.3% to +2.2%) |
| B4 | Rung 2 (the line and the opponent) clears rung 1 on next game's carries | 60% | +0.8% (80% −0.2% to +1.8%) |
| B5 | H145's chain counts on the rushing board without the leak | 55% | +0.4% (80% −0.2% to +1.0%) |
| B6 | Rung 3 (designed and undesigned apart, with the two-game lag) clears rung 2 on receivers' and tight ends' targets | 40% | +0.15% (80% −0.15% to +0.5%) |
| B7 | The 80% ranges cover 75-85% for every position | 65% | |
| B8 | A rung reverses on 2013-2015 (W14's block) | 10% | |

**Added before any result (Claude, 2026-11-30):**

| # | Bet | Odds | Size |
|---|---|---|---|
| B9 | Each shipped rung beats all 19 copies of its new input (shuffled among players of the same position in the same week) on its own target | 90% | |
| B10 | The FTN two-game lag costs rung 3 at least half of its gain (rung 3 with the latest two reads, a leak used only to price the lag, against rung 3 as shipped) | 45% | |
| B11 | The unconditional forecast (× the chance he plays) beats the given-he-plays forecast on every rostered row | 95% | |

## The backlog (each idea's row odds stand; the build form's odds where the form is new)

| Idea | The build's form | Odds | Size |
|---|---|---|---|
| I5 | Rookies improve in their first season: rung 1's mean miss for rookies after their 8th game is clearly positive (under-forecast) on next game's opportunities; a rookie-only recency weight fixes half of it | 35% the miss is clear; 20% the fix clears on rookies' rows | +1% of rookies' squared error (80% −0.5% to +3%) |
| I138 | `active` recalibrated on listed rows (Questionable, Doubtful, Out; the walk-forward logistic N1 graduated), used as the chance he plays in the unconditional forecast | 65% it clears on listed rows' opportunities | +2% of listed rows' squared error (80% 0% to +5%); all rows +0.1% (80% −0.05% to +0.3%) |
| I51 | The chance the last starting QB starts, as an input to the team's targets beside the line and the opponent | 30% clear on team targets; 20% it carries to players' targets | +0.3% (80% −0.2% to +1.0%) |
| I220 | A walk-forward off-bye correction of participation's snap share by starter and backup | The row's: 35% clears on off-bye rows | The row's: about −0.5% of their range score (80% −0.1% to −1.5%) |
| H135 | (The CEO's hunch; Claude's 40% on the claim as worded, its row) the heaviest-used third of starters gain at least 1 point of share more off a bye than the lightest third | The row's: 40% | The row's: 80% 0.3 to 2.5 points |
| I183 | The defense's adjusted faced pass rate over expected, as an input to the team's targets at rung 2 | 45% clear on team targets; 25% it carries to players' targets | +0.5% (80% −0.3% to +1.5%) |
| I252 | I183 spot-checked again: earlier seasons, both halves of the season, per season | The row's: 70% earlier seasons; 55% both halves | The row's: +1.5% (80% −0.2% to +3.0%) |
| I189 | k by role (roles-archetypes' coarse role) for rung 1's pull, against k by position | 35% clearly better on next game's targets | +0.1% (80% −0.1% to +0.4%) |
| I213 | The season trend in the team's carries at rung 2 | 55% clear on team carries | +0.3% (80% −0.1% to +0.8%) |
| I214 | Environment's two play-mix taxes (weather, schedule) as inputs to the team's volume at rung 2 | 35% the weather part clears on team volume; 20% the schedule part does | +0.3% (80% −0.2% to +0.8%) |
| I215 | The tax on the receiving board: graduates only if it clears on 2022 on (decision 0063, call 16) | 25% it clears on 2022-2024 | +0.1% (80% −0.1% to +0.3%) |
| I253 | The row's two reads | The row's: (1) 45%; (2) 30% | The row's |
| I257 | Plain shrinkage toward the position mean (with the walk's recency weight) against the smoother | The row's: 60% they tie | The row's: the smoother's edge +0.2% (80% −0.3% to +0.6%) |
| I258 | H144's chances with this season's role | The row's: 25% ties or beats the counts in place of them | The row's: beside them +0.4% (80% −0.2% to +1.0%) |
| I259 | `score_input`'s coverage check flags the void frame and passes the fixed one | The row's: 90% | |
| I246 | qb-talent's rung 2 next-game rate on the passing board beside participation, by season, 19 copies | The row's: 65% clear and beats the copies | The row's: +1.0% (80% +0.2% to +2.0%) |
| I191 | Confirming the graduate flagged small: usage momentum on the rest-of-season rushing board, beside participation and beside rung 1's opportunities per snap | 35% it counts again | +0.2% (80% −0.1% to +0.5%) |
| I203 | Confirming the graduate flagged small | Not run here: the brief holds it for the second round (next season); a re-run of N2's script on the same rows can't confirm it | |

## Pass rules (written before any result)

- **A rung ships** if it beats the rung below on its own target (next game's targets, carries or opportunities, as its row names) with a 90% interval above zero (team-seasons resampled, 1,000 draws), beats all 19 copies of its new input, and doesn't add noise to the range score. The tie goes to the simpler rung (rule k).
- **An input counts on the yardstick** by `score_input`'s rule: the 90% interval clears zero and the gain beats all 19 copies.
- **An idea graduates** by its row's rule. A gain carried by one or two seasons graduates flagged small (W13). A weather input graduates only if it clears on 2022 on.
- **The earlier-seasons check (W14):** rungs 1-2 are scored on 2014-2015 (snap counts start in 2013; 2013 is only history). A reversal (interval below zero) blocks shipping; a tie is reported.
