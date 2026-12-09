# 0093: player-style build: the feature table, its sort, its shrinkage and its tests

**Date:** 2026-12-09 · **Decided by:** the CEO agreed the brief (a feature table, "Yes, feature table"; the no-noise target, "Approve the target", 2026-12-08). The calls below are Claude's technical calls, listed for veto at the merge. · **Project:** `player-style`

**Calls:**
1. **The no-noise target is computed from player-season sums** in the yardstick's units (receiving yards a dropback for WR and TE, scrimmage yards a snap for RB, EPA a dropback for QB), each season's and group's average out, both seasons over the group's volume bar. It is not read from the 48-variant crude forecaster's boards; the deployed use is tested separately on the receiving rest-of-season board (B14).
2. **Shrinkage:** one k per cell from the split halves (odd against even weeks) and the players' spread, from seasons up to the row's only; the estimate is a three-season mean (weights 1, 0.5, 0.25 times chances) shrunk toward the position-and-role mean. The three-season form beat one season (+8.3% of squared error, 90% +4.9 to +11.1), so it ships; a tie would have gone to one season.
3. **Portable list:** the movers design (`owners` bars), re-run for every season S on pairs whose next season is S or earlier (`sort_walk`). Movers' interval is a 300-draw resample of movers only (the walk re-sorts 15 seasons). The held-out tests use the list as of 2020 (the training seasons); the earlier-seasons check uses the list as of T-1.
4. **Data through the gateway** one season at a time (play, with participation's columns, and the roster), cached under `interim/player_style/`. Seasons before 2016 have no participation, so only play-by-play measures exist then; their team is the side of the plays he is named in.
5. **Over-expected measures are refit on earlier seasons** (W27): expected yards after the catch and completion probability from boosted trees fit on 2009 to S-1 (air yards, pass location, down, distance, field position, QB hit). They start in 2011. nflverse's `xyac_mean_yardage` and `cp` are not used.
6. **Tackle measures are road games only** (`rd_` sums), so the home scorer drops out (H194). The non-road tackle cells are not candidates.
7. **Candidate cells:** 82 (the CEO's measure list by position group), minus the RB personnel cells (the brief). Separation (NGS) is not a candidate: NGS is not served by the gateway yet, and the brief's starting table leaves it out (idea I700).
8. **QBs have no roles-archetypes row,** so a QB's baseline is his own last season alone; rung 4 leaves QBs unchanged.
9. **A table column enters a test season's ridge only if at least half the training rows have it** (a cell built from data the training rows lack, such as man or zone before 2018, made the earlier-seasons check blow up before this rule: -24 points from one nearly constant column).
10. **Rung 4** uses roles-archetypes' own walk (`space.walk`) with the cell list's offensive cells as extra columns (shrunk centred rates, 0 where a player lacks the cell); the refit coordinates replace z0-z5; a control refit without the table is run beside it. Nothing of roles-archetypes' output is replaced.
11. **Nulls:** a joint shuffle hands each player's whole table to another player of his group and season (training and test rows), 19 copies through the same walk. Ridge and the PCA have no seed (decision 0083, call 1), so one fit is enough.
12. **No-noise read for the point forecast:** the squared error's gain interval and the absolute error's gain; the ridge has no range of its own, so the range-score form of VALIDATION section 5 is not computed (a departure from BUILD_BETS B16's wording).
13. **Saved:** `outputs/player-style/<run>/history.parquet` (portable rows by season) and `cells.parquet` (the 2024 sort).

**Why:** the brief, the exploration's F640-F644 and the second look's case against.
