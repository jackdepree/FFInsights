# Night batch D13 (Sonnet, part B: I945, I946, I947, I948): design calls, odds and pass rules

Written and committed **before any run** (2026-12-18, a session started by the build chat). The pass rules, odds and sizes are the
dreams' own (`retro/dreams13/sonnet.md`, written 2026-12-17) and stand; this file only adds the design calls the dreams left open
and the places a test can't be run as written. Sister session runs I940-I944. Numbers: findings F932-F938, ideas I983-I985.

Every script starts with `seal()` (decision 0079) and reads through the gateway or filters to 2024 at the read; the 2025 vault stays closed.
Data: the main checkout's `pcf/data`, read only (`PCF_DATA_DIR`). 19 shuffled copies of each (seed 20261218 + k), 90% intervals,
resamples fixed-seed. No package code changes, no MLflow runs (discovery).

## I945: volatility clustering in ranges (odds 30%, middle +0.6% of the range score, 80% -0.4 to +1.8)

- **Data:** the crude forecaster's saved walk-forward history for team yards gained next game (`team_next_lasso`, q10/q50/q90, 2019-2024)
  and the same for passing and rushing yards (`passing_next_lasso`, `rushing_next_lasso`; players' ranges are by player, so for those the
  unit is the team's QB / lead-rusher board rows by *player*; if a board is by player the "team's own last 4 games" is the player's own).
  Actuals from the board's `outcomes.parquet`. Misses = actual - q50. The *team yards* board is the main reading (the dream's "team passing and
  rushing yards" boards are by player here, so passing and rushing are run as extra readings on the player's own last 4 games).
- **Rule as written:** width multiplier m = 1 + b (r - 1), r = exponentially weighted mean (half-life 3 games) of the unit's own last 4 games'
  absolute misses divided by the mean absolute miss of the earlier-season training rows; lower = q50 - m (q50 - q10), upper = q50 + m (q90 - q50).
  b is fit on earlier seasons only (grid 0 to 1 by 0.25, minimising the range score), tests 2020-2024 (2019 trains). Range score = mean of the
  pinball losses at 0.1 and 0.9. Pass: >= +0.5% over the shipped width, 90% interval (resample games, by season) above zero, coverage 75-85% in every
  test season, beats 19 shuffled copies (misses shuffled within the unit's games) and a placebo with another unit's misses.
- **W37:** simulate misses with ARCH(1) 0.3 (and equal-variance noise); the same estimator (squared miss on last squared miss) recovers 0.2-0.4
  and the pipeline's gain with no plant must be at or below zero.
- **Odds written now for extras:** passing and rushing readings pass 20% each.

## I946: F3 attacked (odds 10%, middle +0.02% of passing yards error)

- **Data:** plays 2016-2024, QB dropbacks (pass plays and scrambles, no spikes/kneels) with `play.leverage`, QBs with 150+ dropbacks and 40+
  high-leverage dropbacks in a season. **High leverage = the season's top quarter of dropback leverage** (the dream says "as snap-leverage built it"; the
  after-the-fact flag is not used). Controls: down, distance bucket, field zone, shotgun, residualised out of EPA on all dropbacks in the season first.
- **Estimator (replaces the "mixed model"):** a QB-season's slope = mean residual EPA on high-leverage dropbacks minus on the others, with its
  sampling variance. The trait variance is the *covariance* of a QB's slopes in two different seasons (random slope SD = sqrt(that, floored at 0));
  this is the variance-component estimate from the repeat design, where noise cancels. Interval: QBs resampled. A mixed model with 9 seasons of
  ~25 QBs would reach the same answer by a slower route.
- **Pass rule (as written):** SD >= 0.02 EPA a dropback, 90% interval above zero, above 19 copies (high-leverage flag shuffled within each game),
  and the slope pulled from earlier seasons forecasts next season's slope with r above 0.1 (interval above zero).
- **Can't be run as written:** "on the yards board it adds at least +0.02%". The crude forecaster's spot-check (R7) reads no gain under about 0.5% for
  passing; +0.02% can't be seen. Replaced by: report the slope's own forecast gain only; the yards clause is **not testable** and does not enter
  the pass rule (the rule is graded on the other three clauses).
- **W37:** plant a QB-level slope with SD 0.05 on high-leverage dropbacks for all QBs, recover 0.04-0.06; none planted: SD near 0 with an interval that
  includes zero.
- Stand-in for the coach-confound: QBs who changed coach reported as a count only.

## I947: times through the order (odds 20%, middle -0.01 EPA a play, 80% -0.04 to +0.02)

- **Data:** plays 2006-2024 (regular season, pass and run, no 2-point tries), `div_game` flag, each team's two division games per season (week
  order = first and second meeting). Offense's EPA a play per game. **Expected** = the offense's EPA a play in its previous games that season
  (expanding mean, shrunk 8 games toward last season's mean, and toward the league) plus the opponent defense's allowed EPA the same way, minus the
  league mean (no Elo: the in-house team-efficiency table starts later and these controls carry the same information; Elo is used as the
  extra control for 2016-2024 only if `elo` history loads). Home field as a dummy. Miss = actual - expected. Second meeting needs 3+ games before it.
- **Rule as written:** mean(miss in second meeting) - mean(miss in first meeting) <= -0.02, 90% interval (team-seasons resampled) below zero in both
  2006-2015 and 2016-2024, and beyond 19 copies (first/second label swapped at random within a team's two division games). Control for the first
  game's margin: reported as a second reading (the dream's stand-in).
- **Placebo:** the non-division contrast: the team's later non-division game minus an earlier one, taken in the same weeks (week of the second
  meeting vs week of the first), which carries the late-season drift; the net effect = division contrast minus this placebo, reported.
- **Yards board clause** ("adds at least +0.1% on the team yards board"): the walk-forward team yards residual on second meetings reported only; the
  floor of that board is ~0.7% (R7) so +0.1% **can't be read**; not part of the grade.
- **W37:** plant -0.05 EPA a play on second-meeting offense (into the per-game EPA before the expectations are built); recovery -0.03 to -0.07.
- **Extra reading odds (written now):** "the second meeting's offense is worse by 0.02 in both eras" 15%; "net of the placebo" 12%.

## I948: a weak kicker and fourth down (odds 15%, middle +0.2% of log loss, 80% -0.2 to +0.8)

- **Data:** plays 2006-2024: fourth downs with the ball on the opponent's 33-45 yard line, scores within 21 points, not in the last 2 minutes of a half; the
  call = go (run/pass) vs kick (FG try or punt). The kicker's rating needs **one point per team**: the team's kicker is the last kicker to attempt a
  field goal for the team before the game; rating = make rate on 40+ yard field goals over all earlier plays of that kicker (strictly earlier games),
  pulled toward the league make rate at that distance with 20 pseudo-attempts (the stabilization project's value wasn't re-read; 10 and 40 reported as
  checks), as a difference from the league at this play's distance (kick = yardline + 17).
- **Situation model:** the coaching-choices rung wasn't loadable as a clean frame per play, so the base is a logistic regression with the standard situation
  terms (yards to go bins, field position, score difference, game seconds, quarter, timeouts, win probability) fitted walk-forward on earlier seasons, tests
  2019-2024 and 2010-2018 (fit from 2006 on). Gain = log loss with the rating minus without, as a percent.
- **Pass rule as written:** >= 0.3% log loss gain, 90% interval of per-season gains above zero and above 19 copies (kicker ratings shuffled among
  teams within the season), the sign right (weaker kicker = more go) in both eras.
- **W37:** replace the labels with ones drawn from the base probability + 0.5 x (-rating deviation) (that is +5 points of go per -10 points of make) and
  recover a linear-probability slope of -0.3 to -0.7; none planted: the copies read zero.
