# WAR version 8: rules, written before the build

2026-12-28. Three changes and nothing else: VOE leaves the weekly forecast (nothing replaces it), the board's VOE comparison column counts this season's plays, and the board's flags are computed on the final `war_season`. Version 7 stays the version in use.

## What is already known
The first change was measured in a research script ([`disagree/without_voe.txt`](disagree/without_voe.txt), F1630) on 2020-2024, teams resampled: offense +0.049% of the error removed (90% -0.026 to +0.134), defense -0.475% (-0.798 to -0.169), defense without 2021 -0.06% (-0.39 to +0.25). So the error numbers are not a new test. The CEO and the strategy chat have accepted that cost. This build checks that the real code gives the same thing.

## What is compared
Version 8 against version 7's saved run (`2793e2786d7645f1a76142f18ca3629c`), 2016-2024.
- Offense and defense weekly forecast error, pooled 2020-2024 and by season 2018-2024, teams resampled, share of version 7's squared error removed.
- The board: the 20 largest movers, and how many flags changed.
- The player-value history.

## Pass lines
1. **Cost:** the pooled 2020-2024 figures match the research script's to 0.01 of a point. **Stop and report, without tuning,** if the defense is worse than -0.80% or the offense worse than -0.10%.
2. **VOE is out:** scrambling every VOE value leaves the version 8 forecast identical (largest change 0).
3. **Nothing else moves:** every column of `history.parquet` except `voe_points` matches version 7 (team-capital reads `points` and `forward_points`). The unit forecast's inputs other than VOE's match too.
4. **Play counts:** VOE's saved offense `chances` equal my raw-play counts pooled over three seasons at 1, 0.5 and 0.25 (so the count definition is VOE's), and the board column then uses this season's count alone. Defense `chances` are already one season's; checked, not changed.
5. **Flags:** recomputed from the final board's `war_season` and `voe_war`, they match every row.
6. **Leakage checks** version 7 passed pass again: future deletion, `Pg` shuffled (100 copies), the planted column, range coverage, opponents shuffled.
7. **Rebuild:** my own fits, sharing no forecast code with the package, give the deciding error numbers to 0.01 of a point.

## Side finding, not a change
Is the defense's loss the opponent step learning its weight from too few seasons early on? Read the step's fitted weights season by season, with and without VOE. **No alternative is tried in this build.**

## Claude's odds
| Claim | Odds |
|---|---|
| Line 1 holds (same figures as the research script) | 95% |
| Line 3 holds (no player value moves) | 90% |
| Line 6 holds (every leakage check passes) | 90% |
| Line 7 holds | 95% |
| The board has a different number of flags than version 7's | 85% (middle 15 flags change, 80% range 5 to 40) |
| The opposing offense's weight is further from its settled value without VOE in 2020 and 2021, and close by 2023 | 90% (already seen in the research recheck) |
