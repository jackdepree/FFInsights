# 0094: qb-talent's second build: four ideas tested, one small input shipped as code, the live run unchanged

**Date:** 2026-12-10 · **Decided by:** Claude's technical calls, listed for the CEO's veto at the merge. The CEO picked the build (2026-12-10: "qb-talent"). · **Project:** `qb-talent` · **Bets:** `projects/qb-talent/build/BUILD2_BETS.md` (committed before any run, d987e59) · **Results:** `projects/qb-talent/RESULTS2.md`

**Calls:**
1. **I650 (QBR) does not ship.** Added to rung 2 beside the backup-start offset it scores −0.07% (90% −0.33 to +0.19) on EPA a dropback, 3 of 9 seasons positive, beside 19 shuffled copies' best +0.04%. A tie goes to the simpler forecast. qb-talent's next-game forecast is unchanged.
2. **I560 (carry share) passes and ships as code only:** `pcf.experts.qb_talent.share.carry_share_before` (previous 16 games, 4 needed, strictly earlier weeks). No adapter reads it, so **the ledger records nothing new**. Wiring it into a rushing forecast, or the ledger, is the CEO's call (RESULTS2.md, question 1).
3. **I571 does not ship** (sizing the drift by games left ties the constant drift: +0.03%, weeks 0.00 to +0.06; the thirds still land at 82.7 / 81.2 / 78.5%). **I565 does not ship** (the re-walk ties the pinned history on the same target: +0.04%, −0.26 to +0.33), so the saved histories downstream experts train on stay pinned.
4. **The five-seed rule (0083):** the yardstick's lasso has no seed (five single-seed runs are identical to two decimals), qb-talent's walk is least squares: one fit each, five seeds are run and averaged anyway for the carry-share test (`b2_common.seed_mean`).
5. **Pass rule wording:** the BUILD2_BETS rule asked for "6 of 9 test seasons"; the rushing yardstick board scores only 2019-2024, so I560's season clause reads as two-thirds (4 of 6). It met it (4 of 6); stated here because the bets page said 9.
6. **I565's scoring:** both walks are scored against the pinned target (the same target for both), which is the fair comparison; scoring against the re-walked target gives the re-walked forecast +0.60%, but that is the target and the input sharing one baseline, not skill, and is reported as such.
7. **I571's comparison base is I244's constant drift (N6's added form), not the shipped range**, because I571 asks whether sizing by games left beats a single drift. Both comparisons are reported.

**Live check (decision 0086's path):** `live.replay([10], models=[("qb-talent/live","")], send=False)` ran locally into the trial folder (never pcf-data): 24 s, no failures, both models written (`qb-talent/next_game`, `qb-talent/value`). Nothing in `validation/live.py`, the adapter or any qb-talent forecast changed in this branch.
