# 0140: a back's catches count at half in WAR's player values (version 7)

2026-12-26. The CEO: "Yes we can give half credit to the backs during their catch." I1523, tested in [`debate/credit/TESTS.md`](../../projects/debate/credit/TESTS.md); numbers in [`war/backs/RESULTS.md`](../../projects/war/backs/RESULTS.md).

1. **Player values only:** history's `rate`, `points`, `season_points`, `forward_points`, next season's mean and range, and the board. On a target to a back (his group that season is RB, fullbacks included) the back counts half the play beside his runs and the passer half. Receivers' and tight ends' own touches don't change; one payment for every target (I1524) isn't settled.
2. **The weekly forecast keeps version 6's numbers**, because backs' catches made 2018's offense forecast worse (season-weeks resampled: -4.6 to -2.3, on version 5). It reads `ratings.involvements`; the values read `ratings.value_involvements` (`run.player_values`). Keep them apart.
3. **The share is one setting,** `ratings.BACK_TARGET_SHARE = 0.5`, so splits by kind of throw (H386, H387) can replace it if they hold. They weren't tested or used.
4. **Touches for reliability are whole touches:** the 50-touch floor, the stabilization point and the grade count a target as one. The share changes means and values only.
5. **The sizing multipliers are refit on the new values,** as in the test, so other positions' forward values move a little (and DL and LB season values, through the hits multiplier). F1523's all-1.0 case didn't happen; the rule is unchanged.
