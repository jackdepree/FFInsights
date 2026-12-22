# 0101: walk-forward expectations replace two of nflverse's columns

**Date:** 2026-12-17 · **Decided by:** Claude (technical calls, open to the CEO's veto) · **Applies to:** the `play` table, `opportunity-quality`, `qb-talent`, `stabilization`, team tendencies (`schemes-v2`, `td-expert`) · **Asked by:** expectation-audit's brief

nflverse fits its expectation columns once, on seasons through 2019, so a backtest before 2020 reads a model that had already seen the season. The rules that chose each call below were written first (`projects/expectation-audit/build/BUILD_BETS.md`).

1. **Expected yards after the catch (xYAC)** is now ours, `pcf_xyac` in the new part `play.xyac` (`src/pcf/data/tables/catch_expected.py`), beside `pcf_cp`: each season's model trains on up to 10 earlier seasons from 2006 (at least 1, so 2006 is empty), boosted trees on depth, field position, distance, down, middle or not, clock, score and roof. `opportunity-quality` and `qb-talent` read it.
2. **`stabilization` keeps nflverse's xYAC** (the CEO, 2026-12-17: "Keep nflverse's"). With ours, next season's yards-after-catch forecast correlates worse with what happened (0.173 to 0.160; 90% interval of the change -0.026 to -0.001), which the pre-registered rule counts as clearly worse. All of that gap is in target seasons to 2019, where nflverse's model had seen the data; from 2020 the two are equal (`build/yac_era.txt`). That pattern is what the leak would produce; the CEO saw that argument as an open question and kept the rule's answer.
3. **`xpass`:** tendencies and `stabilization` read `pcf_xpass` (already built for `pace`), not nflverse's. A recentred nflverse `xpass` (I878) beat it on play log loss but lost on the next game's pass rate, so it isn't used.
4. **Expected points, win probability and completion probability stay nflverse's** (`build/step3.py`). No consumer was clearly better on ours: team-efficiency on walk-forward EP (`build/ep_compare.txt`; the offense's rest of season is clearly worse), qb-talent and stabilization on `pcf_cp` (`build/compare_s3_cp.txt`), and the neutral-play flag on walk-forward WP (3.0% to 4.3% of plays flip, `build/step3_wp.txt`). Both sides of the EP test were rebuilt from the current raw data, since the stored efficiency table predates nflverse's last revision of its EPA.
5. **`voe` still reads nflverse's `xyac_mean_yardage` and `cp`.** It wasn't in the brief's list of consumers, so it is left as a follow-up.
6. **Duplication to remove later:** `experts/player_style/expected.py` fits its own yards-after-catch and completion models (different inputs, from 2009). Moving it to `play.xyac` needs its own rerun.
7. **The build ran on a copy of `data/`** inside its worktree, so no shared table changed. **After the merge**, the shared tables need rebuilding: `play.xyac` (every season), `team_game.tendencies`, and `player_game.opportunity` with `play.xfp`.
8. **`td-expert` takes `pcf_xpass` although the pre-registered rule fired** (the CEO approved the exception, 2026-12-17: "Keep the swap"). Three rest-of-season variants are clearly worse, by 0.01% to 0.04% of their loss (`build/td_schemes_compare.txt`). Kept because the brief ordered the swap, the column is shared with `schemes-v2`, and the old side had a small look-ahead; the last reason was found after the result. No second, nflverse column is added for `td-expert`.
9. **Live-now stays dropped** (the brief's rule, F850; the CEO, 2026-12-17: "No, leave it dropped").
10. **H260 closed as failed** (2026-12-17, W39): the proposed verdict and what "matters" means were put to the CEO, who replied without objecting.

## Addendum, 2026-12-17: voe reads our expectations too (night batch EA1, I879)

- voe now reads `pcf_cp` and `pcf_xyac` from `play.xyac` in place of nflverse's `cp` and `xyac_mean_yardage`, as the
  table defines them (a throwaway has a completion chance in ours; nflverse's is empty there).
- Why: a tie ships the swap, so projects share one set of expectations. Its shipped values are identical
  ([EA1](../../projects/retro/batches/EA1.md)).
- voe's cached plays are rebuilt automatically when they lack the new column.
