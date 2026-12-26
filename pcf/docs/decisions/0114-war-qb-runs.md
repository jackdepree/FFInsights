# 0114: WAR's season value counts a quarterback's own runs

**Date:** 2026-12-25 · **Decided by:** the CEO ("Yes war's season value count a qb's run") · **Applies to:** `war`, the board's season value only

1. **What counts.** His scrambles and designed runs, as they went. Until now they were credited to nobody.
2. **Fumbled snaps are left out** (Claude's call, open to a veto). The play-by-play books them as his runs, at -1.8 points each. They aren't runs, and the center may be at fault. As before, nobody is charged.
3. **At half credit** (the CEO, the same day: "I think his runs should probably count for half as of now"), like a targeted pass. The other half goes to nobody yet: how to share a run among teammates is open (I1245 to I1247). `war_split_runs` keeps the full-credit version. It was at full credit for a few hours first.
4. **Unchanged:** `war_forward`, the multipliers, the weekly forecast and every other position. His runs didn't clearly improve a forecast (I1242).
5. **Rebuilt by** `python -m pcf.experts.war.split`. `war_split` is the value without runs; `war_season` now equals `war_split_runs_half` for quarterbacks.
