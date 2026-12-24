# 0113: player-opportunity round 3, the technical calls (2026-12-23)

The team's players add up to the team ([brief](../../projects/player-opportunity/BRIEF_round3.md), [results](../../projects/player-opportunity/RESULTS.md)). Any of these can be vetoed before the merge.

1. **The new rung is its own module**, `composites/player_opportunity/pies.py`, and both the saved history (`run.save_history`) and the live adapter make the next game through `pies.next_forecast`, so they can't drift apart.
2. **The shipped forecast is the two pies and room rank** (both passed). Per position and target, a line on the raw product, `nohist` and the columns, fit on games played from 2017. The shipped forecast is not an input.
3. **2017 is fit on itself**, only so the ranges have a first season of misses. No score reads it.
4. **Ranges are I340's method around the new middle**, every dispersion learned on the new rung's own earlier forecasts (before, only backs' thirds used the shipped recency weights; the rest a one-weight walk). Rookie lift off.
5. **The history's model version is `rung4_pies`.** The forecast shipped before is kept beside it as `targets_rung2`, `carries_rung2`, `opps_rung2` (means). `_kickoff` (rung 2 with the line) has no columns: it is not the new rung at kickoff.
6. **The live run now waits for `participation/active`** as well as `trees_week` (`validation/live.py`), for room rank.
7. **The live position mix reads 2025 as past games**, as his state and the team's volume already do. No 2025 game is scored or trained on.
8. **`ranges.forecast_walk` is kept** for N27's saved check scripts; nothing shipped calls it. `retro/batches/n27_games_check.py` calls the old `save_history` and no longer runs as written.
9. **Rest of season and next season are unchanged** (I149: the reconciliation failed there).
