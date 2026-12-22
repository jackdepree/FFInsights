# Night batch N27, the checks half (H260, I1045, I631): pass rules and odds, written before any run

Session started 2026-12-22 (branch `claude/n27-checks-7bbff9`, from `pcf/retro-14`). Odds and sizes are the ones already in the
files. The wiring half of N27 is a sibling session's. Seasons end at 2024 (`seal()` in every script; the 2025 vault stays closed).
Every fit is walk-forward. Runs use a copy of the data folder in this worktree's `pcf/data` (gitignored); the main checkout's data
and the live ledger are not written to. Nothing was run on any result before this file: what was looked at is code, file names,
column names and the numbers already saved in the repo.

## 1. H260 on the CEO's meaning

**Odds:** the CEO 20%, Claude 20% (both in, so the test runs). Claude's size: in-band stats repeat about 0.05 **less** (80% -0.25
to +0.15). On game sums: 35%. Test as written in [`SPOT_CHECK.md`](../../expectation-audit/SPOT_CHECK.md).

**Choices fixed here:**
- **Stats:** the 18 outcomes of `build/h260.py` (`OUTCOMES`; the four given-the-event rows of `r2.csv` are not among them). Each
  play's over-expected number is the outcome less the saved walk-forward expectation (2009-2024). No new models.
- **Minimum plays:** **50 plays in a season** for the owner to count in that season, the same for all 18. 100 is read apart, and
  doesn't change the verdict.
- **Owner:** the runner, passer (`id`), receiver, or team.
- **The league level is taken out:** each play's number less that season's mean over all the stat's plays, so a league-wide drift
  isn't read as a trait. The reading without this is reported.
- **Repeats:** `consistency`'s season-to-season r on the per-play rows.
- **Movers:** season pairs where the player's team with most plays differs. Team stats have no movers, so the movers' gap is over
  the 16 player stats (in band there: run first down, run touchdown).
- **Holds if** the in-band mean r minus the out-of-band mean r is above zero, is above 90% of all 816 ways to label 3 of the 18 as
  in band, and the movers' gap is also above zero.
- **Planted:** a fake trait per owner, the same every season and every team, added to the play residuals so that a stat's r rises
  by +0.05, +0.10, **+0.15 (the "moderate gap")** or +0.20 (20 draws averaged). Power = the share of the 816 pretend bands whose
  three stats, planted, pass the rule against the other 15. **Nothing planted** must pass no more than 10% of them, and a fake
  trait redrawn every season must not raise r. Also the plant on the three real in-band stats.
  **If power at +0.15 is under 80% and the rule fails, the verdict is "couldn't see it", not "failed".**
- **Reported apart:** the movers' reading; the game-sum reading (the same r, the band read on `r2_game`, the same rule); and the
  curve without the band's edges (r against R² over all 18, a quadratic, on play and on game-sum R²; "peaks in the middle" means a
  negative square term with its top inside the range, with its share of 10,000 shufflings of r).

## 2. I1045: QB rest-of-season thrown-touchdown ranges from a negative binomial

**Odds (the row's):** 70% that coverage reaches 78-85% with a better range score; range score +3% (80% +0.5% to +7%).

**Choices fixed here:**
- **The spread:** the package's own mechanism for the players' rest-of-season spread (I116, `calibrated(..., spread_cells)`): alpha
  and power per window of games left, fit on the latest 20% of the training window, around means from a model fit on the earlier
  80%. Only earlier seasons. Means don't change.
- **Against:** the saved ranges of the shipped run `eb589a2b` (Poisson), on the same rows.
- **Coverage:** the share of outcomes in q10 to q90, pooled and per season. **Range score:** mean pinball loss at 10% and 90%
  (q10, q50 and q90 together also shown). Interval: 90%, QB-seasons resampled.
- **Passes** if pooled coverage on 2016-2024 is 78-85% **and** the range-score gain's interval is above zero.
- **Earlier seasons (W14):** 2014-2015, the earliest the walk allows (first training season 2013). An interval wholly below zero
  there blocks shipping.
- **The chance of 1+** from the same distribution: log loss against `1 - exp(-mean)`, slope and calibration error against the bar
  (slope 0.9-1.1, error under 3 points). A reading: it doesn't decide the pass, and nothing new is published.
- **If it passes:** `thrown_rest_volume` draws its ranges this way; its history is saved as a second version in this worktree,
  version 1 (`eb589a2b`) stays, and no registry pin is changed here.

## 3. I631: the scorecard's interval drawn by whole seasons as well as weeks

**Odds (the row's):** 70% that at least 3 of the 5 below-interval replay forecasts come inside; 4 of 5 (80% 2 to 5).

**Choices fixed here:**
- **The interval:** each draw picks one backtest season, then as many of that season's weeks (of the live week numbers, with
  replacement) as were live. Middle 90%, 2,000 draws, the config seed.
- **The rows:** the 2026 replay of weeks 1-13 (`20261208T130304Z`), re-scored from a copy.
- **Passes** if at least 3 of the 5 (vacated-live snap share and carry share, line-play run blocking, dline-play front run defense
  and matchup stuffs) score at or above the new interval's low end.
- **Added beside, nothing replaced:** the week-only interval, `worse_than_interval` and the live flag stay exactly as they are.
- **A reading, not the rule:** how often each backtest season's own score falls inside the interval built from the other seasons.
