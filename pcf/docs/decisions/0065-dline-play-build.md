# 0065: dline-play's build, its technical calls

**Date:** 2026-11-30 to 2026-12-01 (overnight, after line-play's build) · **Decided by:** Claude (technical calls, for the CEO's veto) · **Project:** `dline-play` (the build of the agreed brief, `projects/dline-play/BRIEF.md`, "The build (agreed 2026-11-30: "1a")"; the CEO's go: "Please run both line-plays and the player opportunity builds."; the order "2a": after line-play, so rung 4 reads its history) · **Results:** `projects/dline-play/RESULTS.md` · **Odds:** `projects/dline-play/build/ODDS.md`, written before any result · **Vetoes:** open

Every call below is a technical call (CLAUDE.md, "Technical calls and taste calls"). The CEO may veto any of them before the merge. The taste calls are questions in RESULTS.md ("Open questions for the CEO").

## The data (`data.py`)

1. **Dropbacks and team games are line-play's caches** (`pcf.experts.line_play.data`): the same gateway reads, cached once. This build reads only what line-play doesn't have, through line-play's views of the gateway.
2. **A designed run:** a regular-season rush with no scramble and no kneel. **A stuff:** no gain or a loss.
3. **Time to throw** (participation, retrospective) feeds only rung 2's time-binned prior (H156's variant), from completed seasons.
4. **The pass front:** roster DL, or a depth-chart DE, DT, NT or OLB. The roster's position is only DL, LB or DB, so an edge OLB is found by his depth-chart label. Roles-archetypes' groups are retrospective and aren't read in season.
5. **Defensive player games:** defensive snaps (known a day after) and PFR's pressures (known about 8 days after), 2018 on.
6. **The 2025 vault stays closed.** No cached table holds a season after 2024 (the vault check).

## The frame (`frame.py`)

7. **One row per game and offense, read from the defense's side** (`dft`). The base is line-play's offense frame (its residuals, PFR's live league means and the offense's own windows). This build adds the defense's side and the runs.
8. **The live cells** are last season's: down × distance band × shotgun for sacks and hits and for sacks, and down × distance for stuffs. 2006 has no last season and is burn-in.
9. **The habits:** each side's previous 16 known games, pulled toward 0 by 300 dropbacks (150 designed runs or carries). These are line-play's fixed guesses, not fit.
10. **The adjustment (I260):** the defense's residual less the offense's habit before each game, and the offense's less the defense's. It is the additive fit's first step, not a full alternating fit, so it stays cheap and live.
11. **The windows:** each side's previous 8 games whose input was known before the kickoff, looking back at most 12 games (line-play's `prior_window`).
12. **The matchup's pressure target** is pressure (participation's flag, or a sack) less the league's rate in its season × down × distance × shotgun cell, 2016 on. The cell has no rusher count: the brief's situation leaves it out, and the rush count is the defense's own choice.
13. **The front's own targets** (rest of season, next season, `front_*`) also take the offense's season habit out, with this game left out. Line-play's poe took the defense out the same way.
14. **The stuff target:** stuffs less the season × down × distance cell.
15. **Yards before contact allowed:** PFR's opposing runners' yards before contact a carry, less the season's league average, 2018 on.
16. **The sack target:** sacks less the season × down × distance × shotgun cell.

## The ladder (`ladder.py`, `report.py`)

17. **k (the pull)** comes from `pcf.validation.stabilize.components` on team-seasons, the defense's or the offense's, fit through the season before the row's. A source's first season borrows its own.
    - The defense's pass pull is 585-717 dropbacks.
    - The offense's is about 250, line-play's.
    - The defense's stuff pull is 228-251 designed runs.
18. **The raw window** (I260's comparison) uses the adjusted window's k, so only the adjustment differs.
19. **Every rung is a walk-forward weighted least squares fit with an intercept.**
    - Weights are dropbacks with a pressure read (designed runs for stuffs).
    - Each fit needs 200 earlier rows.
    - Rung 0 is the intercept: the league's rate in the situation.
20. **The expert's bar** (the brief: "its values shuffled among defenses in the same week"):
    - The defense's columns are shuffled among the rows of the same season-week.
    - The offense's side stays as it is.
    - Base and copies are refit through the same walk.
    - Intervals resample the defense's team-seasons.
21. **Rung 2's prior:** the defense's last completed season of the front's own target, pulled by its own k (pressure from participation, and stuffs).
22. **H156's variant:**
    - last season's pressure on throws, read in the season's four time-to-throw quartiles with equal weight;
    - plus its sacks over expected;
    - both pulled with the pressure prior's k.
23. **Rung 3's rushers:**
    - **A rusher's rate:** his PFR pressures over his pass snaps, in every earlier game known before the kickoff since 2018. His pass snaps are his defensive snaps × his team's dropback share in that game.
    - **The pull:** toward the front's league mean by k pass snaps, from `stabilize` on player-seasons (89-103).
    - **The expected front:** the previous game's regulars, those with 40%+ of the team's most defensive snaps.
    - **Weights:** the average weights each rusher by his snaps in that game.
24. **The star (I261)** is the top pulled rate among the front's regulars in 2 or more of its last 4 games. He is out if he isn't in the expected front: 16% of games, 2019-2024.
25. **The power mean's p** (1, 2, 3 or 4) is picked for each target season by the earlier test seasons' walked error. The first target season uses the season before.
26. **Rung 3 is tested beside rung 1,** because rung 2 tied.
27. **Rung 4's histories:**
    - **What it reads:** line-play's `pressure_next_game` (pinned as `line-play/in_season` v1 = run 957d3152 in the registry's `history_runs`, added on this branch) and qb-talent's `talent_epa_per_dropback` (v2), in place of the offense's own effect.
    - **What ships (rule k):** line-play's forecast and the defense's effect. qb-talent's talent ties beside it (+0.20%), and the offense's own effect ties beside the two histories (+0.08%).
28. **Rung 5 (trees):** scikit-learn's histogram gradient boosting on rung 4's columns (depth 3, 200 steps, 100 rows a leaf). It runs because rung 4 cleared.
29. **No rung 3 for the run front.** The exploration found free data's player run measures too weak to see links, and the brief kept them out.
30. **Test seasons:**
    - pass, 2018-2024;
    - PFR and rungs 3-4, 2019-2024 (their fits need a season);
    - stuffs, 2018-2024;
    - the earlier-seasons check, 2008-2015.
31. **The range** is line-play's: a normal range with variance a + b / n, fit on earlier seasons' squared misses.
32. **Next season:**
    - the defense's team-season pairs, walked by target season, needing 60 earlier rows;
    - the copies shuffle within the target season;
    - the pass rating is the retrospective one, the run rating the stuffs.
33. **The front's own ratings are scored against the league average** on its own target (the offense's habit out), for rest of season and next season (B14, B15, B23). The brief's "beside the offense's side" applies to the matchup, where the offense is a column.
34. **Sacks:**
    - **The base:** the offense's sacks-and-hits and sacks effects.
    - **The test:** the defense's sacks-and-hits effect, added.
    - **Why not the defense's own sacks:** their pull is huge (the sack is the offense's, H153), so they are read beside it, not shipped.

## Downstream, checks and outputs

35. **The yardstick:** each board row's game and team are joined to the defense it faced. The columns are the pulled effects: `d_sh`, `d_st` and last season's stuffs. They are scored alone and beside efficiency and participation, with 19 copies. Next game only (the brief).
36. **The leakage checks:** the code scan, known-at (every window of both sides, the prior, line-play's saved forecast), future deletion (8 cutoffs, 180 rows), shuffled test labels and the vault. All pass (`build/leakage.txt`). Future deletion recomputes this build's habits and windows. The base's offense columns are line-play's and are covered by line-play's own check.
37. **What ships** (rule k; `history.py`, run 99575a2f):
    - **`matchup_pressure_next_game`:** rung 4, line-play's forecast plus the defense's effect.
    - **`matchup_pressure_next_game_own`:** rung 1, for rows without line-play's history.
    - **`matchup_sack_next_game`.**
    - **`matchup_stuff_next_game`:** rung 2.
    - **The front's own ratings:** `front_pass_next_game`, `front_run_next_game` and `front_run_rest_of_season`.
    - **Between seasons:** `front_pass_season`, `front_run_season` and `front_run_next_season`.
    - **Not shipped:** the front's pass rating for the rest of the season and next season. Neither beats its copies (B14, B15).
38. **One registry id** (`dline-play`), cadence `[in_season, retrospective]`, two history variants, as line-play.
39. **Reuse, not copies:** the walk, the gain, the shuffle, the range and the window are imported from `pcf.experts.line_play`. Two experts now lean on them, so they belong in a shared module (rule j). That's a follow-up, not done here, so line-play's merged code doesn't move under it.
40. **line-play's history pin** (`history_runs` in the registry) is added on this branch, which holds line-play's build. It merges with both.
41. **I303, born from the misses:** the shipped pressure forecast over-forecasts weeks 13+ (−0.59 points), as line-play's did. A weeks-13+ term was tested with odds written first (`build/ODDS.md`): beside rung 4 on 2019-2024, and beside rung 1 on sacks and hits on 2008-2015 and 2018-2024 (`report.late_season`, step `late`). It ties everywhere and is killed.
42. **Seeded shuffles run on sorted rows.** The re-run check (W18) found the next-season copies' best moving between runs: `group_by` returns team-seasons in a different order each time, and the seeded shuffle follows row order. The season pairs and the stand-in's team-seasons are now sorted before any shuffle or resample. Every real gain, interval and verdict was the same before and after.
