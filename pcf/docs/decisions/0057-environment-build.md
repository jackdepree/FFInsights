# 0057: environment's build, its technical calls

**Date:** 2026-11-27 · **Decided by:** Claude (technical calls, for the CEO's veto) · **Project:** `environment` (the build of the agreed brief, `projects/environment/BRIEF.md`, agreed 2026-11-27: "Agree; merge"; the go: "Yes you can run builds that are ready, aging and environment") · **Results:** `projects/environment/RESULTS.md` · **Vetoes:** none (the CEO, 2026-11-28: "No vetoes")

Every call below is a technical call (CLAUDE.md, "Technical calls and taste calls"). The CEO may veto any of them before the merge. The taste calls are questions in RESULTS.md ("Open questions for the CEO").

## The data

1. **The weather is two new parts of the `game` table** (decision 0008's parts), not a table of its own:
   - **`game.weather`** is known at kickoff. It holds `wx_wind`, `wx_gust`, `wx_temp`, `wx_precip`, `wx_rain`, `wx_snow`, `wx_elevation` and `wx_source`.
   - **`game.weather_observed`** is known the day after the game (an *after* part, like `result`). It holds the `obs_` columns, for outdoor games only.
   - **Why:** the gateway already enforces each part's known-at, so a model can't read the observed weather before the game by accident (rule c).
   - **Code:** `pcf.data.tables.weather`, `pcf.data.schemas`.
2. **Where each game's weather comes from** (`wx_source`):
   - **`forecast`:** the historical-forecast API, 2022 on.
   - **`observed_stand_in`:** the archive (ERA5) before 2022 and where the forecast is missing.
   - **`roof`:** domes and closed roofs, set calm, dry and 70°F (the brief's terms).
   
   The stand-in is the brief's assumption. The flag lets every reader drop or down-weight it.
3. **The window:** the mean of the hourly rows stamped from 59 minutes before kickoff to under 3 hours after it (`open_meteo.window_mean`). That is the brief's "three hours from kickoff", and it catches an off-the-hour kickoff's own hour. The rule is the exploration's.
4. **The Open-Meteo client moved into the package** (`pcf.data.sources.open_meteo`): reading the saved payloads, the live collector's files, and the request with batching and retries. The exploration's scripts stay as exploration.
5. **`stadiums.csv` was copied into the package** (`src/pcf/data/sources/stadiums.csv`). The live collector (`explore/collect_forecast.py`) still reads the exploration's copy. **That is a duplication (rule j), flagged:** the collector should read the package's copy in its next change. It runs in the odds workflow, so it wasn't touched tonight.
6. **`build_weather` writes only the two weather parts.** It is not yet wired into `pcf tables build`: a whole-table rebuild isn't needed for two parts, and the Saturday ledger window was avoided. It runs as `python -c "from pcf.data.tables.weather import build_weather; build_weather(...)"` (RESULTS.md, pitfalls).

## The ladder and the scores

7. **Each test season's model is fit on every earlier season**, from 1999 (games) or 2000 (team-games, which need previous-8 means), not on a rolling window. This is the exploration's way and the simplest. It drifts the level of runs (F159); a trend or window is idea I213.
8. **Gains are the share of the baseline's squared error removed, with a 90% interval from 1,000 resamples of whole weeks.** Weeks, not games, because one week's games share the weather systems and the market's mood.
9. **The shuffled-weather copies (19)** shuffle each game's weather columns together, among games of the same month and roof (the brief's null), so the mix of conditions is kept and only the match to the game is lost. The team-game copies inherit the game's shuffle, so both sides of a game get the same shuffled weather.
10. **A rung is kept only when it clears the rung below and beats every copy** (the brief's bar). Bands are scored against linear. Trees are scored against the best rung kept so far (the baseline, where linear wasn't kept).
11. **The tax is the linear rung's contribution of the conditions**, with its standard error from the HC1 robust covariance. It is saved for every outcome as `<outcome>_tax`, whether or not the linear rung shipped, because it is the feature downstream models read. Its zero is a calm, dry, mild, outdoor, normal-rest Sunday afternoon game.
12. **The totals baseline is the close plus an intercept fit walk-forward**, so the baseline gets the same chance to learn the mean as the rungs above it. The intercept alone scores −0.09%, so the close itself is effectively the baseline.
13. **The play-mix baseline is an OLS** on both sides' previous-8 means (the team's and its opponent's) and the closing spread and total: the brief's "the team's and opponent's previous-8 means and the closing spread and total", fit like the rungs.
14. **Trees** are scikit-learn's HistGradientBoosting (150 rounds, learning rate 0.05, 15 leaves), on the same inputs, once, as the check.
15. **Ranges:** a normal around the shipped rung's mean.
    - **The constant spread** is the training fit's residual standard deviation.
    - **The spread that moves with the conditions** is a linear fit of the squared residuals on the conditions, floored at half the constant.
    - **Scoring:** the range score (pinball loss over q10, q50 and q90), weeks resampled.
16. **The forecast's miss test** adds to each pre-2022 stand-in row a random draw of the 2022-2024 forecast's misses (wind, temperature, precipitation, drawn together from one game), 5 draws. It reports the gain kept.
17. **The earlier-seasons check (W14)** reruns each ladder on 2008-2015, trained the same way, as a second report. It doesn't change what ships.

## The ideas

18. **The wind bet (I194) and I210 read the linear rung, which didn't ship** for totals. A bet read from the shipped rung (the close) has no lean. They are labelled discovery everywhere.
19. **I194's bets:** the under when the linear rung sits 1.5+ points below the close (the brief's threshold). 1.0 and 2.0 are reported beside it as context, not as alternatives. The record carries a Wilson 90% interval. A push is neither a win nor a loss.
20. **The ESPN closes:** `interim/espn_odds/game_lines.parquet`, **ESPN BET only** (the most rows), and totals between 28 and 70 (other markets share the columns: a median over providers was 62 points off on some rows). The opener comes from the same rows.
21. **I210's design:**
    - the leftover of the total on the conditions beside the opener, against beside the close, on the same 450 games;
    - the open-to-close move regressed on the conditions;
    - the model's under bets at the open, and whether the total moved toward them.
22. **I195's cold mix:**
    - **The flag:** an outdoor game under 40°F, with a home team whose stadium averages under 40°F late in the season (November to January), against a visitor whose home is a dome or averages 50°F or warmer then.
    - **Climates:** the stadium means come from earlier seasons only, so the flag is known before the game.
    - **Scoring:** beside the closing spread (2016-2024) and beside Elo's margin (2017-2024, Elo's history from 2016). The copies shuffle the flag.
23. **H128's design, as worded:**
    - **Inputs:** both sides' last-season role mix (the offense's snap-weighted role coordinates z0-z5 from roles-archetypes v1, a season before) and last season's neutral pass rate over expected, each as the difference between the teams, times wind and rain.
    - **Scoring:** on the margin beside the closing spread, on games in 15+ mph or rain, walk-forward 2018-2024.
    - **The added version:** the role table starts in 2016, which leaves one training season, so the build **added a scheme-only version** (the pass-rate gap and its weather terms, trained from 2001). The verdict leans on that version. Both are reported.
    - **The side bet:** in sample, as written in HUNCHES.md.
24. **I56's build form:** long rest (13+ days) as an input beside the previous-8 means and the lines, for runs and dropbacks, scored on the off-bye rows, with copies.

## Checks, outputs and code

25. **The expert's own leakage checks**, not the harness's per-moment backtest (`checks.py`):
    - **gateway only:** a code scan through `pcf.validation.leakage.scan_code`;
    - **known-at:** weather, lines and observed weather against kickoff;
    - **future deletion:** 12 cutoffs, with the features and the forecasts compared;
    - **test labels:** a season's outcomes shuffled;
    - **walk-forward:** training ends before each row;
    - **vintage:** the role mixes and Elo rows.
    
    The expert's moment is kickoff, not the Saturday run, so the harness's Saturday moments don't fit.
26. **A custom runner** (`pcf.experts.environment.run`), not the Expert contract class, as roles-archetypes, skill-over-expected and stabilization did. The outputs are in the standard schema.
27. **Two output files:** `game.parquet` (game-level: `total`, `total_beyond_close`, `total_tax`) and `history.parquet` (team-game: the five outcomes and their taxes), under the registered version's run. No `history_runs` pin: the gateway finds the run through `pcf.environment` v1, and reads `history.parquet` only (`game.parquet` is read by path).
28. **The registered model** (`pcf.environment` v1) is the linear tax on the totals leftover, fit on every season through 2024, as a scikit-learn LinearRegression. It is a record of the coefficients, since the close ships for totals; the play-mix rungs are saved in the history and the rung child runs.
29. **The yardstick:** `score_input` on the team yards board (next game), the play-mix taxes as four inputs filled with 0, 19 copies. **The split of that gain into weather and schedule facts** (`explore/env_build_yardstick.py`) was written after the result, and is disclosed as such.
30. **Ruff:** the package was formatted. `run.py` carries a file-level `noqa: E501` for its long report lines. Four E501s remain in the other environment files. The repo isn't ruff-clean, and no test runs ruff.
31. **The misses by condition** (`explore/env_build_misses.py`) stand in for the miss-lenses report, which is player-game.

## After the CEO's answers (2026-11-28)

The CEO, word for word: "1; spot check snaps left in career for aging and wind bet for environment. ... Yes track the wind bet as a paper bet for 2026. I think dome, rest, and prime time belong to environment rather than pace. Close h128 as failed. 2025 vault stays closed. No vetoes. Please proceed"

- **No vetoes** on calls 1-31.
- **A taste call, the CEO's:** dome, rest and prime time belong to environment, not pace. The saved tax keeps them, and the interface card says so. I214 (saving the weather and schedule parts apart) stays open as a way to read the tax, not a move to pace.
- **H128 is closed as failed** (HUNCHES.md). **The 2025 vault stays closed.**
- **The spot-check** of the wind bet (`projects/environment/SPOT_CHECK.md`): it holds as discovery, and what ships doesn't change.

**The paper bet's calls** (the CEO: "Yes track the wind bet as a paper bet for 2026"; I211):

32. **The bet is the build's rule, unchanged:**
    - the under at the close when the linear rung's lean beyond the close is −1.5 points or lower;
    - the rung is frozen: fit on every game 1999-2024 with a close (`environment.paper.frozen`), so it neither reads the vault nor learns from 2026;
    - the lean needs no line, so the forecast alone fixes the bet before kickoff;
    - it is graded after the game against nflverse's closing total, as the backtest was.
    
    **Two shadow rules ride beside each row**, recorded and never scored in the bet's place, so the spot-check's comparison can be made on 2026 without choosing after the fact: the close alone at 15+ mph (`rule_wind15`), and 0.02+ in/h of rain (`rule_rain`).
33. **One function makes the conditions** for the backtest and the live rows (`environment.data.conditions`, split out of `games`). The build's record reproduces after the split: 65 of 108.
34. **Today's forecast is read at the run** from Open-Meteo's forecast API (`open_meteo.forecast_now`), with the backtest's window. It isn't saved here: the collector saves its own raw copies at its fetch times.
    - **Domes and closed roofs** are calm, dry and 70°F (`wx_source` = roof).
    - **A missing forecast:** an outdoor game whose request fails is left out and listed in `run.json`.
    - **`as_of`** is the fetch time.
35. **It runs after the ledger's own run** in `ops/ledger-run.ps1` (Tuesday 10:00, Thursday 12:00 and Saturday 12:00 local, from origin/main, so it starts once this branch is merged).
    - **Which games:** the ledger's due games (`live.due_games`, the Saturday moment). Thursday's run bets Thursday's and Friday's games, and Saturday's run the rest, about a day out.
    - **The record:** one ledger model, `environment/wind_bet`, quantity `total_beyond_close`, written once and pushed like every ledger run. The first forecast counts.
    - **Failures:** a wind-bet failure comes after the ledger has pushed its own forecasts, so it can't cost them.
36. **Where the code lives:**
    - **The pure lean** is in `pcf.experts.environment.paper`. Experts never import sources (check 1).
    - **The fetch and the write** are in `pcf.validation.paper`, beside the ledger's live run.
    - **Commands:** `pcf ledger wind-bet` runs it, with `--no-push` for a local trial and `--grade` for the record so far.
    - **What it isn't:** an Expert contract class. The lean is a frozen model, not refit each run as the ledger's experts are, which is what I211 tests.

## At the merge (2026-11-28)

Merged into main on the CEO's yes ("1; yes you may merge."), after the wind-bet spot-check held and changed nothing that ships. Status: done. The wind paper bet (`environment/wind_bet`) starts with the next scheduled ledger run, which pulls main.
