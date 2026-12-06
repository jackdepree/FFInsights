# 0080: dline-play v3 (the run rating net of the rusher) is not shipped; v2 stays pinned

**Date:** 2026-12-06 · **Decided by:** Claude (technical calls; the CEO approved the batch: "Please proceed with your recommendation and run N13 and N14 together now") · **Applies to:** `dline-play`, night batch N13

## Calls
1. **The carrier's rating** (`pcf.experts.dline_play.rusher`): outcome over last season's down-and-distance rate, every earlier designed run known before the kickoff, over (carries + 100). 100 is dline-run's pull, not refit.
2. **The candidate nets stuffs, not success**, because the stuff rate stays the target. The defense's window, the offense's habit that adjusts it, and last season's prior are all rebuilt on net residuals; pulls refit as v2's are. One candidate could ship; dline-run's success form was reported beside it.
3. **v3 doesn't ship.** It ties v2 on `front_run_next_game` (−0.11%, 90% −0.23 to +0.01), and a tie goes to v2 (rule k). No v3 history, no registry change; run `e460feda` stays pinned.
4. **The rating stays in the package**, tested, for I443 and I521. The ball carriers are cached apart (`interim/dline_play_build/carriers.parquet`), so v2's `runs` cache is untouched.
5. **A degenerate column is zeroed** in one diagnostic comparison: where the offense's net pull exceeds a million runs, `o_sn` is set to 0 (it broke the least squares; found after the first run; no shipping rule read that row).
