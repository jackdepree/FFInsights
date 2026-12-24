# 0110: `fantasy-projections` v1, the build's technical calls

2026-12-24, the build. Each is Claude's call and open to the CEO's veto.

1. **The ECR track sits on the lasso, not the net.** The net has the lower score (1.2145 against 1.2177) but only ties the lasso, so the ladder stops at the lasso, and the net does worse than the lasso on 2019-2021 (−0.54%, −1.01 to −0.05). The blend on the net does beat the blend on the lasso (+0.34%, +0.05 to +0.73; +0.78% of it in 2022, about +0.1% after). The build first ran the blend on the net; it was switched after both were seen. **To confirm before the vault opens.**
2. **Vacated-live and who-takes-over are left out of the shipped models.** Neither changes the overall score. Vacated-live helps departure rows (+0.6% lasso, +1.0% net), which the brief reports but doesn't pass on.
3. **The yardstick is Sunday and Monday games** (12,650 rows), as the brief words it. The exploration also scored 607 Thursday, Saturday and Friday rows; the reproduction and the model-against-model pairs report them, but the bar is now fitted and read on Sunday and Monday rows only.
4. **The ECR bar is the ridge** with smooth ranges, the best of lasso, ridge and isotonic on the test rows. Choosing it on the test rows favours the bar, not us.
5. **Each model's range method** (tier steps or smooth lines) is picked each week on its own past loss. Smooth needs 200 earlier rows.
6. **Catch rate comes from box scores**, shrunk and decayed, as in the exploration, not from `skill-over-expected` as the brief's "Builds on" table says.
7. **The crude forecaster's next-game lassos have no registry pin.** Their saved runs are named in `sources.CRUDE_RUNS` until pins are added.
8. **`dline-play` stamps its rows at kickoff** though the value reads earlier games only. It is joined by kickoff, feeds only H276's and I1013's tests, and is left out of the scramble check.
9. **`gateway.stored_outputs` gained `root`, `run_id` and `last`** (shared code), so a worktree can read the main checkout's histories and never load the vault season.
10. **The blend's weight** is chosen per position and week on the tier-range loss of earlier weeks.
