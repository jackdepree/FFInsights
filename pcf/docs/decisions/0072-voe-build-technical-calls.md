# 0072: VOE's build, its technical calls

**Date:** 2026-12-06 · **Decided by:** Claude (technical calls, for the CEO's veto) · **Project:** `voe` (the build of the agreed brief, `projects/voe/BRIEF.md`, agreed 2026-12-04) · **Vetoes:** none yet (the CEO reads this before the merge) · **Run:** MLflow attempt `d0c4de97e11e47ddb781082f450f3434`; history `outputs/voe/d0c4de97e11e47ddb781082f450f3434/history.parquet`

## What ships, and how it's read

1. **A saved player-season history, not a forecasting expert** (decision 0048's way, as skill-over-expected): rows keyed `gsis_id, season, job`; `value` (shrunk, per chance, in the job's outcome), `points` (expected points per chance), `sd`, `q10`, `q90` (80%), `chances`, `team`, `group`, `shipped`, `as_of` (the on-field map's known-at, the day after the Super Bowl), `train_end`, `cadence` = retrospective, `use_in` (season + 1). Every value for season s uses plays up to season s only. Seasons 2016-2024; pooling pads later seasons, which the table drops (the vault stays closed; `data.build` asserts no season after 2024).
2. **Read through the gateway,** a retrospective view at the end of time, one season at a time; plays 2010-2024 (the situation model needs the six seasons before 2016), on-field map 2016-2024. Cached in `<interim>/voe/`.
3. **Outcomes, point-in-time.** The situation's expectation (boosted trees on down, distance, field position, clock, score, win chance) is fit on the six seasons before each play's. The smoothed EPA (the play's credited parts replacing its luck) is fit on the six earlier seasons only (I453: the exploration's other-seasons fit had a look-ahead; 2010 has nothing before it and stays raw). Six seasons, not all earlier ones, for speed and the same rule as the situation model.
4. **The roster-change test's target is the team's raw EPA over expected** (not smoothed): the yardstick stays the first look's.
5. **Expected points.** The three EPA jobs (QB, back, receiver) are already in points per chance. A defender's three jobs (events over the group's rate) are converted by each event's EPA slope, fit on the six seasons before (2016 uses its own season: a scale only). The roster-change test fits each column's weight, so the conversion can't change a gain (checked by construction); the unconverted version is the `value` column.
6. **Jobs and shrinkage constants are the exploration's** (QB 200 dropbacks, back 100 carries, receiver 60 targets, defenders 300 snaps), not re-tuned on the test seasons. Credit: pass rush = sacks (halves as half) and hits; coverage = passes defended and interceptions; run defense = tackles for loss. "Back" credits whoever the rusher is, quarterbacks' carries included.

## The ladder

7. **Rungs.** Jobs only (R1); then each addition against jobs only, as the brief's tie rule names (a tie goes to jobs only): the unit term (R2a), nearer offensive jobs (R2b), defense over the position group's rate (R2c), pooling (R2d), all together (R3). A second step then builds R4 from what beat jobs only on its own and tries the rest against R4. Offense and defense climb separately (a side's addition is zero for the other side).
8. **What shipped:** offense on pooled job values (weights 1, 0.5, 0.25 over three seasons), defense over the position group's rate, defense's rush and run-defense columns only (coverage ties without it, I482, so the simpler sum ships; its value is still published and flagged `shipped = false`). Least squares in the roster-change fit (the lasso ties, I480; boosted trees lose, so the ladder stops).
9. **The unit term (offensive plus-minus) is published, not in the shipped sums** (decision 0073, the CEO's veto point).
10. **The earlier-seasons check (2017-2018):** the column weights are fit on all the other target seasons (a look-ahead in the weights only; the values stay point-in-time). A reversal blocks; a tie is reported. No shipped side reverses.
11. **Both sides together** = the mean of the two sides' gains, 90% from resampling teams jointly (1,000 draws).
12. **The shuffled null:** each season's values dealt at random among the players with a value that season in the same position group, 20 shuffles, the whole roster-change test re-run; the real gain must beat every shuffle.
13. **The new-player check** (F14's confound): the shipped columns are also scored beyond a baseline that holds the share of plays by players who played last season.

## The CEO's open hunches

14. **H182 and I456, each lineman.** A lineman's spot comes from the on-field position (LT, LG, C, RG, RT). A run's primary spot is its direction and gap (left or right: end and tackle gaps to the tackle, guard gap to the guard; the middle to the center; no direction: even). Allocation schemes: even (0.2 each), 50-50 (0.5 to the primary spot, the rest split), 80-20. Passes are credited evenly (the line as one unit). A stand-in is credited only for the plays he plays. Value = credited smoothed outcome over credited plays, shrunk by 150 weighted plays. "By role" isn't run (roles-archetypes has no OL roles).
15. **H180, simulation on and off.** The ridge play model's four cells (each player's coefficient is the expected cell; his plays' leftover added to it is the realized cell). Not a tree model: the exploration's F47 found no gain from nonlinear play models and the brief's constraint 3 says the knockout was tried. A tree version is not built (listed in RESULTS' not-looked-at).
16. **H179 and H181, coverage stand-ins** (free data names no covering defender). H179: each targeted pass scores 1 minus the targeted receiver's usual share (last season's share of his team's targets; a new receiver gets the league's average), and the air yards of the target; a defender's value is the mean score on his plays over his position's mean, shrunk by 300. H181: the share of targets thrown into the defender's zone (corners: outside thirds; safeties: deep; others: short middle) over his position's share. Roles from roles-archetypes aren't used: the position label is the check the brief names second.

## The backlog

17. **I457** swaps skill-over-expected's pressure rate and catch rate allowed for the rush and coverage values (its table starts in 2018, so 2016-2017 lack them). It ties, and VOE's own counts stay in the history because they cover 2016-2017 and need no other expert. A veto changes this to reading the table.
18. **I458** (replacement level) is read beyond the new-player share, where it adds nothing.
19. **I461** splits a run stop by each position group's kept share (DL, LB, DB; 9, 41 and 69 movers).
20. **Not run, with reasons:** I459 (team-strength is parked: no bottom-up harness to drop columns from), I460 (an age curve for job values needs its own age and curve design), I416 and I81 (night batch N8's designs and data), I77, I78, I82 (night batch N9, the CEO's call whether it folds in), I97, I98 (their own sessions).

## The in-season edition

21. **No separate live model.** The in-season edition is the same player-season values (last completed season, as priors, rule m) spread over each player's on-field chance from participation-live (the `mean` column, run `6f13a569…`, 2019-2024), so a team's sum uses chances where the retrospective one uses the true map. The per-play table isn't stored: it is the join of the values and participation-live's history at use time. Scored in the report.

## Method details

22. **Intervals.** A value's `sd` = sqrt(chances x s²) / (chances + k), where s² is the season's mean of x² per chance across players (conservative: it includes their true spread); `q10` and `q90` are the 80% range at value ± 1.28 sd. Not calibrated by a coverage test (listed in RESULTS).
23. **Season pairs** for repeat and share kept use each player's main team (most on-field plays), `pcf.validation.owners.kept` with 500 draws; floors by job: QB 200, back 100, receiver 50, defense 300 chances.
24. **Tracking.** One MLflow attempt (`voe-retro v1`) with the report and every metric; no model object is registered (the output is a values table), so there is no champion alias.
25. **Style.** The modules carry `# ruff: noqa: E501` (long report strings), as the explorations do.
