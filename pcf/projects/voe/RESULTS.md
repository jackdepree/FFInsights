# Results: VOE, value over expected (`voe`)

**Date:** 2026-12-06 · **Brief:** [BRIEF.md](BRIEF.md) · **MLflow experiment:** `voe` (attempt `1ac8bb36ae324e7fb24a2ab84b54a9e6`; the first attempt `d0c4de97e11e47ddb781082f450f3434` had the unit term unflagged and was replaced by this rerun, decision 0075; rerun for decision 0076 is this attempt; 0075's was `c5f96e645dab4e7a9afb5ed2764c7d21`) · **Champion:** none registered (the output is a values table, not a model object; decision 0072 call 24) · **Report:** [`build/report.txt`](build/report.txt), gains per season in [`build/gains_per_season.csv`](build/gains_per_season.csv)

> **Known mistake, found 2026-12-25 (F1129); fixed in the code the same day, the published table not rerun yet:** the run-defense value counts tackles for loss on every play, sacks included, over run plays only (`values.py`, `job_tables`). About half its credit is from pass plays. On runs only, run defense repeats 0.27, not 0.55, and defense gains +4.56% (+1.15 to +7.96), not +6.14%. Offense is unaffected. See [`IDEAS_REVIEW.md`](../player-or-team/IDEAS_REVIEW.md).

## In short
Credited job values, measured against the position group and pooled over three seasons, carry to a team's next season: a roster sum gains **+11.85% on offense (90% +4.9 to +18.7) and +6.14% on defense (+2.3 to +10.2), +9.00% both sides together (+4.4 to +13.5)** over last season's team rate on 2019-2024, and beats every one of 20 shuffled copies (their best +1.1% and +0.2%). Defense's jobs follow the player (rush repeats 0.72, movers keep 94%). The earlier seasons (2017-2018) tie without a reversal (+1.4% together, -10.0 to +11.9). All four of the CEO's open hunches (H179-H182) failed: a lineman's value, and coverage as free data can state it, are the team's.

**Against the frame** (the brief's "What we expect": a relay team's split sheet): the roster-change test landed at +9.0% against the +8% expected, with defense above zero as expected, and job values repeat 0.37 to 0.72 (expected 0.4 to 0.75): all one line. What went against it, in detail:
- **The unit term didn't earn a place in the offense sum, and the CEO's final call is to publish it but leave it out of the total (decision 0076, "Spot-check" below).** The frame said offense keeps a unit term for the handoffs. On 2019-2024 it ties beside pooled jobs (+0.94 points, -3.9 to +5.8); on 2017-2018 it adds +7.7 (-0.1 to +16.3). It is published, not summed (decision 0073); the CEO briefly put it in the sums (0075) and, after the spot-check, took it out again (0076).
- **The handoffs aren't the linemen's.** The frame expected linemen to show up through the unit. Credited to each lineman (by gap and direction, or evenly), their values repeat 0.23 to 0.31 but movers keep about nothing, and adding them to offense loses 2.6 to 4.1 points (intervals below zero).
- **Coverage adds nothing to the sum** (-0.17 beside rush and run defense) though its values are the most player-owned (movers keep 95%).
- **QB and back values don't follow a mover** (kept 2% and -9%): they are the offense's. They carry the offense gain through who plays, and the roster-change test counts who actually played (F14's confound, checked below).

**Scorecard:** report above · **Vault:** not opened (this build's session rules keep 2025 closed; the brief says it opens once at the end, the CEO's call) · **Versions tried:** 6 rungs and 5 variants, every one reported.

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal over a shuffled null | Beats all 20 shuffles on both sides (offense real +11.85% against best +1.10%; defense +6.14% against best +0.22%; null means -2.8% and -1.6%) |
| Beats the baseline (no noise) | Beats last season's team rate on both sides on 2019-2024; defense's interval above zero. Beyond the share of plays by returning players: offense +10.53% (+3.2 to +17.7), defense +4.90% (+1.2 to +8.4) |
| Earlier-seasons check (2017-2018) | No reversal; a tie on both sides (offense -1.10%, -21.9 to +18.5; defense +3.91%, -6.5 to +12.0; together +1.41%, -10.0 to +11.9). **Not met if the brief's test is read to need defense's interval above zero there** (64 team-seasons a side): the CEO's call |
| Calibration and range coverage | **Not done:** the 80% ranges on `points` describe a value's own uncertainty (a conservative spread), not a forecast; no coverage test was written (listed below) |
| Leakage | Point-in-time by construction (each value uses seasons up to its own; the situation and smoothing models fit on earlier seasons; unit test plants a future shift and shows an earlier season's expectation doesn't move); `data.build` refuses 2025. The package's stacked leakage checks apply to forecasting experts and aren't run on this table |
| Football sanity | 2024's top pass rushers Hendrickson, Bonitto, Garrett; top run defenders Garrett, Hendrickson, Greenard, Watt; QBs Lamar Jackson, Goff, Tagovailoa on top and Watson, Howell, Levis at the bottom; receivers Kittle, St. Brown, A.J. Brown. Defense has the right sign (a pass rusher above average is positive). The CEO's review is pending |
| CEO spot-check | Done 2026-12-06 on the unit term: it repeats (a trait) but adds +0.94 (-3.94 to +5.81) beside the jobs and is the team's rating in disguise (r 0.87); the CEO: publish it, leave it out of the total (0076). See "Spot-check" |

## Hunch verdicts
Odds were written before the run (`HUNCHES.md`, `BUILD_BETS.md`). All four were read as worded.

| # | Hunch | CEO / Claude | Verdict | Evidence |
|---|---|---|---|---|
| H179 | Targets against a defender, over the receiver's usual share, show poor coverage | 60% / 40% | **Failed** (a stand-in: free data names no covering defender) | The share form repeats 0.03 (movers 0.01); the depth form 0.18 (movers 0.02); added to the shipped defense: -0.61 (-1.52 to +0.21) and -3.13 (-5.41 to -1.11) points |
| H180 | Each lineman by simulation on and off the field | 40% / 25% | **Failed** (ridge play model's four cells; a tree version isn't built) | The expected cell adds -0.18 (-2.98 to +2.53) points beside the shipped offense, the realized cell -4.83 (-8.17 to -2.11); credited by run credit, a lineman repeats 0.31 but movers keep -4% |
| H181 | Where the ball goes is the defense's error | 60% / 45% | **Failed** | The zone rate repeats 0.35 for stayers 0.46 but 0.02 for movers; adds -3.03 (-5.43 to -0.93) points |
| H182 | A run's gap and direction credit the lineman at that spot most, and this credit follows the lineman better than even or role splits | 70% / 30% | **Failed** | Movers' kept share: even -4% (-34 to 29), 50-50 -5% (-48 to 31), 80-20 +15% (-34 to 72); intervals overlap; more weight on the gap lowers the repeat (0.31, 0.28, 0.23). Real? No. Pays? No (-2.6, -3.5, -4.1 points) |

**Real but doesn't pay** applies to none; every one fails on both counts. The honest read is the constraint the brief gave: free data names no covering defender and linemen play together about 95% of snaps. The stand-ins say nothing about what a better data source would find (charting, tracking).

## Terms
- **Job value:** a player's shrunk rate on the outcome credited to his job over his position group's rate (defense) or on smoothed EPA (QB, back, receiver); `points` is its expected-points value a chance.
- **The shipped sum:** a team's roster value for a side: the sum over its players of snap share times last season's job value, for the shipped jobs.
- **Share kept:** how much of a value's season-to-season repeat survives a change of team (movers' repeat over stayers').
- **Smoothed EPA:** each play's EPA replaced by its expectation given the parts credited to a group (decision 0072 call 3).

## Findings
| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F440 | Credited job values carry to a team's next season: offense (pooled QB, back and receiver values) +11.85%, defense (rush and run defense over the position group) +6.14%, +9.00% together, and beat every shuffled copy | `voe` run d0c4de97, report "ladder, second step" and "shuffled null" | strong on 2019-2024; weak on 2017-2018 (a tie) | team-seasons, both sides, 2019-2024 |
| F441 | Defense's job values follow the player: pass rush repeats 0.72 (movers keep 94%), run defense 0.55 (77%), coverage 0.36 (95%) | report "Do the job values repeat" | strong | DL, LB, DB, 2016-2024 |
| F442 | Offense's QB and back values don't follow a mover (kept 2% and -9%; repeat 0.40, 0.47); receivers' do (kept 91%, repeat 0.37) | same | strong for QBs and backs (33 and 47 movers); suggestive for receivers | offense |
| F443 | Measuring a defender against his position group's rate, not the league's, is the step that makes defense carry (+3.53 points over jobs only, +1.27 to +5.99); pooling three seasons is what makes offense carry (+5.44, +1.99 to +8.86) | report "each addition against jobs only" | strong (rebuilt with the earlier-seasons smoothing) | both sides |
| F444 | The unit term (offensive plus-minus) and the nearer offensive jobs tie beside pooled jobs on 2019-2024; the unit term is +7.7 (-0.1 to +16.3) on 2017-2018 | same, "second step" | suggestive; the unit term is the build's open call | offense |
| F445 | Replacement level (a new player at his group's 25th percentile) adds +0.8 (offense) and +1.9 (defense) points, but nothing beyond the share of plays by returning players (-0.07 and -0.01): it counts who is new | report "backlog" | strong | the roster-change test (L6) |
| F446 | A lineman's value is his line's: run credit by gap and direction repeats 0.23 to 0.31 but movers keep -5% to 15% with intervals spanning 0 to 70%; adding linemen's values to offense loses 2.6 to 4.1 points | report "H182 and I456" | strong (126 to 149 movers a scheme) | OL, all schemes |
| F447 | The ladder stops at least squares: the lasso ties (-0.83 and -0.91 points, intervals reach above 0), boosted trees lose (-6.66 and -9.36) | report "rung variants" | strong | the roster-change fit (about 60 team-seasons a side per window) |
| F448 | Coverage values add nothing to the defense sum (-0.17 points with it); the simpler two-column defense (+6.14%) ships | report "rung variants", I482 | suggestive (a tie) | defense |
| F449 | The in-season edition (values as priors, spread over participation-live's on-field chances) keeps about two thirds: offense +6.08% (0.0 to +11.3), defense +3.77% (-0.5 to +7.5), 5.8 and 2.4 points below the true map | report "The in-season edition" | strong | 2019-2024 |
| F450 | Targets against a defender, over the receiver's usual share, don't repeat (0.03); the depth of targets does (0.18) but isn't the defender's (movers 0.02); the zone rate repeats 0.35 and is the scheme's (movers 0.02) | report | strong | DB, LB |
| F451 | Smoothing fit on earlier seasons only gives the same shipped result as the exploration's other-seasons fit within noise: the look-ahead wasn't carrying the job values | I453's rebuild, report ladder | suggestive | outcomes |
| F452 | A cross-fitted on/off effect for rotating players (backs, receivers, tight ends, defensive line, linebackers) repeats 0.07 at best on EPA and adds nothing to the shipped sum (offense -0.34, defense -2.49 points); the plain on-off ties it | report `n9_i77` | strong on 2019-2024 (defense's +8.8 on 2017-2018 is one window) | rotating groups |
| F453 | 1,381 long absences sized by synthetic control don't follow the absent player's earlier rating (QB +0.11, -0.07 to +0.30; pooled 0.00) | report `n9_i78_i82` | suggestive for QBs (72 events), strong pooled | all groups |
| F454 | The snap miss (playing time over what share, value, health and a move predict) adds nothing to next season's value (best TE +0.66, -0.85 to +2.12) or to the shipped sum (+0.48, -0.71 points), and reverses on 2017-2018 | same | suggestive | all groups |
| F455 | A plain before-and-after sizes QB and back absences with r +0.37 and +0.35 against the earlier rating, where synthetic control gets +0.11 and +0.16; unchecked whether it is regression to the mean (a good team's level falls back) | same | suggestive, unexplained | QB, RB |

## The ladder
| Rung | Method | Result vs the rung below | Takeaway carried forward |
|---|---|---|---|
| 0 | Last season's team rate | — | the yardstick |
| 1 | Jobs only, league rate, smoothed EPA | offense +6.41% (1.6 to 11.7), defense +2.45% (-1.4 to 6.4) | defense's interval spans 0: the position group is next |
| 2 | Each addition against jobs only: pooled (offense +5.44, beats), over the group (defense +3.53, beats), unit term (+3.75, ties), nearer jobs (+0.75, ties) | R4 = pooled offense, group-rate defense | collinear offense columns: keep fewer |
| 3 | R4's rest against R4: unit term +0.94, nearer -2.20, both +1.34, defense pooled +0.45 (all tie) | stops: R4 ships | |
| 4 | Lasso on R4's columns (inside the folds) | ties (-0.83, -0.91) | simpler least squares ships |
| 5 | Boosted trees (depth 2) on R4's columns | loses (-6.66, -9.36) | the ladder stops |

## Where it misses
Not applicable as a forecaster; the roster-change test's team-season errors weren't run through `pcf.validation.misses` (listed below).

## The case against
- **Two windows disagree about what the offense needs.** On 2019-2024 pooled jobs alone carry offense (+11.85%) and the unit term ties; on 2017-2018 jobs alone are -1.10% (-21.9 to +18.5) while adding the unit term and nearer jobs gives +13.16% (-0.8 to +27.0). The ship set follows the 2019-2024 ladder; a reader who weights the earlier seasons would ship the unit term (decision 0073).
- **The test counts who actually played.** It uses this season's snap shares, so a rating gets credit for knowing who the new and departed players are. The new-player check removes the share of returning players from the baseline and the shipped columns still clear on both sides (+10.5%, +4.9%), but not the share of snaps going to rookies and backups by name.
- **Few team-seasons.** About 190 team-seasons a side on 2019-2024 and 64 on 2017-2018; per-season gains swing (offense 2019 +3.0 to 2021 +23.4; defense 2022 -4.1 to 2024 +18.0, a season that carries a good part of the defense gain). Defense's gain is +18.0% in 2024 and below zero in 2021 (-0.3) and 2022 (-4.1), so a good part of its pooled gain is one season.
- **The offense values are largely QBs and backs the player-level evidence says don't travel** (kept 2% and -9%): they predict because they name who plays and the team's offensive identity, not because a mover keeps his value. A downstream model must not read them as "this player brings this value."
- **A conservative interval, uncalibrated.** `sd` includes players' true spread, so ranges are wide; no coverage test.
- **Ties decided by a rule I wrote.** Coverage and the unit term are dropped by rule k's tie, on intervals that mostly include a positive gain.
- **One yardstick.** Every gain is the team's EPA over expected, one number a side; downstream boards (player opportunity, the crude forecaster, team-strength's margin, I459) are not scored.

## Pitfalls
- A build that "reproduces" the exploration must rebuild the smoothing on earlier seasons; the exploration's was fit on all other seasons.
- Polars' `fill_null(0.0)` casts an integer `season` column to float and breaks the next join.
- Pooling pads rows for seasons after the data; filter them (the vault).
- `back` credits any rusher, so quarterbacks' carries sit in it (Josh Allen tops 2024's list).
- Zone and target means must be taken within position, not group (a first version made the zone rate a position label, repeat 0.97).

## Not looked at
I459 (team-strength is parked), I460 (age-adjusted values), a tree-model knockout for H180, roles from roles-archetypes in place of position labels, the vault, a coverage test for the ranges, the misses lenses, per-play live values, the pass-and-run split of the lineman unit, win-probability units, I77, I78, I82 (N9), I81 and I416 (N8), I97, I98.

## Could be improved
1. The unit term decision (both windows, then a ruling): a combined 2017-2024 score would settle it.
2. Chart data (FTN is read in participation-late): a covering defender or a blocker id would let H179 and H180 be tested rather than stood in for.
3. Roles in place of positions as the credit group (the CEO's "roles first").
4. A calibration test for the ranges.

## Don't redo
- Linemen's credit by gap, direction or evenly on EPA: it is the line's. Reopen only with a data source that names blockers.
- Double machine learning, synthetic control and the snap miss on VOE's data (F452-F454): all closed.
- Plus-minus on defense and the outcome smoothing's look-ahead: both closed (F443, F451).
- The new-player share as replacement level (I458): it is the share.

## Interface card
| | |
|---|---|
| **Inputs** | `play.pbp`, `player_play.on_field` (retrospective view), 2010-2024 plays and 2016-2024 on-field map; participation-live's history (run `6f13a569…`) for the in-season edition |
| **Outputs** | `outputs/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet`: player-season per job (qb, back, receiver, rush, cover, run_d, unit, line): `value`, `points`, `sd`, `q10`, `q90`, `chances`, `shipped`, `team`, `group`, `as_of`, `train_end`, `cadence`, `use_in` |
| **Level of detail** | player-season, per job; team sums by snap share |
| **Interval** | 2016-2024 |
| **Cadence** | retrospective; the in-season edition spreads the same values over on-field chances |
| **Known at** | the day after the Super Bowl, for the whole season |
| **How to use it** | As last season's prior (`use_in`). Sum shipped jobs by snap share. Defense's rush and run_d follow the player; QB and back values describe who plays. Don't use a lineman's value as his own. The `unit` rows are published, not summed (`shipped = false`, decision 0076), and are the offense's rating carried forward, correlated 0.87 with last season's team rate: don't add them to a model that already carries it |
| **Feeds** | team-strength's missing units (receivers, backs, rushers, run defense), player opportunity, fantasy projections |

## N9 folded in (I77, I78, I82; the CEO's call, 2026-12-06)
Code: `src/pcf/experts/voe/n9.py`; reports `build/n9_i77.txt`, `build/n9_i78_i82.txt`. Odds were committed first (`BUILD_BETS.md`, "N9 folded into this build"). All three are point-in-time; the 2025 vault stayed closed. **None of the three changes what ships.**

| Idea | Claude's odds (before) | Result | Verdict proposed |
|---|---|---|---|
| I77 double machine learning for rotating players | 40% repeats 0.15+ for a group on EPA; 60% ties plain on-off; +0.3 added (80% -2 to +2.5) | On EPA the best repeat is 0.07 (TE, -0.00 to 0.15), plain 0.08 (RB); movers' share swings from -2647% to +886% (too few movers to say). Added to the shipped sum 2019-2024: offense -0.34 (-0.96 to +0.25), defense -2.49 (-8.85 to +4.23); shuffled copies' max +0.41 and +1.36. Over the plain on-off: +0.23 (-0.37 to +0.82) offense, -1.17 (-5.52 to +3.26) defense. 2017-2018: offense -0.01, defense +8.84 (+3.47 to +14.48) | **Killed as a forecast** (the plain on-off is the simpler and ties). Claude's 60% tie held; the 40% repeat missed on EPA |
| I78 synthetic control for each long absence | 40% QB r +0.3 or more with the earlier rating (80% range -0.2 to +0.5); 15% other groups | 1,381 events (QB 76, RB 58, WR 239, TE 93, DL 219, LB 262, DB 434). Loss against earlier rating: QB +0.11 (-0.07 to +0.30), RB +0.16 (-0.10 to +0.39), all others -0.09 to +0.07; pooled 0.00 (-0.05 to +0.05); halves -0.04 and +0.04 | **Killed as worded.** The plain before-and-after does better (QB +0.37, RB +0.35) but see the new idea I488 |
| I82 playing time as the coaches' read | 20% adds clearly for a position; +0.0 in the sum (80% -1.5 to +1.5) | Gain over his own value, walk-forward 2018-2023: no position's interval clears 0 (TE +0.66 (-0.85 to +2.12), LB +0.60 (-0.39 to +1.68), QB -0.92, RB -0.97). As a column: offense +0.48 (-1.50 to +2.34), defense -0.71 (-2.37 to +1.04); 2017-2018 offense -3.84 (-6.57 to -0.78) and defense -2.68 (-3.88 to -1.47), a reversal | **Killed** (a reversal on 2017-2018 would block it anyway) |

How each was built (decision 0074): I77's cells are team-season by pass or run by down by a distance band, folded by game (4 folds), the shrunk value A/(B+300); the plain version has no cells and no cross-fit. I78's donors are other teams' same-side games on the same weeks, weights non-negative summing to one fit on the 16 games before; events are a starter with 0.5+ of his side's plays over the 6-8 games before, then under 5% for 4+ straight games (within a season). I82's miss is the snap share less a walk-forward least-squares prediction from last season's share, his value, games played (last and this season) and a team change.

Where the plain version does better. The plain on-off difference on first downs repeats for backs (0.27, 0.18 to 0.35), receivers (0.18) and tight ends (0.20), and movers keep 66-70%; yet adding it to the sum loses (offense -0.78, -1.47 to -0.07). It repeats because it names a role, which the shipped sum already counts by snap share.

Nothing here moves a shipped number. The case against below is unchanged except for one line (the rotating groups are untouched by VOE's sum).

## Spot-check: offense's unit term (the CEO's ask, 2026-12-06)
Code: `src/pcf/experts/voe/spot.py`; report `build/spot_unit.txt`. The charter's three asks: the rows, the alternative, what would change the answer.

**What it is.** A player's ridge plus-minus: for every play, the sum of the eleven offensive players' effects is fit to the play's smoothed EPA over expected, one fit a season, shrunk toward half of last season's value (ridge 10,000). The team's term is the sum, over the players it actually used, of (his snap share x his last-season term). It is in points per play (shown per 100 plays); it spreads across team-seasons with sd 2.7 points per 100 plays, against 8.5 for last season's team rate.

**Verdict in one line.** The term is a real, player-owned measure, but beside the job values it adds almost nothing: it is a second copy of last season's team rating and of the QB's value. The CEO's final call is to publish it but leave it out of the total (decision 0076); the with-term numbers below are the cost of the alternative.

**1. What it carries.** Roster-change test, offense, points are of last season's error (90% from resampling teams):

| | with the term | players' terms only | added |
|---|---|---|---|
| 2019-2024 | +12.79% (+6.1 to +19.1) | +11.85% (+4.9 to +18.7) | **+0.94 (-3.94 to +5.81)** |
| 2017-2018 | +6.58% (-11.4 to +24.1) | -1.10% (-21.9 to +18.5) | +7.68 (-0.09 to +16.27) |
| The term alone, no job values | +9.03% (+3.6 to +14.5) | | |

It carries **7% of the with-term gain**. Both sides together: +9.47% (+5.6 to +13.5) with it, +9.00% (+4.4 to +13.5) without.

| Season | with / without / added over without (90%) |
|---|---|
| 2019 | +13.7 / +3.0 / +10.77 (-4.09 to +28.20) |
| 2020 | +13.2 / +23.2 / -9.97 (-28.93 to +3.92) |
| 2021 | +32.8 / +23.4 / +9.43 (-5.16 to +20.59) |
| 2022 | +11.3 / +11.5 / -0.21 (-13.15 to +12.25) |
| 2023 | -2.4 / +10.6 / **-12.99 (-24.00 to -3.99)** |
| 2024 | +13.9 / +3.2 / +10.65 (-0.79 to +18.76) |

Three seasons up, three down, one season (2023) clearly below zero. Leaving one season out moves the added points between -1.39 and +4.53. **Against 20 shuffled copies** of the term the real added +0.94 is below the best copy (+1.80; mean -1.04): the term on top of the jobs does not beat its own null.

**2. The rows** (team-seasons, term in points per 100 plays; last season's rate in points per 100 plays over expected):
- Largest: SF 2024 +7.94 (rate before +16.3), KC 2019 +7.89 (+23.3), KC 2023 +7.49 (+16.5), ATL 2017 +7.48 (+18.6), BAL 2020 +7.47 (+21.8), NO 2018 +6.91 (+10.4). Football sense: all returning an elite offense (Mahomes after his MVP year, Matt Ryan after his, Lamar after his, Brees, the 2023 49ers).
- Smallest: IND 2023 -4.56 (-16.6), LA 2017 -4.28 (-21.3), ARI 2019 -4.16 (-23.2), NYJ 2021 -4.10 (-12.2), DEN 2021 -4.09 (-8.8), CAR 2022 -3.99 (-13.4). Football sense: the worst offenses of the year before (2018 Cardinals, 2016 Rams, 2022 Colts).
- It makes football sense, and that is the finding: **the ranking is last season's rating.** It cannot see a coach change: the Rams' 2017 term was the league's second lowest and they were +5.5 (a play-caller change), the 2019 Cardinals' -4.2 became +0.9. Players with the largest terms are Chiefs 2018 and 2022 and Ravens 2024 skill players; the smallest are Cardinals 2018, Rams 2016, Browns 2024 (gsis ids in the report; free data gives no names without a join).

**3. Does it repeat?** `pcf.validation.consistency` on the on-field sum of the term: season to season r 0.58 (0.50 to 0.64), a **trait**; the team's own EPA rate repeats 0.38 (0.29 to 0.47). (Its week-to-week 1.00 is the roster staying put, not evidence.) Player level, repeat and share kept: QB 0.72 (70%), RB 0.65 (87%), WR 0.66 (77%), TE 0.63 (81%), OL 0.64 (93%). So it is consistent and follows a mover, more than any single job value does. A consistent measure is kept (the charter); the question is only whether it adds.

**4. The alternative: is it the team's rating or volume in disguise?** Largely. Correlation of the term's team sum with last season's team rate **+0.87** (volume +0.10, pass rate -0.16). Added to jobs the alternatives give: the team's rate two seasons back -0.53 (-1.59 to +0.54); last season's volume and pass rate -3.39 (-5.82 to -0.99); the unit term +0.94 (-3.94 to +5.81). The term added to jobs plus volume, pass rate and the rate two seasons back: **-0.02 (-5.12 to +5.00)**: nothing left once the team's rate history is in.

**5. Double counting.** Yes, on the plays that credit the QB. At player level the term and the job value agree: QB +0.88 (385 player-seasons), back +0.54, receiver +0.54. At team level the three job sums explain 67% of the term's variance, and in a pooled 2019-2024 fit adding the term cuts the QB column's weight from +0.36 to +0.27 and the back's from +0.30 to +0.26, while the weight on last season's rate swings from -0.11 to -0.32 (the term takes over its role; R2 0.274 to 0.298). The ridge shares a good QB's plays among the other ten players, so the same yards are credited to him twice (once in his job value, once split in the term). Not separated: refitting the term on plays net of the credited players' EPA, the check that would size the overlap exactly.

**What would make us drop or shrink it** (named now, before any further data): any one of: (a) the term's added points on the seasons VOE has not seen (2025, when the vault opens) fall inside -2 to +2 again, or the interval sits below zero as in 2023; (b) a refit of the term on plays net of the credited QB, back and receiver (the overlap check above) loses its 2017-2018 gain; (c) a downstream model that already carries last season's team rating shows the term at coefficient zero (item 4: -0.02 now). Shrinking: weight it at a half in the sum if (a) is half met.

**Does anything change what ships?** No. The CEO first put the term in the sums (decision 0075), then, after this spot-check, said "publish it but leave it out of the total" (decision 0076). So `shipped = false` for the `unit` rows and offense's sum is pooled QB, back, receiver only (+11.85%, 90% +4.9 to +18.7; both sides +9.00%), as the tie rule would have it. The with-term figures above (+12.79%, +9.47%) show what including it would have meant. A downstream model that wants the term should read it as "the offense's rating carried forward", not as separate player value; the interface card says so.

## CEO's answers, 2026-12-06 (decisions 0075, 0076)
1. Unit term: first "I think we can definitely include the unit term into the total." (0075); then, after the spot-check, **"publish it but leave it out of the total" (decision 0076, final)**. Published, not summed.
2. 2017-18 tie: "I think the 2017-2018 tie is enough to ship."
3. Vault: "Keep the vault closed."
4. Linemen: "Yes we can accept that linemen's value is his lin's, but we will investigate this in the future outside of this build." Accepted for this build; linemen are future work outside VOE.
5. Technical calls 0072-0074: "No vetoes."
6. N9 folded in (answered earlier); I488 stays an open idea with odds, homed in a future batch, not run.

## Open questions for the CEO
None from the build. Open for later: I488 (is the plain before-and-after absence size regression to the mean?), blocker or pass-protection charting for linemen (outside VOE), the vault, and the overlap check in the spot-check (refit the unit term on plays net of the credited QB, back and receiver).
