# Night batch N26 (loose ends of N24 and D13): design calls and pass rules, written before any result

Session started 2026-12-21 (branch `claude/n26-loose-ends-1edaac`, cut from `main`). Odds and sizes are the ones already in
`IDEAS.md` and don't change. Test seasons 2016-2024 and no later (`seal()`, decision 0079; the 2025 vault stays closed). The main
checkout's `pcf/data` is read only. No package code changes, no MLflow runs, nothing ships: a pass is graduated with the wiring it
would need. Gains are shares of squared error (or log loss, or range score) removed; intervals are 90%; a tie goes to the simpler
version. Numbers: findings F950-F964, ideas I1045-I1054. No numbers below come from a run of these tests; what was looked at is
code, column names, row counts and whether the data exists.

## I962: shrunk three-season efficiency in the forecasts of targets and carries (row odds 75%, +0.8%, 80% 0 to +2.5%)

**Column** (N24's, unchanged): the player's EPA a target (receiving) or a carry (rushing) over the three seasons before, weights
1, 0.5, 0.25, shrunk by 60 targets or 100 carries (`voe.values`); 0 with no history.

- **(a) Rest of season, the new test and the one the row's 75% is on.** A second walk-forward line by position on the shipped
  R2's forecast and the column, against the same line on R2's forecast alone. Test 2019-2024; earlier 2017-2018.
  **Passes** if the pooled targets-and-carries gain is +0.3% or more, its interval is above zero, it beats 19 copies (column
  moved among players of the same season and position), 4 of 6 seasons are positive, and it isn't worse than R2 as shipped.
- **(b) Next season, over N1 (what ships for next season).** N24 already read this on 2019-2024 (+2.16%, a reading added after its
  result), so it is **a re-run of a known number, not new evidence**. **New evidence:** the earlier seasons 2016-2018 (fit from
  2014). **Passes** if 2019-2024 repeats (+0.5% or more, interval above zero, above 19 copies, 4 of 6) **and** 2016-2018 doesn't
  reverse (its interval isn't wholly below zero).
- **Planted (W37):** a shuffled twin of the column planted into the truth at 2% of the base's squared error, and nothing planted.

## I961 then I710: a QB rushing row, then qb-talent's carry share in it (row odds 55% the share clears, +1%, 80% 0 to +2%)

**Rows:** the crude forecaster's `qb_rushing` next-game board (the rows today's published forecast is made on), 2016-2024.

**The row (I961):** his carries per team game next game = a walk-forward line (earlier seasons only) on one product: the chance he
plays (participation's, already on the board) x his carries per game played over his last 16 games, pulled toward the QBs' average
(pull `n / (n + k)`, `k` picked on earlier seasons from 2, 4, 8, 16). **I961 is built** if the row's squared error on carries is not
worse than the obvious count (chance x his last-4 mean carries, on the same fitted line). It has no bet of its own.

**The yards from the row (I710):** a walk-forward line on the row's product and that product x his yards a carry (pulled the same
way), with and without `carry_share` (`qb_talent.share.carry_share_before`, missing filled with the training median).

- **The bet:** with the share against without. **Passes** if the gain on QB rushing yards next game is +0.5% or more, interval
  above zero, above 19 copies (share moved among QBs of the same week), 4 of 6 seasons positive (2019-2024). Earlier 2017-2018 read
  for a reversal.
- **Beside what is used today** (decides where it goes, not whether it passed): the published crude forecast (saved history); the
  row with the share against it; the crude forecast with the share, and with the row's forecast, added as inputs (yardstick).
  If the share clears in the row but nothing clears beside today's forecast, it graduates **flagged "ties downstream"**.
- **Planted:** a shuffled twin of the share planted into yards at 2% of the base's squared error, and nothing planted.

## I983: a passing range as wide as his own usual misses (row odds 50%, +0.4%, 80% -0.1 to +0.9%)

The crude forecaster's saved `passing_next_lasso` ranges (D13's loader and rows), test 2020-2024 (2019 trains; the history starts
in 2019, so there is no earlier-seasons check). A miss is |actual - q50| over half the 80% width. Multiplier
`m = 1 + n/(n + k) x (r - 1)`, `r` = his mean miss over all his earlier games / the training rows' mean miss, `n` those games,
`k` picked on earlier seasons from 4, 8, 16, 32, 64, 128 and "no multiplier", `m` held in 0.3 to 3. Range score = mean pinball loss at
10% and 90%.

**Passes** if the gain is +0.3% or more, the interval (games resampled) is above zero, it is above 19 copies whose misses are
moved **across players** (all rows of the same season shuffled, then each player's mean recomputed), and coverage is 75-85% in
every test season. Readings, not the rule: only the games where he threw a pass; a player-level trait against "starters are
harder" (the same test among QB1s).

**Planted:** misses simulated with each player's own width (log-normal, SD 0.2) must be found; with none planted, no gain.

## I968: recalibrate the QB rest-of-season chance of 1+ thrown touchdowns (row odds 40%, +0.5%, 80% -0.5 to +2%)

**Checked before the run, from code and saved columns: td-expert publishes no such chance.** `td_expert.model.PUBLISHED` holds only
running backs, receivers and tight ends with 1-5 games left; the saved QB rest-of-season history has a mean and Poisson
q10/q50/q90, and `p_one` is null. So F902's slope of 0.74 is **N24's recreation** (a negative binomial around the shipped mean,
spread refit on earlier seasons), not a shipped number. There is nothing shipped to recalibrate. The test runs anyway, on the
shipped mean, because a pass would mean the chance **could be published** (today it isn't).

- **Base:** N24's negative-binomial chance. **New:** `logit p' = a + b logit p`, `a`, `b` fit on earlier seasons' rows only.
  Test 2018-2024.
- **Passes** if the log loss gain's interval is above zero (QB-seasons resampled) and no more than 2 seasons are negative.
- **Publishable** (td-expert's own bar, the only thing that would change a shipped output): slope 0.9-1.1 **and** calibration
  error under 3 points, pooled. Also shown by games-left window, since publishing is by window.
- **Readings:** the Poisson chance `1 - exp(-mean)` (what a user could compute from the output today), before and after.
- **Planted:** outcomes drawn from the base chance with its slope bent to 0.74; the recalibration must find it. Drawn from the
  base chance as is, it must find nothing.

## I969: a starting lineman leaving early, second-half pressure (row odds 30%, +0.3%, 80% -0.2 to +1%)

**Can free data say when he left?** Yes, without reading the whole game: participation lists who was on the field each play,
2016-2024. **Only first-half plays are read.** Full-game snap counts are never used.

- **Left early:** a lineman among the five on the team's first offensive play, who is on none of the team's last 5 or more
  first-half offensive plays. **Target:** that offense's second-half pressure rate (dropbacks, `was_pressure`; 8+ second-half
  dropbacks), minus the league's rate in earlier weeks of that season (week 1: last season's).
- **Base** (what is known at half time): first-half pressure rate and its dropbacks, the offense's and the defense's rates in earlier
  games, all as differences from the league. A walk-forward line weighted by second-half dropbacks, fit on earlier seasons
  from 2016. **New:** the base plus the number of starting linemen who left. Test 2018-2024.
- **Passes** if the squared error gain is above zero with its interval above zero, above 19 copies (the count moved among
  team-games of the same season), and 5 of 7 seasons positive.
- **Planted:** +0.83 points of pressure a man (F900's size) added to the second half of the flagged rows, and larger sizes until
  one is found. If F900's size can't be seen, a tie is reported as **"couldn't see it"**, not "no effect".
- **Reading (what a live feed would actually have):** the play-by-play note "was injured during the play" naming that lineman in
  the first half. Participation is published after the season, so a live version can't use it.

## The order, and what a graduate would need

I962, I961, I710, I983, I968, I969, committing after each. Every script starts with `seal()`, saves gains per season as a CSV and
its printed output as text beside it.
