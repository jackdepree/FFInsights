# 0082: the harness counts a fitting seed's luck, and gets a post-game mode

**Date:** 2026-12-06 · **Decided by:** Claude (technical calls), night batch N6 (I45, I62) · **Applies to:** `pcf.validation`, used by every later build · **The CEO sees it before the merge** (a shared-module change)

## The changes

| # | Change | Default behaviour |
|---|---|---|
| 1 | `compare.compare_seeds(a_runs, b_runs, ...)`: one scored frame per fitting seed; each of the 2,000 draws picks a seed and resamples whole weeks. `Comparison` gains `seeds` (1 by default) | **Unchanged**: `compare` is what it was |
| 2 | `nulls.no_noise` also accepts a list of frames per side and then uses `compare_seeds` | **Unchanged** for one frame per side |
| 3 | `compare` now sorts its weeks before resampling. Before, `group_by` returned them in no fixed order, so the same rows could give slightly different interval ends from run to run | **A fix**: new runs repeat exactly. An old interval may differ from a re-run by resampling noise (it already could). A verdict sitting on zero could read differently |
| 4 | New `validation/postgame.py`: `after_game(calendar, lag)` (each game's `as_of`) and `assert_known(rows, known, at)` | New module |
| 5 | participation-live, participation-late and context-live take their moments (and context-live its training-row check) from `postgame` | Same moments on all 5,146 games 2006-2024 (`projects/retro/batches/n6_harness.txt`). One tightening: a training row with **no** known time now counts as late |

## When to use the seeded interval

A downstream baseline whose fit depends on a random seed (for example boosted trees with early stopping on a random split): pass five seeds. A model with no seed in its fit (`early_stopping=False`, linear, lasso on fixed folds) doesn't need it.

**Not decided here:** whether VALIDATION §5 should *require* it. It changes what passes (snap-leverage's leverage share reads "adds noise" with 3 of 5 single seeds and "neutral" with all five), so it is the CEO's call. VALIDATION.md is unchanged.

## Why not the alternatives
- **Turn off early stopping everywhere:** changes every tree model's numbers, and the saved histories higher layers read.
- **Average the seeds' forecasts:** a different model from the one that ships.
- **One runner for the post-game experts:** their grains, refits and scores differ (a play-by-player grid against a play table). What they truly share is the moment and the known-by check, so only those moved.

## Checks
`tests/validation/test_seeds.py`, `tests/validation/test_postgame.py`.
