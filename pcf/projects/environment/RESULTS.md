# Results: Environment, the conditions a game is played in (`environment`)

**Date:** 2026-11-27 (the night build) · **Brief:** [BRIEF.md](BRIEF.md) (agreed 2026-11-27: "Agree; merge") · **Decision:** [0057](../../docs/decisions/0057-environment-build.md) · **Odds, written before any result:** [build/ODDS.md](build/ODDS.md) (22:01) · **MLflow experiment:** `environment`, run `6fd6dfa86d524a9ab5be188c00f513d6` ("environment v1") · **Champion:** `pcf.environment` version 1 · **History:** `outputs/environment/6fd6dfa86d524a9ab5be188c00f513d6/` (`game.parquet` 7,101 rows; `history.parquet` 47,340 team-game rows) · **Report:** [build/report.txt](build/report.txt) · **Gains per season (W13):** [build/gains_by_season.csv](build/gains_by_season.csv)

## In short

Weather is a small, league-wide tax, and the build confirms where it is charged:
- **The play mix ships.** Beside a team's previous-8 means and the closing lines, the conditions clearly improve **pass rate over expected** (+0.96% of the squared error; **+3.97% on bad-weather games**), **yards a play** (+0.93%; +2.30%) and **dropbacks** (+0.39%; +0.88%). Each beats all 19 shuffled-weather copies. **Runs** tie, so their baseline ships.
- **Totals: the close ships.** The linear tax beside the closing total gains +0.50% (−0.25% to +1.22%): not clear, so rule k ships the close. The same is true of each team's points beside its implied points (+0.27%).
- **But the close does miss the weather.** In the saved history the close is 2.8 points too high on 10-15 mph games, 3.4 on 15+ mph games and 4.3 in rain (each 90% interval below 0). The wind bet (I194) won 65 of 108 unders (60.2%, 90% 52.3% to 67.6%). And between the open and the close the market moves the total down 0.13 points a mph of forecast wind (t −4.0; I210). The market learns about the wind during the week and still leaves some on the table. That is a discovery result, not proof.
- **The straight line wins.** Wind bands and wind × rain never clear the straight line, and trees lose everywhere. A constant range around the close covers 82.6% of games, outdoors, in domes and in 15+ mph wind alike.
- **Downstream it is large:** the play-mix tax adds +2.16% (+1.38% to +2.99%) to the yardstick's team yards board. About two thirds of that is the weather and a third is the schedule facts (dome, rest, prime time), because the board has neither.
- **The ideas:** H128 (the CEO's matchup) adds nothing (proposed: failed). I195 (the cold mix) adds nothing out of sample (killed). I56 (more runs after a bye) fails in its build form.

The brief's success test passes for the play mix and fails for totals: the close ships there. The 2025 vault stays closed (the CEO: "Keep 2025 vault closed"); its odds and pass rules are below.

**Against the frame** (the brief's "What we expect": *weather is a sales tax, and the market undercharges it on windy days*). The tax held, and so did the undercharge on windy days. It went against the frame in five places:

1. **The totals gain is smaller and not clear.**
   - **What came out:** +0.50% (−0.25% to +1.22%; 2,367 games), against an expected +0.7% (0 to +1.4%, 45% clear). It is inside the range, but not clear.
   - **Why it is smaller:** from 2022 on, the build reads the forecast weather, where the exploration's +0.70% read the observed weather everywhere. The forecast keeps 68% of the observed weather's gain on 2022-2024. The gain also leans on a few seasons: 2020 +1.43%, 2023 +1.96% and 2024 +1.26%, while 2018, 2019 and 2022 are below 0.
   - **Where the gain is:** the windy games. The linear rung gains +6.59% (+1.10% to +10.81%) on the 109 games at 15+ mph, but they are 5% of the games, so the pooled gain is small.
2. **Runs don't move beyond the lines.**
   - **What came out:** on bad-weather games, runs gained −0.61% (−1.40% to +0.19%), against an expected +0.8% (+0.2% to +1.5%). That is below the range.
   - **Why:** the raw effect is there (20 mph wind adds 1.05 runs a team). But the previous-8 means and the closing spread and total already carry it. A windy game has a lower total, and a lower total already forecasts more runs.
   - **What ships:** the baseline, for runs only. Dropbacks fall by about as much as runs rise, and they do clear.
3. **Pass rate over expected and yards a play gain more than expected.**
   - **What came out:** on bad-weather games, pass rate over expected gained +3.97% (+2.33% to +5.57%), against an expected +1.5% (top of the range +2.5%). Yards a play gained +2.30% (+0.99% to +3.69%), against +1.0% (top +2%).
   - **On all games:** +0.96% and +0.93%, against "about a fifth" of the bad-weather gain (expected about +0.3% and +0.2%).
   - **Why on all games:** the schedule facts help there too: domes (−1.3 points of pass rate) and short rest move every week, not only in bad weather.
4. **The yardstick gain is about ten times the expectation.**
   - **What came out:** +2.16% (+1.38% to +2.99%), against an expected +0.2% (0 to +0.5%). Range score +1.08%.
   - **A check written after the result** (disclosed: [`explore/env_build_yardstick.py`](explore/env_build_yardstick.py)) splits it. The weather alone gives +1.98% (+1.14% to +2.79%) and the schedule facts alone +0.86% (+0.30% to +1.47%); the copies' best is +0.24% to +0.32%.
   - **Why it is so large:** the team yards board has Elo and pace's columns but no weather, dome, rest or prime time, so everything here is new to it. Two caveats come in the case against. The board's 2019-2021 rows read the observed stand-in. And the board's moment is the Saturday run, while the forecast is short-lead.
   - **The expectation was wrong in kind:** it assumed the board already carried the dome and the schedule. It doesn't.
5. **The market moves toward the wind (I210, new tonight).**
   - **The move:** from ESPN's opener to the close (2022-2024, 450 games), the total moves −0.127 points a mph of forecast wind (t −4.0).
   - **What is left:** the leftover is larger beside the opener (−0.27 a mph, t −1.3) than beside the close (−0.14, t −0.7). That is the 55% bet held, at the size bet (−0.35, 80% −0.6 to −0.1).
   - **Closing line value:** on the model's 11 under bets at the open, the total fell to the close in 8, stayed in 1 and rose in 2. Too few to be the 45% bet's "about 30".

**What matched (one line each):**
- The forecast kept 68% of the observed weather's gain (expected 80%, range 40-110%).
- With the forecast's own miss added to the stand-in rows, 78% of the gain stays (bet: 75%, 50-95%).
- Dropbacks on bad weather +0.88% (expected +1.0%, +0.3% to +2%).
- Bands tie the straight line (70%: yes). Trees tie or lose (85%: yes, lose).
- The wind bet won 60.2% of 108 (expected 55% of about 120, 48% to 61%).
- Ranges cover 81-83% (75% for 75-85% outdoors and in domes: yes).
- Points beside implied points not clear (35%: as bet).
- H128 not clear (Claude 15%, the CEO 30%). I195 not clear (20%).

**Scorecard:** MLflow run 6fd6dfa8 ([build/report.txt](build/report.txt)) · **Vault:** closed, not opened (the CEO: "Keep 2025 vault closed") · **Versions tried:** one logged run (v1). Before it came unlogged development runs of the same code, which found two bugs (an empty copies list in the earlier-seasons ladder; the wind bet reading the shipped baseline, so 0 bets) and changed no rule.

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | The play mix: pass rate over expected, yards a play and dropbacks each clear the baseline on a 90% week-resampled interval and beat all 19 shuffled-weather copies (each game's weather shuffled among games of the same month and roof). Runs, totals and points tie, so their baselines ship. No shipped rung adds noise: bands and trees were never kept |
| Calibration and range coverage | 80% ranges: the total 82.6% (outdoors 82.8%, domes 82.1%, 15+ mph 82.6%). Dropbacks 81.3%, runs 82.0%, pass rate over expected 81.3%, yards a play 81.0%, bad weather 81.0-82.3%. A width that moves with the conditions ties (−0.08% of the range score), so the constant width ships |
| Leakage | Six checks passed ([checks.py](../../src/pcf/experts/environment/checks.py)): gateway only; known-at (no weather after kickoff, no observed weather read by kickoff, no line after kickoff); future deletion (12 cutoffs, 362 rows: 0 features and 0 forecasts differ); test labels (0 forecasts moved when their own season's outcomes were shuffled); walk-forward (0 rows trained on a game at or after their kickoff); vintage (role mixes and Elo rows made before their row) |
| Football sanity | Read below; nothing flagged. One note: beyond the close, cold *adds* points (+1.2 at 20°F), the reverse of the raw cold effect, and domes subtract 1.6 |
| CEO spot-check | Done 2026-11-28: the wind bet ([SPOT_CHECK.md](SPOT_CHECK.md)). It holds as discovery: the forecast's miss leaves it at 59.8%, the forecast seasons alone are 10 of 18, no season or stadium carries it, and real prices make it +0.17 units a bet. What ships doesn't change. Found along the way: the rain rule (69 of 109; 16 of 24 on the forecast seasons) |

**The brief's tests:**
- **The expert's bar:** held for the play mix (3 of 4 outcomes), failed for totals and points (their baselines ship).
- **The wind bet:** reported as discovery (above and F151). Beside ESPN BET's collected close (495 games, 2022-2024), wind's leftover is −0.208 a mph (t −1.1) against nflverse's −0.232 (t −1.2): the same sign and size (the 60% bet held).
- **Gains per season:** in `gains_by_season.csv`. Seasons won by the shipped rungs:
  - dropbacks 6 of 9;
  - pass rate over expected 7 of 9;
  - yards a play 7 of 9;
  - the totals linear rung (not shipped) 6 of 9.
- **The earlier-seasons check (W14, 2008-2015):**
  - totals +0.23% (−0.61% to +1.11%; the 55% bet held, inside its range);
  - dropbacks −0.01%;
  - pass rate over expected +0.92% (−0.04% to +1.90%);
  - yards a play +0.31%;
  - runs +0.45% (+0.08% to +0.84%), clear there though not in the test seasons.
  
  The shipped play-mix rungs keep their sign on earlier seasons for two of three (dropbacks goes to 0).
- **Ranges and downstream:** above.

## Hunch verdicts

Proposed; the CEO closes hunches. Copied into [`HUNCHES.md`](../HUNCHES.md) as proposed, the row left open.

| # | Hunch | Verdict (proposed) | Evidence, with its size |
|---|---|---|---|
| H128 | Roles and schemes decide who fares better in the weather, as a matchup (the CEO 30%; Claude 15%) | **failed** (real? no sign of it; pays? no). Closed by the CEO, 2026-11-28: "Close h128 as failed" | **As worded** (both sides' role mix and last season's scheme tendencies, as differences, × wind and rain, on the margin beside the closing spread, 158 games in 15+ mph or rain, 2018-2024): −29.57% of the margin's squared error (−62.30% to −8.51%). That is mostly overfitting: the role table starts in 2016, so the first test season trains on one season of rows. **The fair version** (the scheme alone, the pass-rate gap and its wind and rain terms, trained from 2001, 205 games, 2016-2024): −0.40% (−1.93% to +1.02%); the weather terms beside the gap −0.42%. **Side (35%):** the more run-heavy side beats the spread by +0.06 points (se 1.00, 182 games): no. **On dropbacks** the weather terms beside the matchup cost −10.33% (316 rows). Nothing points to a matchup in the weather |

## Terms

As in the brief, with these settled in the build:
- **The weather parts:** `game.weather` (known at kickoff: the forecast from 2022, the observed stand-in before, domes calm, dry and 70°F; `wx_source` says which) and `game.weather_observed` (known the day after the game; outdoor games only).
- **The tax (as saved):** the linear rung's contribution of the conditions to an outcome against a calm, dry, mild, outdoor, normal-rest Sunday game, in the outcome's units, with its standard error (HC1). `<outcome>_tax` in the history.
- **The forecast's miss:** the forecast less the observed weather, same games and hours (2022-2024): wind −1.14 mph (sd 2.16), temperature +0.74°F (sd 2.49), precipitation sd 0.022 in/h.

## Findings

Numbered F150-F159 here and in [`FINDINGS.md`](../FINDINGS.md); cite as `environment#F150`.

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F150 | **The closing total under-prices wind and rain, and a straight-line tax doesn't clearly fix it out of sample.** The close runs 2.8 points high on 10-15 mph games (−3.87 to −1.72; 342), 3.4 on 15+ mph (−5.30 to −1.44; 109) and 4.3 in rain (−6.17 to −2.32; 109). The linear tax beside it: +0.50% of the squared error (−0.25% to +1.22%), +6.59% on 15+ mph games | run 6fd6dfa8; [explore/env_build_misses.txt](explore/env_build_misses.txt) | strong for the miss, weak for the fix | games, 2016-2024, outdoors |
| F151 | **The wind bet's record:** the under where the linear tax sits 1.5+ points below the close won 65 of 108 (60.2%; 52.3% to 67.6%), 7 of 9 seasons above half; 108 of 190 at 1.0+, 45 of 67 at 2.0+. Read from the unshipped rung: discovery | run 6fd6dfa8 (I194) | suggestive | totals, 2016-2024 |
| F152 | **The market moves toward the wind during the week:** the total's open-to-close move is −0.127 points a mph of forecast wind (t −4.0; 450 games, 2022-2024); the wind leftover beside the opener (−0.27) is about twice that beside the close (−0.14) | run 6fd6dfa8 (I210); [explore/env_build_espn.txt](explore/env_build_espn.txt) | suggestive (3 seasons) | totals, ESPN's openers, 2022-2024 |
| F153 | **The play mix pays the tax beyond the previous-8 means and the lines:** pass rate over expected +0.96% (bad weather +3.97%), yards a play +0.93% (+2.30%), dropbacks +0.39% (+0.88%); runs tie (+0.05%). Earlier seasons: pass rate over expected +0.92%, yards a play +0.31%, dropbacks −0.01% | run 6fd6dfa8 | strong (pass rate over expected, yards a play), suggestive (dropbacks) | team-games, 2016-2024 (and 2008-2015) |
| F154 | **The forecast keeps about two thirds of the observed weather's gain:** 0.68 on 2022-2024 (forecast +0.85%, observed +1.25%, 815 games); its miss added to the stand-in rows keeps 78% | run 6fd6dfa8 | suggestive (3 seasons) | the short-lead archived forecast; a morning-of forecast may keep less |
| F155 | **Weather's shape is a straight line:** wind bands (10, 15, 20 mph) and wind × rain never clear the straight line; trees lose on every outcome (−0.79% to −1.78% on the play mix, −0.93% on totals) | run 6fd6dfa8 | strong | all outcomes here |
| F156 | **A constant range around the close is calibrated in every condition:** 80% coverage 82.6% (outdoors 82.8%, domes 82.1%, 15+ mph 82.6%); a width that moves with the conditions ties (−0.08% of the range score) | run 6fd6dfa8 | strong for domes and outdoors; weak at 15+ mph (109 games) | the game total |
| F157 | **The team yards board lacks the conditions:** the play-mix tax adds +2.16% on the yardstick's team yards board (next game, 2019-2024; copies' best +0.32%); weather +1.98%, the schedule facts (dome, turf, rest, altitude, prime time) +0.86% | run 6fd6dfa8; [explore/env_build_yardstick.txt](explore/env_build_yardstick.txt) (written after the result) | suggestive (the timing caveat) | the crude forecaster's team yards board |
| F158 | **Neither matchup idea pays:** the cold mix (I195) +0.01% beside the close and −0.21% beside Elo; H128's scheme gap × weather −0.40% beside the close | run 6fd6dfa8 | strong for no gain | margins, 2016-2024 |
| F159 | **The play-mix walks over-forecast runs by 0.41 a team-game** (−0.52 to −0.30), 0.73 since 2022: the walk trains on every earlier season from 2000, and the league runs less each year. Pass rate over expected and yards a play are level | [explore/env_build_misses.txt](explore/env_build_misses.txt) | strong | the shipped runs history (the baseline) |

**Consistency** (CONSISTENCY.md): the tax is league-wide, so there is no team trait to repeat. The exploration's odd and even-season fits agreed at 0.83-0.95. The build adds the seasons won (above): the play-mix gains are spread over seasons, while the totals gain leans on 2020, 2023 and 2024.

## The ladder

**Totals** (the game total, 2016-2024):

| Rung | Method | Result vs the rung below | Takeaway carried forward |
|---|---|---|---|
| 0 | the close (plus an intercept, fit walk-forward) | the intercept alone −0.09% | the close is the bar |
| 1 | linear tax (9 conditions) | +0.50% (−0.25 to +1.22), not clear; beat the copies (best +0.16%) | wind and rain carry it; cold flips sign beside the close |
| 2 | wind bands + wind × rain | +0.13% vs linear (bad weather +0.69%, +0.01 to +1.38) | the shape is a line |
| 3 | trees (HGB, 150 rounds) | −0.93% vs the close | no interactions worth the noise |
| ranges | normal around the close, constant spread vs a spread on the conditions | −0.08% | constant ships |

**Points** (each team's, beside its implied points): linear +0.27% (−0.11 to +0.64); bands +0.07%; trees −0.23%. The baseline ships.

**The play mix** (beside the previous-8 means of both sides and the closing spread and total):

| Outcome | Linear vs baseline (all; bad weather) | Bands vs linear | Trees | Ships |
|---|---|---|---|---|
| Dropbacks | +0.39% (+0.08 to +0.72); +0.88% | +0.11% | −0.79% vs linear | linear |
| Runs | +0.05% (−0.22 to +0.33); −0.61% | +0.09% | −0.81% vs baseline | baseline |
| Pass rate over expected | +0.96% (+0.20 to +1.64); +3.97% | +0.15% | −0.51% vs linear | linear |
| Yards a play | +0.93% (+0.46 to +1.37); +2.30% | −0.13% | −1.78% vs linear | linear |

Each rung used the one below's takeaways: the bands and trees saw the same conditions, and the trees were scored against the best rung kept.

## Where it misses

The miss-lenses report is player-game. These outputs are game and team-game, so the groups are the conditions (from [`explore/env_build_misses.py`](explore/env_build_misses.py); average miss, actual less forecast, 90% intervals resampling weeks):

| Output | Group | Rows | Average miss | 90% interval | Idea |
|---|---|---|---|---|---|
| Total (the close) | 10-15 mph | 342 | −2.78 | −3.87 to −1.72 | I211 (live paper bet) |
| Total (the close) | rain or snow | 109 | −4.29 | −6.17 to −2.32 | I212 (rain beside the close) |
| Total (the close) | prime time | 560 | −1.19 | −2.19 to −0.26 | — (the linear rung keeps −1.09: prime time's term doesn't carry it) |
| Total beyond the close (linear) | 10-15 mph | 342 | −1.59 | −2.66 to −0.49 | I212 |
| Total beyond the close (linear) | 40°F or colder | 266 | −1.59 | −2.94 to −0.17 | — (the cold term's sign; see sanity) |
| Runs (baseline) | all; since 2022 | 4,734; 1,112 | −0.41; −0.73 | −0.52 to −0.30; −0.99 to −0.47 | I213 (a season trend) |
| Dropbacks (linear) | prime time | 1,120 | +0.46 | +0.16 to +0.82 | — |

## The case against

- **The totals result is one coin short of nothing.** The linear tax isn't clear, so the close ships. The misses above are in-sample groupings of the saved history, and the wind bet's 108 unders are read from a rung that didn't ship. That is a discovery result, with a forking path behind it: three thresholds (1.0, 1.5, 2.0) were reported, though 1.5 was named in the brief.
- **The yardstick's +2.16% is flattered three ways:**
  - the 2019-2021 board rows read the observed weather (perfect hindsight), and the forecast keeps only about two thirds of that gain;
  - the board's moment is the Saturday run, while the tax uses the short-lead forecast near kickoff;
  - the split that explains it was written after the result.
  
  A fair live number is probably nearer +1%.
- **Before 2022 everything reads the observed weather.** That is 6 of the 9 test seasons. The forecast's own miss, added back, keeps 78% of the totals gain. But that test draws from 2022-2024's miss, and a morning-of forecast misses more than the archived short-lead one.
- **The play-mix gains partly carry the schedule facts.** The tax holds dome, turf, rest, altitude and prime time beside the weather. The pass-rate gain on all games is more than the weather alone would give, and the expert is named for the weather. The interface saves one tax per outcome, not a weather tax and a schedule tax.
- **Retractable roofs follow the schedule's `roof`.** A row with the wrong roof is read as calm (a dome) or as weather (outdoors).
- **I210 has 11 bets.** The open-to-close move is clear (t −4.0) on 3 seasons and one book's opener.
- **H128's as-worded −29.6% is a design artifact** (one training season for the role table). Its verdict rests on the scheme-only version, which is a narrower claim than the CEO's, without the roles.

**What would check it:** the 2026 live forecasts (collected since the collector step), scored after the season for the wind bet and the yardstick board, and the 2025 vault on the forecast weather.

## Pitfalls

- **ESPN's game lines mix markets:** the median close over all providers was 62 points off nflverse's on some rows (other markets in the same columns). Read one book (ESPN BET) and keep totals between 28 and 70.
- **A ladder over the earlier seasons can have no copies:** guard every `max` over the copies.
- **A bet read from the shipped rung finds no bets when the baseline ships.** Discovery reads the linear rung, labelled.
- **Training on every earlier season drifts the level** (F159). Runs fall each year.
- **`inspect.getsource` fails on empty files:** the code scan skips them.

## Not looked at

- The 2026 live forecasts in `pcf-data` (collected, not read: the local clone holds only the ledger and replay; description only in the brief).
- The lead time of the forecast (5, 3, 1 or 0 days out): only the short-lead archive exists before 2026.
- Kicking, sacks, interceptions and pace (the brief's "not built").
- Gusts, beyond the mean wind.
- The weather's effect on the spread (margin): the exploration found none.

## Could be improved

1. **The 2026 live test of the wind bet** at the forecast's real lead (I211), as a paper bet in the ledger.
2. **Rain beside the close** (I212): it is the largest miss in the history (−4.3 points) and the clearest leftover beside ESPN's close (t −3.5), but rain's forecast is the weakest (r 0.46).
3. **A season trend or a recent-seasons window for the play-mix baseline** (I213), to fix the runs drift.
4. **Split the saved tax into weather and schedule facts** (I214), so the yardstick and pace can take one without the other.
5. **The tax on the yardstick's passing and rushing boards** (I215): the team yards board took it; the player boards may too.

## Don't redo

- Wind bands, wind × rain and trees on these inputs (F155).
- A range width that depends on the conditions (F156).
- The cold mix (I195) and H128's matchup as weather terms (F158), unless the role table gains many more seasons.
- Long rest as an off-bye input for runs and dropbacks (I56, below).
- Team or QB weather sensitivities (the exploration's method 3; H124, H125).

## Interface card

Also in `environment`'s `interface` block in `registry.yaml`.

| | |
|---|---|
| **Inputs** | `game` (schedule, pregame, result, weather, weather_observed); `team_game` (schedule, pregame, result, openers, pace, tendencies, stats); `elo/margin` v1; `roles-archetypes` v1 (H128 only) |
| **Outputs** | `outputs/environment/6fd6dfa86d524a9ab5be188c00f513d6/game.parquet`: `total` (the shipped forecast: the close plus an intercept, with q10, q50, q90), `total_beyond_close` (the linear rung's lean beyond the close: the wind bet's number, not shipped) and `total_tax` (the conditions' contribution, sd as its standard error). `history.parquet` (team-game): `points`, `dropbacks`, `runs`, `proe`, `yards_per_play` (each the shipped rung, with q10, q50, q90) and `<outcome>_tax` (the linear rung's contribution of the conditions). Standard schema |
| **Level of detail** | game and team-game |
| **Interval** | every regular-season game, 2016-2024 walk-forward (each season trained on all earlier ones) |
| **Cadence** | in_season |
| **Known at** | kickoff (the forecast weather; the closing lines). Live, the forecast issued before the moment the reader uses |
| **How to use it** | The play-mix taxes as features for pace's forecasts and the yardstick's team (and player) yards boards. Dome, rest and prime time belong here, not in pace (the CEO, 2026-11-28): pace reads them from this tax, not from its own terms. The totals: the close, unchanged; `total_beyond_close` only for the betting products' discovery work (the wind bet), not as a shipped edge. Before 2022 the rows read the observed weather: don't train a live model on them without the forecast's miss |
| **Feeds** | `kicker-dst`, the game simulator, `crude-forecaster` (the yardstick), pace, the betting products; the 2026 paper bet (`environment/wind_bet` in the prediction ledger, I211; decision 0057, calls 32-36) |

## Football sanity

The tax in plain units (each linear rung fit on 1999/2000-2024):
- **The total, raw:** 20 mph wind −6.3 points; 0.05 in/h of rain −2.1; 20°F −0.3; dome +0.4; altitude +0.5; prime time +0.8. The folk numbers (about 1 point a mph above 10 mph; rain a couple of points) agree.
- **Beyond the close:** 20 mph −5.0; rain −1.5; 20°F +1.2; dome −1.6. In this all-seasons fit the market prices about a fifth of the wind (the exploration's single-term fit said about half), and over-prices cold and domes. That is plausible if the market shades cold games under, but it is a reading, not a test.
- **A team's play mix:** 20 mph −1.5 dropbacks, +1.05 runs, −2.9 points of pass rate over expected, −0.35 yards a play. Rain −0.86 dropbacks and +0.82 runs. 20°F −1.6 dropbacks and +1.1 runs. All have the football's sign.
- **A team's points beyond its implied points:** 20 mph −2.4 (half the game's −5.0, as it should be).

Nothing is flagged.

## The vault (2025): odds and pass rules, kept closed

Not opened (the CEO: "Keep 2025 vault closed"). From [build/ODDS.md](build/ODDS.md), fixed before any result:
- **Totals:** the shipped rung beside the close on 2025, forecast weather only. It passes if the gain is above 0. Odds 60%. (The close ships, so the vault would test the linear rung's lean as the wind bet's number.)
- **Play mix:** passes if the gain on all games is above 0 for 3 of the 4 outcomes. Odds 65%.
- **Ranges:** the total's 80% range covers 72-88% of 2025's games. Odds 80%.
- **The wind bet:** 2025's record, reported only.

## Ideas run and not run

| Idea | Odds before | Result | Now |
|---|---|---|---|
| I194 the wind bet | 40% clear; the under 55% of about 120 | not clear (+0.50%); 60.2% of 108 | open: the 2026 live test (I211) |
| I195 the cold mix | 20% | +0.01% beside the close, −0.21% beside Elo | killed |
| I56 more runs after a bye (build form) | 30% | runs +0.03%, dropbacks +0.36% on 530 off-bye rows, neither counted | killed in this form; its pace form stays in N4 |
| I210 the market moves toward the wind (new) | 55%; 45% | leftover −0.27 beside the opener vs −0.14; the move −0.127 a mph (t −4.0); 8 of 11 fell | graduated to discovery: F152 |
| H128 (the CEO's) | the CEO 30%, Claude 15% | −0.40% (fair version) | failed (closed by the CEO, 2026-11-28) |

**Fitting ideas not run:**
- **I150** (the market's update as a target): its home is the market's exploration. Only its narrow wind cousin (I210) ran here.
- **I147** (seasons won as a vault-risk test): its home is retro 6. This build's `gains_by_season.csv` feeds it, and the counts are above.
- **I141** (one night build for real-but-unpaid measures): a night build of its own.
- **I11** (participation's bye miss) and **I8** (ECR's home miss): they need participation's or ECR's forecasts, not environment's data.

**Times (W18, local):**
- The odds were written by 22:01.
- One logged run of the code held every idea, 22:10-22:16, in this order: totals, the forecast, points, the play mix, I56, I194, I210, I195, H128, sanity, the yardstick, the checks.
- The ESPN-close check finished at 22:17, the yardstick split ran 22:17-22:18, and the misses ran at 22:21.
- The ideas share one run, so their tokens aren't separable within it. The build's total comes from the transcript at the retro.

## Open questions for the CEO

1. **The wind bet as a paper bet in 2026's ledger?** The close ships, but it misses windy and rainy games by 3-4 points, and the under at 1.5+ won 60% in the history. Tracking it live costs nothing, but it is a product call: do we start recording an edge the expert didn't ship?
2. **Is the schedule part (dome, rest, prime time) environment's, or pace's?** It carries about a third of the yardstick gain. Keeping it here is simplest. Moving it would make "environment" mean the weather only.
3. **H128: do you agree with "failed"?** The roles part couldn't be tested fairly (one training season), and the scheme part ties. Or would you rather leave it open until the role table has more seasons?
4. **The 2025 vault:** open it now, on the odds above, or keep it closed for a later batch?

## The CEO's answers (2026-11-28, word for word)

"1; spot check snaps left in career for aging and wind bet for environment. ... Yes track the wind bet as a paper bet for 2026. I think dome, rest, and prime time belong to environment rather than pace. Close h128 as failed. 2025 vault stays closed. No vetoes. Please proceed"

1. **Spot-check: the wind bet.** Done ([SPOT_CHECK.md](SPOT_CHECK.md)): it holds as discovery, and nothing that ships changes.
2. **The wind bet is tracked as a 2026 paper bet.** It is the ledger model `environment/wind_bet`, run after each scheduled ledger run once merged (decision 0057, calls 32-36):
   - no money;
   - the build's rule, frozen at 1999-2024, read from the forecast at the run;
   - the two shadow rules beside it.
   
   Graded in February 2027 (I211, night batch N11).
3. **Dome, rest and prime time belong to environment, not pace.** They stay in the saved tax (the interface card).
4. **H128 is closed as failed** (HUNCHES.md).
5. **The 2025 vault stays closed. No vetoes** on decision 0057's calls 1-31.

## At the merge (2026-11-28)

Merged into main on the CEO's yes ("1; yes you may merge."), after the wind-bet spot-check held and changed nothing that ships. Status: done. The wind paper bet (`environment/wind_bet`) starts with the next scheduled ledger run, which pulls main.
