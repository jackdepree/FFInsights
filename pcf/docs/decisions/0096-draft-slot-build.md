# 0096: draft-slot's build calls

**Date:** 2026-12-13 · **Decided by:** Claude (technical calls, open to the CEO's veto) · **Applies to:** `draft-slot`, the `draft_pick` and `contract` tables

1. **Two new gateway tables**, `draft_pick` (the day after the draft; career summaries never carried) and `contract`. Both sources were already listed in DATA_SOURCES.md.
2. **A contract row is dated like its year's draft.** The source gives only the year signed; the brief counts a draft-year re-signing as before the draft. This leans early: not for in-season use.
3. **Team names:** OverTheCap's nicknames are mapped to PCF codes.
4. **Gone before the draft:** his latest deal signed by last season ran out after it, and he signed none with that team in the draft year. A player with no contract row stays (0.1% of incumbents).
5. **Drafted players with no nflverse id stay in, at 0** (9 picks, classes 2013-2024); the exploration dropped them.
6. **Usage benchmarks are fit on earlier seasons only** (W27), including the gate's (seasons before 2021). The exploration used all seasons.
7. **Training for class C is every class's seasons before C**, not only finished classes.
8. **Intervals resample players** (one row each in year 1); the board resamples team-seasons.
9. **Ranges** come from the 150 past out-of-sample forecasts nearest the new one, same career year when there are enough, in the spike form (decision 0014).
10. **Rung 2** is a ridge on hinges at picks 8, 16, 32, 48, 64, 100, 135, 170 and 220, with the curve by career year, position slopes and position growth shrunk by one strength, chosen on the last three training classes.
11. **Live is the 2026 class only.** Its draft rows are read; no 2025 row is, so the vault stays sealed. The 2025 class waits.
12. **Forecasts only for career years the training rows hold** (class 2014 has year 1 only).
