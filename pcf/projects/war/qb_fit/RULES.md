# Quarterback fit: rules for H398, H396, H397 and I1545

Written and committed **before any result of these tests was read** (2026-12-28). The hunch rows hold the confidences and
Claude's odds; they are not changed. The CEO's words and examples are in [`../QB_FIT.md`](../QB_FIT.md).

Read before this file: the rows, N29, play and throw counts in `qb_fit_counts.txt`, column names, the named callers of a few
teams, and one definition check (how well a sneak rule matches FTN's sneak flag, league totals, 2022-2024).

## Common
- Regular season, 2016-2024. 2025 and 2026 are never read. Local data only; nothing written to the data folder.
- **Seed 20261228.** Each test adds its own offset (398, 396, 397, 1545) so tests don't share random draws.
- Intervals are 90%, from 2,000 resamples of whole quarterbacks or whole team-seasons (1,000 inside planted checks).
  Shuffled copies: 19, and the real number must beat all of them.
- **Planted check first:** Claude's expected size is planted in data where the real link is destroyed, the full pass rule is
  run many times, and if it passes **less than 60%** of the time the test stops as **can't see it**. Its real answer is then
  not computed. The size that would be found 60% and 80% of the time is reported.
- **Play caller:** as N29 (`n29_common.coaches`): the opening offensive coordinator, else the head coach. It is a stand-in:
  who really calls isn't recorded. The head coach is shown as a second reading where cheap.
- **Passer:** `passer_id`, else `passer_player_id`. **QB:** a player whose most common roster position that season is QB.
- **A play:** `play_type` run or pass, not a kneel, spike, two-point try or aborted snap.
- **Designed QB run:** a play with `play_type` run, rusher a QB, not a scramble, not a dropback.
- **Sneak:** a designed QB run with 1 yard or less to go, up the middle or off a guard. (Against FTN's flag, 2022-2024, it
  finds about 90% of sneaks, and about 75-80% of what it finds are sneaks.)

## H398: designed QB runs differ most near the goal line
- **Sample:** every offense (team-season), 2016-2024. Zones by yards from the goal line: 1-5, 6-20, 21+, and 1-20 together.
- **Share:** designed QB runs / plays in the zone. **Sneaks are taken out of both** (main reading).
- **Spread with chance out:** season's zone mean taken off each share; variance between offenses =
  mean of `(share - season mean)² × 32/31 - share × (1 - share)/(plays - 1)`; the spread is its square root (0 if negative).
- **Deciding number:** spread inside the 20 (1-20) minus spread elsewhere (21+), in points of share.
- **Held** if its interval is above 0 and it beats all 19 copies (each copy swaps the inside and elsewhere terms of a random
  half of offenses). **Failed** if the interval is wholly below 0. Else **unclear**.
- **Shown beside, not deciding:** 1-5 and 6-20 apart; the ratio; with sneaks; and the spread divided by the zone's own
  average. Whether the two readings (points, and against the average) agree is stated.
- **Planted:** offenses' true shares drawn for the real play counts and league zone averages, spread **1.5 points elsewhere
  and 3.0 inside the 20** (Claude's "about 2 times"; 1.5 is my guess, not read from the data), inside and elsewhere linked
  0.7. Also shown: 1.0 and 2.0 points, and equal spreads (the false-pass rate). 300 runs.
- **Whose it is** (only if the test is run): adjacent seasons, offenses' share (season mean out) repeating where the main
  QB stayed and the caller changed, against where the caller stayed and the main QB changed; inside the 20 and all plays.
  Descriptive, with intervals. It doesn't change the verdict.

## H396: held long and thrown short is partly the QB's
- **Throws:** pass attempts that aren't sacks, spikes or two-point tries, with a passer, air yards and a time to throw.
- **Long:** time to throw at or above that season's 70th percentile. **Short:** under 5 air yards. **Deep:** 15 or more.
- **Expected:** logistic on long throws only, five folds by game inside each season: down, log yards to go, yards from the
  goal, pressure, score margin, seconds left in the half. (Inside a season because the pressure and time charting changed
  in 2023.)
- **Habit:** mean of (short - expected) over a QB-season's long throws; 30 or more long throws.
- **Mover:** the QB's main team (most throws) differs from that of his last earlier qualifying season. **Before:** his long
  throws for other teams in up to three earlier seasons (30 or more). **After:** the new season on the new team.
- **Deciding number:** correlation of before and after across movers.
  **Held** if the interval (QBs resampled) is above 0 and it beats all 19 copies (after shuffled among movers).
  **Failed** if the interval's upper end is below +0.15. Else **unclear**.
- **Planted:** +0.15, by mixing each mover's before into a shuffled after. 500 runs.
- **If movers can't see it (under 60%):** one wider sample, chosen now: a **new offense** (new team or new play caller),
  same rule and same plant. It runs only if it finds the plant 60% or more. A follow under a new caller with the same
  receivers is weaker evidence that it is the QB's, and would be said.
- **Shown beside, only if a sample runs:** stayers; the new team's earlier other QBs (and the partial link with them held);
  held long and thrown deep; 2022-2024 with screens taken out.
- **Forecast, apart, with its own plant:** next season's points a dropback (season mean out), QBs with 200+ dropbacks both
  years, target seasons 2019-2024, least squares on earlier pairs: his earlier rate (pulled to 0 by 200 dropbacks), with
  and without the habit. The row names no size; I plant **1% less squared error** (my choice). Pass: the gain's interval
  above 0 and all 19 copies (habit shuffled within season).
- **Data wall:** nothing says whether a receiver was open.

## H397 and I1545: fit on three skills
- **Rows:** QB-seasons 2017-2024, 150+ dropbacks for the main team, where the team or the play caller differs from the QB's
  last earlier season; 150+ throws in the three seasons before; the caller has 200+ dropbacks by **other** QBs in earlier
  seasons (his last three, 2016 on).
- **QB skills** (three seasons before, season means out, each rate pulled to the mean by n/(n+k)):
  - timing: minus the H396 habit (k = 50 long throws);
  - deep: average of deep share over expected (k = 100 throws) and deep completions over expected (k = 30 deep throws);
  - legs: average of scrambles a dropback, designed runs a play (k = 200) and points a run or scramble (k = 40).
- **What the caller asked** (his earlier seasons, other QBs, season means out): share of throws held long, share of deep
  throws over expected, designed QB runs a play (sneaks out).
- **Fit:** the sum of skill × ask over the three (all in standard deviations), then put in standard deviations itself.
- **Outcome:** the QB's points a dropback that season for that team, season mean out.
- **Deciding number:** fit's coefficient in least squares beside his earlier points a dropback (pulled by 200), the team's
  points a dropback the season before, the three skills and the three asks. **Held** if the interval (QBs resampled) is above
  0 and it beats all 19 copies (asks shuffled among rows of the same season). **Failed** if the upper end is below +0.01.
  Else **unclear**. Only if held: the three skill × ask terms apart, against the CEO's order (timing, deep, legs).
- **Planted:** +0.01 points a dropback a standard deviation of fit, on shuffled leftovers of the model without fit. 500 runs.
- **Pays** (only if run): walk-forward 2019-2024, the model with and without fit.
- **The eleven examples:** a table at the end only if the test runs. Never used to build or decide.
- **I1545, the plain twin:** same rows, walk-forward 2019-2024: his earlier points a dropback, with and without the three
  skills. **Planted:** +0.4% less squared error (Claude's middle). Pass: interval above 0 and all 19 copies (skills shuffled
  within season). Under 60%: stop.
