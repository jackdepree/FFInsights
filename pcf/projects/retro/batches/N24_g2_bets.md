# Night batch N24, group 2 (context-live and blends): design calls, odds and pass rules

Written and committed **before any run** (2026-12-18, build-chat session for N24 group 2). The odds and sizes in the
"retro" rows are the ones in `IDEAS.md` (written when each idea was born) and are what the retro scores. Where W38 says a
bet on an increment should start at a fifth of the size measured earlier, the shrunk size is written beside it as a
"W38 size" and is scored too. Finding numbers F893-F899, idea numbers I965-I967 are this session's.

Every script starts with `seal()`; reads stop at 2024 at the read; the 2025 vault stays closed. Nothing here changes a
shipped output. No MLflow runs (discovery). Intervals are 90%. Copies: 19 (seed 20261218 + k). Frames are the experts'
saved walk-forward outputs (rule e), not refits, except where noted. A worktree has no data folder: `PCF_DATA_DIR`
points at the main checkout's `pcf/data`.

**Planted effects (W37).** Each pass-rule test is also run (a) on a world where the outcome is made noise plus a known
effect of the size the bet names, which it must recover at about that size, and (b) on the same world with nothing
planted, which it must not call a gain. A null is written "can't see effects under X" if the plant isn't recovered.

## I552: I66's 50/50 blend for context-live's depth of target and time to throw

**Design calls.**
1. Outcomes `air_yards_exp` (2023-2024) and `time_to_throw_exp` (2024 only: the live participation fields start in 2022
   and the saved frame holds one season) from `interim/context_live_build/backtest/<outcome>.parquet`: `4-live-trees:mean`
   against `0.5 x (4-live-trees + 3-live-linear)`, the same two rungs as I66 (F550). No refit.
2. Score: share of squared error removed, in points, with plays grouped by game for the interval (I66's `boot_gain`).
3. Earlier-seasons check (W14): the situation rungs (`2-situation-trees` and `1-situation-linear`), refit by season
   2017-2022, as `n3b_i66.py` did. Time to throw has no earlier seasons here (participation fields), so its earlier check is
   the same rungs on 2023 where the saved frame has it, if any; otherwise "not testable".
4. Passing rule: blend minus trees above zero with its 90% interval above zero, in each outcome; and no reversal on the
   earlier seasons (interval below zero blocks shipping).

**Pass rule (written now):** per outcome, blend beats the trees with interval above 0 and no earlier-season reversal.

| Bet | Odds (retro) | Size (retro) | W38 size |
|---|---|---|---|
| Depth of target (air yards): blend beats trees | 55% (both together) | +0.1 points of share (80% -0.02 to +0.25) | +0.05 (-0.05 to +0.2): I66's rushing and dropback gains were +0.23 and +0.15, and these two outcomes' trees over-shoot less |
| Time to throw: same | 55% (both together) | same | same; one season only, so wider |

**Plant:** y moved a known fraction (0.5) toward the linear rung's mean; the blend gain must rise by the amount computed
directly from the arrays; with the trees as the truth, it must fall.

## I553: a lasso and trees 50/50 blend for opportunity-quality's rest-of-season forecast

**Design calls.**
1. The expert's saved features and targets, walked as `n3b_i103.py` did (`eff_rest`; lasso rung and the trees variant;
   refit each season, 2016-2024; earlier 2014-2015).
2. The blend's mean is 0.5 x (lasso mean + trees mean). Its ranges are the lasso rung's offsets around the blend's mean
   (the lasso's q10 and q90 minus its mean, added to the blend's mean) (the ranges of F551's lasso, so only the mean changes).
3. Score: the range score (`row_losses`), gain over the lasso; also squared error of the mean. Steps resampled.
4. Also reported: blend over the trees (is it better than either?).

**Pass rule (written now):** blend over the lasso, range score, interval above 0 over 2016-2024; and it doesn't reverse on
2014-2015. "Better than trees too" is a second reading.

| Bet | Odds (retro) | Size (retro) |
|---|---|---|
| Blend beats the lasso, range score | 55% | +0.7% (80% -0.2% to +1.5%) |
| Blend beats the trees too | 40% (added) | +0.3% (80% -0.3% to +1.0%) |

**Plant:** the true mean moved by a fixed multiple of (trees - lasso); the blend must pick up the gain found directly.

## I612: the plain twin of F594 (the passer's and receivers' earlier depth beside context-live's expectation)

**Design calls.**
1. Target: air yards on pass plays with a throw (no sacks), 2017-2024 (VOE's `outcomes.parquet`; participation 2016 on).
2. Base: the context-live **situation trees' air-yards expectation** (`2-situation-trees:mean`; saved frame for 2023-2024, a refit
   by season on the back-history for 2017-2022, as `n3b_i66.py`). It stands in for "context-live's air-yards expectation" on
   all seasons, since the live fields exist only from 2022.
3. New columns (all known before kickoff): the passer's mean air yards per attempt in his **previous season** (50+
   attempts, else the league mean), and the mean over the offense's players on the field (on-field table, offense side,
   eligible receivers: WR, TE, RB) of each one's previous-season mean air yards per target (15+ targets, else dropped from
   the mean). Missing entirely: league mean.
4. Fit: ridge (alpha 10 on standardized columns) of air yards on [expectation] vs on [expectation, passer depth, receivers'
   depth], walk-forward: rows of season t fit on seasons before t, tests 2019-2024. Gain = squared error removed beside the
   base, plays resampled by game. F594's network gained +0.2% beside plus-minus sums.
5. Copies: the two prior-depth columns shuffled among plays of the same season (19 times).

**Pass rule (written now):** squared-error gain above 0 with its 90% interval above 0, every test season not negative in
more than 1 of 6, and above the best of 19 copies.

| Bet | Odds (retro) | Size (retro) | W38 size |
|---|---|---|---|
| Plain twin gains | 65% | +0.2% (80% +0.0% to +0.5%) | +0.1% (0 to +0.4%): the base here is a trees expectation, stronger than F594's |
| Passer's depth alone carries it (added) | 55% | | |

**Plant:** +1.0 yard of air yards per standard deviation of the receivers' depth column, added to y; must be recovered as
a gain near what its variance share implies (computed from the data), and nothing without it.

## I902: a receiver's own share times the new head coach's pass volume (dream, retro 13, Opus)

**The test is the one written in `retro/dreams13/opus.md`.** Its design, filled in where it was loose:
1. Rows: WR and TE with 40+ targets in season t-1, for seasons t where the team's head coach is new (differs from the
   hc-keyed row for t-1 in coaching-choices' history); target: his receiving yards in season t (he must have a stats row
   in t; a player who left the league isn't a row: the same for both sides). 2007-2024.
2. Base (his share times the team's past volume): last season's yards, and `share x team pass attempts per game in t-1
   x games`; ridge-free least squares, walk-forward on **change seasons only**.
3. New: `share x lean x plays`, where lean is the head coach's pass rate over expected from the coaching-choices card
   (`history.parquet` run 2f4aaa9e, hc keyed, `proe`, earlier seasons only, minus the league). A coach with no card
   (a first-time head coach) has lean 0, which is the card's own answer.
4. Tests: 2019-2024 walk-forward (fit on earlier change seasons), and the earlier seasons 2013-2018 as the second look.
5. Null (as written): 19 copies with coaches' leans shuffled among the season's new head coaches.
6. W37 as written: plant +40 attempts a season for new coaches with a high lean; the yards gain must be about
   40 x catch rate x yards per catch x his target share. Computed from the data and compared.

**Pass rule (written in the dream):** the squared-error gain has an interval above zero on change seasons, and doesn't
reverse on the earlier seasons. Added: above the best of 19 copies.

| Bet | Odds | Size |
|---|---|---|
| Passes as written | 25% (the dream's) | +0.3% (80% -1.0% to +1.5%) (the dream's); this is already small, so no further W38 shrink |
| Lean for coaches that have a card (re-hired or second-time) only | 20% (added) | +0.5% (-1.5% to +3%) |

**Flaw said now:** F725 already says the new coach's own average forecasts worse than the team's past in his first season.
The pre-registered test is kept anyway, and the known problem is that most new head coaches have no card, so lean is zero
for most rows and the test has few rows that differ.

## I908: a tight end's targets drop against a defense that answers tight ends with more DBs (dream, retro 13, Opus)

**D11's F859-F860** (checked in `pcf/projects/FINDINGS.md`, already on this branch) say the defense puts out 5+ defensive backs
+2.6 points more often per sd of the TE, +8.4 in 12 personnel, and that the answer removes only 14% of the mismatches.
It is a team-level answer, so the test uses the opposing defense's **previous-season response rate**.

**Design calls.**
1. Rows: tight end-games, 2017-2024, from player-game stats: TEs with 20+ targets in the previous season, played the game
   (the same for both sides of the test), pass-catching TE only. Target: the game's target share (his targets over his team's
   targets); second outcome: his receiving yards.
2. The response of defense d in season t-1: its share of 5+ DB plays in **12 personnel** (offense with 1 RB 2 TE) minus the
   league's, from `defense_personnel` and `offense_personnel` on the play-by-play (participation joined), 8+ weeks of
   plays; the offense's 12-personnel plays are where F859's slope is steepest. League mean when thin.
3. Base: the TE's own share beside his trailing 8 games and his previous season's share (as the crude forecaster's recent-
   form inputs do). New: the opponent's previous-season response, and its product with the TE's own previous-season score
   (z of targets per route proxy: previous-season target share).
4. Walk-forward least squares by season, tests 2019-2024 (fit on earlier seasons). Opponents shuffled within the week for the
   19 copies (as the dream says).
5. W37: plant -2 points of share per sd of the response, as the dream says: found coefficient about -2.

**Pass rule (written in the dream):** adding the opponent's last-season extra-DB response cuts the squared error, interval
above zero, and beats 19 copies with opponents shuffled within the week.

| Bet | Odds | Size |
|---|---|---|
| Passes as written (share) | 20% (the dream's) | +0.2% (80% -0.4% to +0.8%) |
| Receiving yards, same inputs (added) | 15% | +0.1% (-0.4% to +0.6%) |

**Flaw said now (the blind read's):** the dream has no size bar; an expected gain this small is tiny against a game's noise,
so a pass here is "real", and the size is the answer.

## Overall

About 1.7 of 5 expected (55%, 55%, 65%, 25%, 20% for the main bets, with I552 counted once for its two outcomes).
Each idea is graduated, killed, or said to be untestable at the end; a gain carried by one or two seasons graduates flagged
small (the CEO, 2026-11-28).
