# 0110: `fantasy-projections` v1, the build's technical calls

2026-12-24, the build. Each is Claude's call and open to the CEO's veto.

1. **The ECR track sits on the lasso, not the net.** The net has the lower score (1.2125 against 1.2159 on version 3) but only ties the lasso, so the ladder stops at the lasso, and ties go to the simpler model. The blend on the net does beat the blend on the lasso (+0.32%, +0.06 to +0.64; version 2: +0.34%). The build first ran the blend on the net and switched after both were seen. On version 2 the net also lost to the lasso on 2019-2021 (−0.54%, −1.01 to −0.05); on version 3 that is a tie (−0.37%, −0.79 to +0.07), so it is no longer a reason. **The blend stays on the lasso for the rerun (the build chat); the CEO has neither vetoed it nor chosen the net. To confirm before the vault opens.**
2. **Vacated-live and who-takes-over are left out of the shipped models.** Neither changes the overall score. Vacated-live helps departure rows a little (+0.27% lasso, clear; +0.75% net, not clear), which the brief reports but doesn't pass on.
3. **The yardstick is Sunday and Monday games** (12,650 rows), as the brief words it. The exploration also scored 607 Thursday, Saturday and Friday rows; the reproduction and the model-against-model pairs report them, but the bar is now fitted and read on Sunday and Monday rows only.
4. **The ECR bar is the ridge** with smooth ranges, the best of lasso, ridge and isotonic on the test rows. Choosing it on the test rows favours the bar, not us.
5. **Each model's range method** (tier steps or smooth lines) is picked each week on its own past loss. Smooth needs 200 earlier rows.
6. **Catch rate comes from box scores**, shrunk and decayed, as in the exploration, not from `skill-over-expected` as the brief's "Builds on" table says.
7. **The crude forecaster's next-game lassos have no registry pin.** Their saved runs are named in `sources.CRUDE_RUNS` until pins are added.
8. **`dline-play` stamps its rows at kickoff** though the value reads earlier games only. It is joined by kickoff, feeds only H276's and I1013's tests, and is left out of the scramble check.
9. **`gateway.stored_outputs` gained `root`, `run_id` and `last`** (shared code), so a worktree can read the main checkout's histories and never load the vault season.
10. **The blend's weight** is chosen per position and week on the tier-range loss of earlier weeks.
11. **Version 3 of `player-opportunity` replaces version 2** (the CEO, 2026-12-24: "Merge player-opportunity, publish it, and rerun fantasy on it"): same procedure, selection rules and seeds, no new tuning. Version 2's run is kept beside it (`build/14_versions.py`).
12. **The net is published beside the lasso**, as the brief says, now that the earlier-seasons check no longer flags it.
