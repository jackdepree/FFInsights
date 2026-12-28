# validation/

The validation harness (`validation-harness` project): everything that decides whether a model is honest and good. The bars come from `docs/VALIDATION.md`; the checks from `docs/ARCHITECTURE.md`.

| Module | What |
|---|---|
| `splits.py` | Walk-forward steps (week, season or event). **The only splitters in PCF.** |
| `backtest.py` | `run(expert)`: per-moment features, outcomes, then the walk. `walk` refits on rows known before each step. Vault and live seasons are refused unless opened. `write_history` |
| `scores.py` | Pinball, log loss, Brier, MAE, points gained, rank correlation |
| `compare.py` | "Beats": paired, resampled by whole weeks, 90% interval. `compare_seeds`: the same over several fitting seeds, each draw picking a seed too (decision 0082) |
| `postgame.py` | The post-game mode, for experts that describe played games: `after_game` (each game's `as_of`) and `assert_known` for their training rows (decision 0082) |
| `nulls.py` | Signal test (shuffled outcomes, 95 of 100 or 20 of 20) and the no-noise verdict |
| `calibration.py` | Calibration error and slope; range coverage by group; sharpness; `spike_report` judges a spike forecast part by part (decision 0014) |
| `leakage.py` | Checks 1-8 and 10, each with a planted leak in `tests/validation/planted.py` |
| `live.py` | The live run (`pcf ledger run`): the games due now, each model fit at the run's moment with the backtest's own `fit_at`, the input check, written to the ledger and pushed. `replay` remakes played weeks, marked as a replay. Each model runs in its own process (`job.py`) with a time limit, and every run leaves a heartbeat (decision 0084) |
| `adapters/` | Live forecasts for experts that make them in their own pipeline, not the Expert contract: that pipeline's own code at the run's moment (decisions 0085-0087, 0089-0092). `truth.py` holds their outcomes and pinned backtests for the scorecard |
| `share.py` | A project's variants run in one process and build their features once per moment (decision 0088) |
| `paper.py` | Paper bets in the ledger: environment's wind bet (`pcf ledger wind-bet`, after each scheduled ledger run), today's forecast, the frozen lean, one write-once model; `grade` scores the record (decision 0057, calls 32-36) |
| `inputs.py` | The input check: each input's fill rates in a live run against a backtest. It catches data that never arrives, which the leakage checks can't |
| `sanity.py` | Shared football-sanity rules and the CEO's review lists |
| `consistency.py` | The second test every new measure gets: does it repeat week to week (odd against even weeks) and season to season, with a 90% interval; `noise` when the week-to-week interval reaches 0. Results go in `projects/CONSISTENCY.md` |
| `crossed.py` | Splitting a number between two owners (passer and receiver, QB and coach): one side's effects with the other's removed, the pair's own variance from adjacent seasons, earlier-seasons expected values, the share of a rate's spread beyond binomial luck (night batch N29) |
| `pullback.py` | The pull-back null (I188, aging): does a label's effect on a measure survive his own level (his earlier seasons' walk-forward forecast)? `pullback_null` gives the raw effect, the effect beyond his level (90% intervals from resampling players) and a verdict: beyond the pull-back, the pull-back, or no effect |
| `misses.py` | Where a model misses: the dated lens list (`LENS_LIST`), the tags that stand out, `misses.parquet`. On every player-game scorecard; `pcf misses <id>` for a saved run. A new list is a new date, never an edit |
| `scorecard.py`, `validate.py` | One validation run and its HTML scorecard, recorded in MLflow (`pcf backtest <id> [--variant v]`). Baselines rerun at the model's run (`at_run`), benchmarks at their own |
| `attribution.py` | Whose doing is an outcome: the outcome expected from earlier seasons, crossed random effects fitted together with each one's share of the lasting difference, and fixed effects taken out for within-group slopes (the run page's tests) |
| `kit.py`, `on_off.py`, `audit.py`, `see.py` | The autopilot's test cards, their audit log and report (`projects/autopilot/AUDIT_PLAN.md`), and the "can we see it?" check before a card |
| `toy.py` | The harness's own toy expert (`validation-harness`): recent PPR points |

- **Random splitters (`KFold`, `train_test_split`) are banned everywhere else**, and a test scans the package for them.
- Every threshold comes from `docs/VALIDATION.md`. A change to one needs a reason and the CEO's agreement.
- A new check gets a planted leak and an honest twin in the tests, or it can silently stop working.
