# The quarterback's seat and WAR on VOE version 3: rules before any score

2026-12-26, for the CEO's "put the quarterback expert into wars weekly forecast and rebuild war". Committed before any number below was scored. Seasons 2016-2024; the 2025 vault stays closed. Nothing is downloaded. No version pin, registry champion or published board changes.

**Seen before writing:** MIXTURE.md's listed-starter result (+1.56%, F1171), FOUR_JOBS.md's VOE version 3 report, and how often each Saturday starter rule below names the listed starter (no game result was used for that).

**"Today's WAR"** is run `a8774897749247efa568f2b4e8a69108`: the unit-game forecast (`units.parquet`, column `mean`) on `uv0, std, Pv, Pg, P820, Pgu`, least squares on both sides together with a side dummy, fit on earlier seasons. It is rebuilt first with `voe/job_values` 1 and must match the saved `mean` (largest difference under 1e-6).

## Part 1: the quarterback's seat (I1258)

**The value.** `qb-talent/value` version 3 (run `f31eed14...`), quantity `value_points_game`, from its walk-forward history. Nothing is refit. Defense rows get 0; a missing value is 0 (the average backup).

**The expected starter** (deciding), as of the run before kickoff (`game_moments(cal, "saturday")`: Saturday 12:00 ET, Thursday noon for a Thursday game):
- In a team's first game of the season: the lowest depth-chart quarterback on this week's roster and not ruled Out or Doubtful.
- Later: the starter of the team's last game, unless he is ruled Out or Doubtful or gone from the roster; then as above.
- Ties and missing depth labels: the last starter first, then most career dropbacks.

On listed starters 2017-2024 it is right 93.2% of games (always the last starter unless out: 92.4%; always the depth chart: 92.4%). **Caveat:** the weekly depth charts carry no snapshot date; the table dates them to the start of their week. A version with no depth chart (last starter unless out, then most career dropbacks) is reported beside it.

**His value for the game.** If he is the listed starter: the game's own row (made from games before it). Otherwise: his latest value row from an earlier game; none, 0.

**The candidate** is today's regression with one more column, `qb`.

**Folds.** Test seasons 2020-2024, each fit on all seasons before it (from 2017).

**Pass rule (all three).**
1. The share of the offense's squared error removed from today's forecast has its 90% interval above zero (season-weeks resampled, 2,000 draws).
2. It beats 19 of 19 copies with `qb` shuffled among offenses of the same season and week.
3. It is negative in at most 1 of the 5 seasons.

**Reported, deciding nothing:** the listed starter's value; no depth chart; backup starts and usual starters apart (by what happened); seasons; weeks 1-4; teams resampled; the defense; MIXTURE's design (offense fit alone); WAR's own quarterback taken out (seat swapped); q10-q90 coverage.

**Planted check:** a made-up seat (`qb` shuffled, another seed) with 0.1 of the target's sd planted per sd of it must be found, and must find nothing when nothing is planted.

**Odds (the row's, unchanged):** 80%; +1.2% on the offense (80% +0.5 to +1.8).

## Part 2: WAR on VOE version 3

**Data.** The whole WAR build rerun with `voe/job_values` 3 in place of 1; nothing else differs. Run defense only is expected to differ much; the difference from version 1 is reported job by job.

**What it can change.** WAR's player rates never read VOE. VOE reaches the weekly forecast (`Pv`) and the board's `voe_war`, `disagree` and `flag`. `war_forward`, `war_season` and next season's ranges must come out identical (checked).

**Compared** (no pass rule, it is a correction): the weekly forecast's squared error against today's, offense, defense and both, by season, teams and weeks resampled; VOE's own projection rung; next-season ranges; on the 2024 board (200+ plays) rank agreement of `voe_war` and of `war_forward` by position, the ten biggest risers and fallers by `voe_war` rank within position, and each position's total (flagged if it moves by more than 20% or 1 win).

**"Forecasts worse"** means the 90% interval of squared error removed (both sides, 2020-2024) is wholly below zero.

**Planted check:** the target with 0.1 sd planted per sd of (new forecast minus old) must show version 3 ahead; unplanted, the comparison is the result itself.

**Odds (Claude, before the run):** not worse by the rule above, 80%. Middle -0.03% of squared error (80% -0.20 to +0.10).

## Part 3: next season's quarterback (I1259)

**Forecasts, both for season T from season T-1.** WAR's own: `war_next_rate` `mean` in today's history. `qb-talent`'s: `next_season` version 3, `epa_per_dropback_next_season`, its walk-forward history (it has one, so no stand-in).

**Target.** Season T's offense EPA a play over the plays the quarterback was on the field (participation), 200+ plays, regular season.

**Scoring.** The two are in different units, so each gets the same map to the target: a + b x forecast, fit on target seasons before T (2017 on). Only quarterbacks with both forecasts count. Test seasons 2018-2024.

**Pass rule.** qb-talent's squared error is lower than WAR's own, 90% interval above zero, players resampled. A tie keeps WAR's own number (the simpler side: it is already on the board). Beside it, deciding nothing: 19 copies with qb-talent's forecasts shuffled within season (each a + b fit anew), both forecasts together, seasons, and next season's WAR rate as the target.

**Planted check:** a made-up second forecast column with 0.3 of the target's sd planted per sd of it must be found, and must find nothing unplanted.

**The board candidate** (2024 quarterbacks): `next_rate` from qb-talent, mapped to WAR's own rate units by a + b fit on earlier seasons.

**Odds (the row's, unchanged):** 55%; +3% less error (80% -2 to +8).

## All together
The weekly forecast on version 3 with the expected starter; the 2024 board with version 3's VOE column and qb-talent's quarterback number (shown whether or not part 3 passes, and said which).

## Rebuild
Each deciding number again in [`qb_seat/check.py`](qb_seat/check.py), which reads the parquet files itself and imports nothing from `qb_seat/`, `seat.py` or `qb_starts`.
