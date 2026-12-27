# 0128: outcome-distributions v1, the build's technical calls

2026-12-27. Results: [`projects/outcome-distributions/RESULTS.md`](../../projects/outcome-distributions/RESULTS.md);
the bets and rules: [`BUILD_BETS.md`](../../projects/outcome-distributions/BUILD_BETS.md). The CEO can
veto any call.

1. **The range function lives in `composites/outcome_distributions`.** It moved from
   `fantasy-projections`, whose `ranges.py` now re-exports it (same logic, same names). The function
   reads no forecaster's code; `fantasy-projections` depends on it, and it depends on nothing.
2. **Smooth quantile lines are the shipped range** at every depth. Splitting (tiers for the top 30,
   smooth below) tied it (I1031), and a tie goes to the simpler one.
3. **All-in ranges aren't the default.** They beat position-and-tier ranges, their written rule, and
   lose to smooth ranges fit on the same listed players. The code stays.
4. **q95 and q99 are fitted** (a generalized Pareto curve past the 90th percentile), flagged small:
   the gain is in 2020-2021, and later seasons tie the counted ones.
5. **The saved histories** are the function applied to `fantasy-projections`' pinned `lasso` and
   `ecr_blend` histories, one folder per forecast, pinned in the registry's `history_runs`. They are
   outputs, not inputs of the function.
6. **The stacking tool's optimizer** is an exact integer program (`scipy.optimize.milp`), not the
   test's random lineups: it takes the highest-projected lineup holding the stack, and leaves room
   for the cheapest listed defense (it has no defense projection).
7. **Salary-test projection for 2014-2021** is a walk-forward least squares of DraftKings points on
   salary, last-8 points and team total, because our forecasts start in 2019.
8. **The registry's dependency is turned round:** `outcome-distributions` no longer depends on
   `game-simulator` (it reads nothing of it), and `fantasy-projections` now depends on
   `outcome-distributions`.
9. **The all-in comparison with smooth ranges was added after the first result.** No written rule
   was loosened; this one is stricter.
10. **The vault** is `build/vault.py`, with its four pass rules written before 2025. Not opened.
