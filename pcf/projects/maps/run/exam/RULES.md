# The run exam: the rules that decide each claim

Sealed from the page's writer until the page is frozen. Written with no answer computed. Verdicts are **TRUE**, **FALSE** or **UNDECIDABLE**.

## Common definitions

**Data.** `PCF_DATA_DIR` (`pcf/data`), folder `raw/nflverse/`: `pbp`, `participation`, `ftn_charting`, `snap_counts`, `weekly_rosters`, `depth_charts`, `pfr_week_rush` (each `season=YYYY`), `schedules/games.parquet`, `ngs_rushing/ngs_rushing.parquet`. Seasons 2016-2024 unless a claim says otherwise; never 2025 or later. Regular season only (`season_type` or `game_type` == "REG").

**Team codes.** In every table map OAK→LV, SD→LAC, STL→LA before joining.

**Joins.** pbp to participation: `game_id` = `nflverse_game_id`, and `play_id`. pbp to FTN: `game_id` = `nflverse_game_id`, `play_id` = `nflverse_play_id`. Player ids: pbp uses gsis ids; snap counts and PFR use `pfr_player_id`; map through `weekly_rosters` (`gsis_id`, `pfr_id`) of the same season.

**DR (designed run).** pbp with `rush_attempt==1`, `qb_scramble!=1`, `qb_kneel!=1`, `two_point_attempt!=1`, `rusher_player_id` not null.

**Back, WR.** A player's position in a season is his most frequent `position` in that season's weekly_rosters rows (ties: first alphabetically). Back = RB or FB. **Back run** = DR whose rusher is a back.

**SNAP.** pbp with `play_type` in {run, pass}, `two_point_attempt!=1`, `qb_kneel!=1`, `qb_spike!=1`, `down` not null. A SNAP is a designed run (indicator 1) if it is also a DR, else 0.

**Measures.** Yards = `yards_gained`. Stuffed = `yards_gained<=0`. Success = `success==1`. Converted = `first_down_rush==1` or `rush_touchdown==1`. Inside run = `run_location=="middle"` or `run_gap=="guard"`. Outside run = `run_gap` in {tackle, end}. Box = participation `defenders_in_box`, non-null and above 0 (compared only within a season).

**Distance bins** for `ydstogo`: 1, 2, 3, 4-6, 7-9, 10, 11+.

**Missing regulars.** Order a team's regular-season games by week. A player is a **regular** going into game g (the team's 5th game or later) if his snap share (`offense_pct` for offense, `defense_pct` for defense) was at or above the claim's threshold in at least 3 of the team's previous 4 games that season. His position is his most frequent snap_counts `position` in those 4 games (ties: the latest). He is **out** of game g if he has no snap_counts row for that team-game or his share is 0, whatever the reason. A **without game** has at least one out regular of the claim's group. A **full game** is a 5th-or-later game with none.

**PAIR (paired difference).** The unit is a team-season (the offense's or the defense's, as stated). For each unit with rows on both sides: A = the measure pooled over the rows on the first side, B = pooled over the rows on the second side. D = Σ w·(A−B) / Σ w, where w = the number of rows behind A.

**STRAT (matched difference).** Within each stratum holding at least 5 rows of each group: mean of group A minus mean of group B. D = those differences averaged, weighted by the number of group A rows.

**Deciding.** The point estimate decides, unrounded. "At least X" is ≥, "more than X" is >. UNDECIDABLE if a minimum count is not met, or if more than 5% of the rows that need a join or a parsed field fail to get it (FTN, participation, roster or depth-chart match). For the depth-chart match in claim 1 the limit is 20%. Also report a 90% bootstrap interval (resample team-seasons, 2,000 draws, seed 1); it does not change a verdict.

**Smallest effect** below is about two standard errors, ignoring clustering, so a lower bound. Spreads used: yards per designed run sd 6.29 and stuff share 18.4% (sd 0.39), both from `projects/dline-run/EXPLORATION.md`; success sd 0.49 and a conversion share near 0.7 (sd 0.46) are textbook. SE of a difference = sd·√(1/n1+1/n0). Row counts are from counting only.

"Cause", "size" and "neither" are each claim's type.

---

## 1. Missing tackle and where the runs go (cause)
- **Group:** offensive regulars at position T, share ≥0.60.
- **His side:** the most frequent `depth_position` in {LT, RT} among depth_charts rows for him that season with `depth_team`=="1", `game_type` REG and `week` below game g's. No such row: drop the game. Without games where both sides are missing a tackle: drop.
- **Rows:** the team's DR with `run_location` not null. **Measure:** share with `run_location` == his side and `run_gap` in {tackle, end}.
- **PAIR:** unit = team-season × side; A = without games for that side, B = the same side's share in the team's full games.
- **TRUE** if D ≤ −0.02. **Minimum:** 50 units and 200 without games.
- **Rows available:** about 530 player-games with a known side, 223 team-seasons with a tackle out. **Smallest effect:** n1≈10,000, n0≈30,000, sd 0.40: about 1 point.
- **Checked:** F446, F928, F500, F590, F900, H182, H253, H328, H329, H331.

## 2. Shotgun handoffs (size)
- **Rows:** back runs, `down` 1-3. **Groups:** A `shotgun==1`, B `shotgun==0`. **Measure:** yards.
- **STRAT** by season × down × distance bin.
- **TRUE** if D > 0.4. **Minimum:** 5,000 rows each.
- **Rows available:** about 100,000 back runs. **Smallest effect:** 45,000 a side: 0.08 yards.
- **Checked:** F385, F565, F721, F842 (shotgun rate as a coach trait), F413, F414, H63.

## 3. Running quarterback and his backs (cause)
- **Starter:** games.parquet `home_qb_id`/`away_qb_id`. For each QB and team-season: his DR per start = his DR in games he started ÷ those starts. **Runner:** ≥2 starts and ≥3.0. **Pocket:** ≥2 starts and ≤2.0.
- **Rows:** back runs. **Measure:** yards.
- **PAIR:** unit = team-season with at least one of each; A = games started by a runner, B = by a pocket QB.
- **TRUE** if D ≥ 0.3. **Minimum:** 15 units.
- **Rows available:** 23 team-seasons, 163 runner starts and 217 pocket starts. **Smallest effect:** about 3,100 and 4,100 runs: 0.3 yards.
- **Checked:** F62, F183, F561, F671, F390, F866.

## 4. Where team differences come from (neither)
- **Rows:** back runs. For each team-season: X = mean of min(yards, 10); Y = mean of max(yards−10, 0).
- Subtract each season's mean across teams from X and from Y. Compare the variance of X with the variance of Y over all team-seasons.
- **TRUE** if var(Y) > var(X). **Minimum:** 250 team-seasons.
- **Rows available:** 288 team-seasons, about 360 back runs each. **Smallest effect:** the ratio of two variances from 288 rows has a standard error near 12% if independent, so a ratio about 1.25 either way.
- **Checked:** F14, F15, F11, F657, F981, H332 (a different split: who owns a run, not which yards separate teams).

## 5. Missing interior defensive lineman (cause)
- **Group:** defensive regulars at DT or NT, share ≥0.50.
- **Rows:** opposing back runs that are inside runs. **Measure:** yards.
- **PAIR:** unit = defense team-season; A without games, B full games.
- **TRUE** if D ≥ 0.3. **Minimum:** 50 units and 120 without games.
- **Rows available:** 218 without games. **Smallest effect:** n1≈2,800, n0≈8,000: 0.28 yards.
- **Checked:** F317, F328, F314, F922, I927, I714.

## 6. Running again after a long run (size)
- **Rows:** SNAPs with `down==1`, `ydstogo==10`, `xpass` not null. **Group A:** the offense's previous SNAP (by `play_id`, same game, same `fixed_drive`) was a back run with yards ≥10. **Group B:** all other such SNAPs.
- **Measure:** designed-run indicator − (1 − `xpass`).
- **STRAT** by season.
- **TRUE** if D > 0.03. **Minimum:** 2,000 rows in A.
- **Rows available:** about 10,000 in A (12,366 runs of 10+, less touchdowns), far more in B. **Smallest effect:** sd 0.47: 1 point.
- **Checked:** F408, H47, F159, H29, F88.

## 7. After a heavy workload (cause)
- **Unit:** back × team × season. A back "plays" a game if he has ≥1 DR in it.
- **After game:** he had ≥22 DR in the team's immediately preceding regular-season game. **Ordinary game:** a game he plays that is neither an after game nor itself a 22+ game.
- **Rows:** his DR. **Measure:** yards. **PAIR** (A after, B ordinary), with this unit.
- **TRUE** if D ≤ −0.2. **Minimum:** 60 units and 200 after games.
- **Rows available:** 626 games of 22+, 255 back-seasons. **Smallest effect:** n1≈9,000, n0≈20,000: 0.16 yards.
- **Checked:** I157, H96, H98, F63, F130.

## 8. Defensive backs at the same box count (size)
- **Rows:** back runs joined to participation, box 5 to 9.
- **DB count** from `defense_personnel`: the sum of the numbers before DB, CB, FS, SS and S, whichever appear (2016-2022 strings use DB; later ones mostly name the positions).
- **Groups:** A = 5 or more DBs, B = 4 or fewer. **Measure:** yards. **STRAT** by season × box.
- **TRUE** if D > 0.3. **Minimum:** 5,000 rows each.
- **Rows available:** about 50,000 and 38,000 designed runs. **Smallest effect:** 0.09 yards.
- **Checked:** F414, H63, F416, I721.

## 9. Missing blocking tight end (cause)
- **Group:** offensive regulars at TE, share ≥0.50, who averaged 4 or fewer targets a game over those 4 games (a target: pbp `pass_attempt==1`, `sack!=1`, `receiver_player_id` = him).
- **Without game:** at least one such man out. **Full game:** no TE regular of any kind out.
- **Rows:** back runs that are outside runs. **Measure:** yards. **PAIR** by offense team-season.
- **TRUE** if D ≤ −0.5. **Minimum:** 40 units and 80 without games.
- **Rows available:** 123 without games, 93 team-seasons. **Smallest effect:** about 11 such runs a game, n1≈1,300, n0≈8,000: 0.4 yards.
- **Checked:** I714, I721, H211, I719, H330.

## 10. Receivers as runners (neither)
- **Rows:** DR by a WR (A) and back runs (B), `down` not null. **Measure:** success. **STRAT** by season × down × distance bin.
- **TRUE** if D > 0. **Minimum:** 1,000 A rows in usable strata.
- **Rows available:** 3,661 WR runs, about 104,000 back runs. **Smallest effect:** 1.6 to 2 points.
- **Checked:** F142, F62; no receiver-run finding found.

## 11. Missing guard or center (cause)
- **Group:** offensive regulars at G or C, share ≥0.60.
- **Rows:** back runs. **Measure:** stuffed. **PAIR** by offense team-season.
- **TRUE** if D ≥ 0.015. **Minimum:** 50 units and 300 without games.
- **Rows available:** 731 without games. **Smallest effect:** n1≈14,000, n0≈30,000: 0.8 points.
- **Checked:** F500, F928, F521, F446, H328.

## 12. Sneaks (size)
- **Seasons:** 2022-2024 (FTN). **Rows:** `down` 3 or 4, `ydstogo==1`. **Groups:** A = DR with `is_qb_sneak` true; B = back runs with `is_qb_sneak` false.
- **Measure:** converted. D = mean A − mean B.
- **TRUE** if D > 0.15. **Minimum:** 200 rows each.
- **Rows available:** about 650 sneaks and up to 1,900 other runs. **Smallest effect:** sd 0.45: 4 points.
- **Checked:** F62, F671 (QB runs), H56; no sneak finding found.

## 13. New head coach and the run map (cause)
- **Coach:** games.parquet `home_coach`/`away_coach`. For season y from 2017: **new** = the coach of the team's first game of y differs from the coach of its last game of y−1. **Kept** = one and the same name in every game of y−1 and y. Others are dropped.
- **Spots (7):** middle; and left or right × guard, tackle, end. Back runs with `run_location` not null; left or right runs with no `run_gap` are dropped.
- **Change** = half the sum over spots of |share in y − share in y−1|.
- D = mean change (new) − mean change (kept).
- **TRUE** if D ≥ 0.015. **Minimum:** 30 new and 100 kept.
- **Rows available:** 55 new and 199 kept team-seasons. **Smallest effect:** sd of change about 3 points (textbook sampling noise at 360 runs): 0.9 points.
- **Checked:** F385, F565, F721, F842, F844, F912, F915, F661.

## 14. Defensive tackle weight (size)
- For each defense team-game: the two snap_counts DT or NT with the most `defense_snaps`; mean of their `weight` from weekly_rosters (that season and week, else that season's most frequent). Fewer than two, or a weight missing: drop.
- Within each season rank defense team-games into thirds by that mean.
- **Rows:** opposing back runs that are inside runs. **Measure:** yards. **STRAT** by season, A = lightest third, B = heaviest third.
- **TRUE** if D > 0.3. **Minimum:** 5,000 rows each.
- **Rows available:** about 60,000 inside runs. **Smallest effect:** 20,000 a third: 0.13 yards.
- **Checked:** F317, F328, F314, F415-F419, F413.

## 15. Missing lead back and the play calling (cause)
- **Group:** offensive regulars who are backs, share ≥0.50.
- **Rows:** the team's SNAPs with `xpass` not null. **Measure:** designed-run indicator − (1 − `xpass`). **PAIR** by offense team-season.
- **TRUE** if D ≤ −0.02. **Minimum:** 50 units and 100 without games.
- **Rows available:** 199 without games, 136 team-seasons. **Smallest effect:** between-game sd of run rate over expected about 0.09 (textbook), 199 games: 1.3 points.
- **Checked:** F633, F23, F63, F390, I1099, H243.

## 16. Time to the line (neither)
- **Rows:** ngs_rushing season rows (`week==0`, `season_type` REG) for backs, with `avg_time_to_los`. Within each season rank them into thirds by that time.
- Join on `player_gsis_id` to each man's back runs that season. **Measure:** stuffed. **STRAT** by season, A = slowest third, B = fastest third.
- **TRUE** if D ≥ 0.015. **Minimum:** 300 player-seasons.
- **Rows available:** 454 player-seasons. **Smallest effect:** about 27,000 runs a third, plus player spread: about 1 point.
- **Checked:** F12, F22, F118, F511, F415-F419, H328.

## 17. Missing linebacker (cause)
- **Group:** defensive regulars at LB, ILB or MLB, share ≥0.70.
- **Rows:** opposing DR. **Measure:** success. **PAIR** by defense team-season.
- **TRUE** if D ≥ 0.02. **Minimum:** 50 units and 150 without games.
- **Rows available:** 413 without games. **Smallest effect:** n1≈9,500, n0≈18,000: 1.2 points.
- **Checked:** F317, F328, I1168, F500.

## 18. Motion (size)
- **Seasons:** 2022-2024 (FTN). **Rows:** back runs, `down` 1-4. **Groups:** A `is_motion` true, B false. **Measure:** success.
- **STRAT** by season × down × distance bin.
- **TRUE** if D > 0.03. **Minimum:** 3,000 rows each.
- **Rows available:** about 19,000 with motion of 40,000 designed runs. **Smallest effect:** 1 point.
- **Checked:** F389 (play action), F385; no motion finding found.

## 19. Backup quarterback and stuffs (cause)
- **Usual starter:** the QB (games.parquet ids) with the most starts for the team that season, with ≥8 (tie: drop the team-season). **Backup game:** a start by anyone else. **Usual game:** a start by him.
- **Rows:** back runs. **Measure:** stuffed. **PAIR** by team-season (A backup, B usual).
- **TRUE** if D ≥ 0.015. **Minimum:** 80 units and 300 backup games.
- **Rows available:** 643 backup games, 175 team-seasons. **Smallest effect:** n1≈12,000, n0≈25,000: 0.9 points.
- **Checked:** F390, F866, F413, F521.

## 20. Heavy groupings at the goal line (size)
- **Rows:** back runs with `yardline_100<=3`, joined to participation.
- From `offense_personnel`: TE = number of TE; backs = RB + FB; WR; linemen = for 2016-2022 the "OL" number if listed, else 5; for 2023 on, C + G + T + OL.
- **Heavy (A):** TE ≥3 or linemen ≥6. **B:** backs 1, TE 1, WR 3, not heavy. **Measure:** `rush_touchdown==1`. **STRAT** by season × `yardline_100`.
- **TRUE** if D > 0.08. **Minimum:** 150 rows each.
- **Rows available:** about 1,500 heavy and 1,000 of B (designed runs). **Smallest effect:** sd 0.5: 4 points.
- **Checked:** H56, F385, F721, F912 (two-tight-end rate).

## 21. Two linemen out (cause)
- **Seasons:** 2018-2024 (PFR). **Group:** offensive regulars at T, G or C, share ≥0.60. **Without game:** 2 or more out. **Full game:** none out.
- **Rows:** pfr_week_rush rows of the team's backs. **Measure:** Σ `rushing_yards_before_contact` ÷ Σ `carries`. **PAIR** by offense team-season, w = carries.
- **TRUE** if D ≤ −0.3. **Minimum:** 40 units and 80 without games.
- **Rows available:** 178 games with 2+ out in 2016-2024, roughly 140 in 2018-2024. **Smallest effect:** about 2,800 carries, sd at most 6.29: 0.25 yards.
- **Checked:** F11, F306, F327, F500, F590, F900, F656, F928, H331.

## 22. Rookie backs (neither)
- **Rookie:** weekly_rosters `rookie_year` == season. **Veteran:** season − `rookie_year` ≥2. **Rows:** back runs.
- **PAIR** by team-season with at least 30 runs of each; A rookies, B veterans. **Measure:** stuffed.
- **TRUE** if D ≥ 0.01. **Minimum:** 60 units.
- **Rows available:** 122 team-seasons, 14,112 rookie and 24,823 veteran runs. **Smallest effect:** 0.8 points.
- **Checked:** H243, F63, F1001, F973, I5, H216.

## 23. Backup quarterback and the box (cause)
- Games split as in claim 19. **Rows:** the team's SNAPs with `down==1`, `ydstogo==10`, `qtr<=2`, joined to participation. **Measure:** box. **PAIR** by team-season.
- **TRUE** if D ≥ 0.1. **Minimum:** 80 units and 300 backup games.
- **Rows available:** 643 backup games, about 9,000 snaps. **Smallest effect:** game-level sd about 0.4 (textbook): 0.04.
- **Checked:** F390, F866, F414, H63.

## 24. Offensive line weight (size)
- For each offense team-game: the five snap_counts T, G or C with the most `offense_snaps` (ties: lowest `pfr_player_id`); mean `weight` as in claim 14. Fewer than five, or a weight missing: drop.
- Within each season rank team-games into thirds by that mean.
- **Rows:** that team's back runs that are inside runs. **Measure:** stuffed. **STRAT** by season, A = lightest third, B = heaviest third.
- **TRUE** if D > 0.015. **Minimum:** 5,000 rows each.
- **Rows available:** about 60,000 inside runs. **Smallest effect:** 20,000 a third: 0.8 points.
- **Checked:** F306, F327, F413, F446, F87 (measurables).

## 25. Late carries (cause)
- **Games:** a back with ≥16 DR. Order his DR by `play_id`. **A:** carries 16 onward. **B:** carries 1-10 of the same games. **Measure:** yards. D = pooled mean A − pooled mean B.
- **TRUE** if D ≤ −0.3. **Minimum:** 500 games.
- **Rows available:** 2,115 games. **Smallest effect:** n1≈8,000, n0≈21,000: 0.17 yards.
- **Checked:** H29, F88, H243, I157, H98.

## 26. Long runs outside and inside (size)
- **Rows:** back runs. **A:** `run_gap=="end"`. **B:** inside runs. **Measure:** yards ≥10. **STRAT** by season.
- **TRUE** if D > 0.03. **Minimum:** 5,000 rows each.
- **Rows available:** about 26,000 end and 61,000 inside designed runs. **Smallest effect:** sd 0.31: 0.5 points.
- **Checked:** F414, F446, F661.

## 27. Missing safety (cause)
- **Group:** defensive regulars at FS, SS or S, share ≥0.70.
- **Rows:** opposing back runs. **Measure:** yards ≥10. **PAIR** by defense team-season.
- **TRUE** if D ≥ 0.015. **Minimum:** 50 units and 150 without games.
- **Rows available:** 451 without games. **Smallest effect:** n1≈8,500, n0≈16,000, sd 0.31: 0.8 points.
- **Checked:** F926 and I942 (pass defense only), F317, F328.

## 28. Fullback on the field (neither)
- **Rows:** back runs joined to participation; `offense_players` split on ";". **Fullback:** any weekly_rosters `depth_chart_position=="FB"` that season.
- **A:** at least one fullback on the field. **B:** no fullback, and exactly one back on the field. **Measure:** stuffed. **STRAT** by season × down × distance bin, D = stuff rate of B − stuff rate of A (weighted by A's rows).
- **TRUE** if D ≥ 0.02. **Minimum:** 2,000 rows each.
- **Rows available:** 16,520 runs with a roster fullback on the field. **Smallest effect:** n1≈16,000, n0 larger: 0.8 points.
- **Checked:** F385, F721, I721; no fullback finding found.

## 29. Missing high-volume receiver (cause)
- **Group:** offensive regulars at WR, share ≥0.75, who averaged 6 or more targets a game over those 4 games (targets as in claim 9).
- **Without game:** at least one out. **Full game:** no WR regular (share ≥0.75) out.
- **Rows:** the team's SNAPs with `down` 1 or 2, `qtr<=2`, joined to participation. **Measure:** box. **PAIR** by offense team-season.
- **TRUE** if D ≥ 0.1. **Minimum:** 50 units and 100 without games.
- **Rows available:** 193 without games, 134 team-seasons. **Smallest effect:** game-level sd about 0.4 (textbook): 0.06.
- **Checked:** F414, H63, I1168, F1010, H330.

## 30. Short yardage from under center (size)
- **Rows:** back runs, `down` 3 or 4, `ydstogo==1`. **Groups:** A `shotgun==0`, B `shotgun==1`. **Measure:** converted. **STRAT** by season.
- **TRUE** if D > 0.05. **Minimum:** 200 rows each.
- **Rows available:** 6,799 designed runs on 3rd or 4th and 1, 1,960 from shotgun; back runs are a subset, roughly 3,000 and 1,400. **Smallest effect:** sd 0.46: 3 points.
- **Checked:** F413, F414, F385; no finding on this found.
