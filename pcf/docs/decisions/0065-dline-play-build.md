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

## The CEO's answers (2026-12-01)

Relayed by the build chat. The CEO's words, where they apply to dline-play:
- **Spot-checks:** "Yes, the spot checks should be those suggested for. I think those 4 are good." For dline-play that is F317 (run defense as the front's stronger half).
- **Last season's ratings:** "ratings should be used as like priors. They should fade in to the first couple of weeks of the next [season] because that should increase accuracy and help with correction."
- **Vetoes and merge:** "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me. And then after everything, after all the projects, we can push to GitHub."
- **The opponent adjustment (I260), the CEO's second answer, as relayed:** "So for the defensive line play and their performance, I think it should definitely be adjusted. I think we should definitely adjust the offensive line play. I'd be curious to know how exactly you are doing the adjustment. Like, to me, I would just do a super simple adjustment and say, okay, the offensive line gets pressured 20% of the time, and the defensive line gets pressures on 25% of the time, and then when they both played each other, they got about 22.5 pressures per passing snap. And to me, that would say, okay, both the defensive line increased the pressure rate because they're good and they get about 25% usually. But at the same time, the offensive line dragged it down from where the defensive line usually gets because the offensive line is good too. So they got met in the middle. ... another scenario would be maybe you have a defensive line that is getting pressures on 30% of their snaps, but all of the offensive lines that they've played in the past 8 weeks ... excluding this defensive line, games they played not against this defensive line, they were giving up 10% of pressures per first passing play. To me, that says, okay, this defensive line is performing way better than expected ... they're 20% more effective than expected, and to me, that extra 20% would be the adjustment, and that would be its own feature ... So then our next opponent is maybe they're giving up 50% pressures, right? But we are 20% better than expected. So actually, when we play this next opponent that's giving up 50% pressures, it's actually going to be 70% pressures on this game because we are 20% better than expected. ... It's interesting you found that it ties and it's not better, because I thought the offensive line carries a lot of information ... And I think it should definitely be adjusted, because I think that's the proper way to do things, because an offensive line and defensive line, their performance is so intertwined, because they're going head-to-head, exactly head-to-head, on every single play. So I think it should be adjusted."

The build chat's instructions: run the spot-check; re-run rung 4 on line-play's new history (v2); apply and test the fading prior on the front's ratings, shipping it if it doesn't lose (rule k otherwise); ship the adjusted window for both fronts as the CEO's call over rule k; check the adjustment against the CEO's form, and run the CEO's exact form as a third window if they differ. The code is `pcf.experts.dline_play.ceo` (steps `features`, `adjustment`, `fade`, `spotcheck`). Odds D1-D10 and S3-S5 were written first (`build/ODDS.md`).

43. **The spot-check of F317 holds** (`build/spotcheck_f317.txt`). The defense's stuff effect beside the offense's (B8) adds +3.88% (+2.52 to +5.25), beating 19 copies (best +0.14%):
    - **By season:** 2018 +3.2%, 2019 +5.7%, 2020 +6.7%, 2021 +4.6%, 2022 +1.8%, 2023 −0.0%, 2024 +5.6%. Six of seven seasons carry it; 2023 is flat in every form below too.
    - **The pull doesn't carry it:** k = 0, 150 and 1,000 designed runs give +3.85%, +3.89% and +3.90% (the fitted k is 223-254).
    - **The game's script doesn't carry it:** with the stuff target re-celled by season × down × distance × score band (5 bands) × quarter, it's +3.92% (+2.60 to +5.28) and beats its copies. A front that stuffs runs isn't just one whose opponents run while trailing late.
    - **The definition doesn't carry it:** with a stuff as a gain of 1 yard or less (target and both windows rebuilt), it's +3.49% (+2.08 to +4.93) and beats its copies.
    - **Raw or adjusted:** the adjusted window ties the raw one (+0.21%, −0.07 to +0.49), as in I260.
    - **By team:** 2024 weeks 9-18, the front's run rating before each game against its own stuffs over those games: r 0.81 over 32 fronts. BUF, CLE and DEN were rated top and stuffed +0.05 to +0.11 a run over expected; CAR, DAL, NO and SEA were rated bottom and gave −0.04 to −0.07. TEN was the miss (rated 4th, actual −0.02).
    - Nothing in the spot-check changes what ships.
44. **Rung 4 on line-play's history v2** (run `bfc3af4e`): the same columns ship (`lp_press`, `d_sh`). Every gain is identical to v1, since line-play's `pressure_next_game` didn't change: the defense beside the offense +1.33% (+0.54 to +2.17), beating its copies; trees −2.25%. The read in `ladder.features` and the leakage check now pin version 2.
45. **The adjustment, compared with the CEO's form.** The CEO's form, step by step, and the build's:
    - **Each past opponent's usual rate.** The CEO's: its previous 8 games **not against this front**, raw, as of this kickoff. The build's: its previous 16 known games before *that* game, pulled toward 0 by 300 dropbacks (150 runs).
    - **The front's effect.** Both: the front's residual over its previous 8 known games, less its opponents' usual rates. The CEO's is raw; the build's is pulled by k (585-717 dropbacks, 223-254 runs).
    - **The forecast.** The CEO's: the next opponent's usual rate (its games not against this front) plus the front's effect, at weight 1. The build's: both sides' windows, weighted by the walk.
    - **Where they differ:** the pull (raw vs shrunk); 8 games vs 16 for the opponent's habit; as of this kickoff vs before each past game; weights 1 vs fitted. And the build's habit can include an earlier meeting with this same front (a division rematch); the CEO's leaves those out. The forms differ, so the CEO's was run as a third window (`ceo.ceo_window`, `build/adjustment.txt`), on 2018-2024.
46. **The CEO's form ties the build's, fitted; at weight 1 it loses.**
    - **Next game's pressure:** the CEO's form fit by the walk +3.64% over the league average, the build's adjusted +3.82%, raw +3.80%. The CEO's vs the build's −0.19% (−0.63 to +0.24), a tie. The CEO's front effect beside the build's window adds −0.08% (a tie).
    - **Next game's stuffs:** the CEO's +4.73%, the build's +4.49%, raw +4.29%. The CEO's vs the build's +0.25% (−0.19 to +0.68), vs raw +0.46% (−0.03 to +0.93): both ties, the CEO's form slightly ahead.
    - **The sum at weight 1** (the CEO's "50% + 20% = 70%", with only the league level fit) loses to the league average: −4.28% (−7.46 to −1.05) on sacks and hits, −13.18% on stuffs. Eight games' raw rates are mostly noise at full weight. The walk's weights (about 0.2-0.5) act as the pull. So the CEO's structure is right, but each part needs shrinking toward the average.
    - **What ships: the build's adjusted window, for both fronts** (the CEO's call over rule k, which had already kept it for dline-play's defense, call 18; line-play's is decision 0064, call 54). The CEO's form ties it and isn't switched in: it's a different set of columns that would need its own leakage pass and history, for no measured gain. It's an open question for the CEO (RESULTS) whether to switch to his form anyway, as the more readable one.
47. **Why adjusting ties, in plain words.** Over 8 games, a front's opponents mostly average out. The spread of a front's schedule (its last 8 opponents' mean allowed rate) is under half the spread of the fronts' own effects (sd 0.012 against 0.028 a dropback; 0.016 against 0.041 a run), and adjusted and raw windows correlate at r 0.97. The pull then shrinks both toward 0, so the forecasts barely differ.
    - **Lopsided schedules** (the third with the most lopsided recent opponents): adjusting gains a little more there, +0.09% on pressure and +0.41% on stuffs, against −0.02% and +0.11% in the other two thirds. All ties.
    - **By weeks:** pressure, weeks 1-4 −0.36%, weeks 5-8 +0.09%, weeks 9 on +0.17% (all ties); stuffs, weeks 5-8 +0.85% (+0.19 to +1.50, clears), else ties. Early in the season the window still holds last season's games, and the opponents' usual rates partly describe last year's teams, so the adjustment helps least in weeks 1-4.
48. **Fading priors, pass: they ship.** Last season's pass rating × 0.5^(games played / h), h from 1, 2, 4, 8 or 16 games, picked for each season on the earlier seasons (line-play's `fade_pick`, reused).
    - On rung 4 (2019-2024): the fade ties no prior (−0.23%, −0.79 to +0.33) and the constant prior (−0.06%); weeks 1-4 +0.02%. The half-life picked is 16 games for 2019-2020 and 1 game from 2021 on.
    - On the front's own pass rating (`fpoe`, 2018-2024): ties no prior (−0.12%) and the constant (−0.20%, −0.43 to +0.05); weeks 1-4 +0.16%.
    - Under the CEO's rule (ship unless it loses), `matchup_pressure_next_game` and `front_pass_next_game` now carry the fading prior. Neither gains; the prior is the CEO's correction for the first weeks, not a measured improvement.
49. **Fading priors, runs: last season's run rating stays at full weight.** On the matchup's stuffs, the fade loses to the constant prior (−0.15%, −0.24 to −0.06), which clears no prior (+0.53%). On the front's own run rating, the fade loses to the constant (−0.14%, −0.23 to −0.06), which ties no prior (+0.44%, −0.03 to +0.90). The longest half-life (16 games) is picked in every season, as in line-play. A run defense's last season keeps telling all season.
    - `matchup_stuff_next_game` keeps rung 2 (the constant prior) unchanged.
    - `front_run_next_game` gains last season's run rating at full weight (under the CEO's priors answer; it ties). `front_run_rest_of_season` isn't changed: its prior wasn't tested here.
50. **History v2:** MLflow run `e460feda30aa498c99791d5161e335b4`, saved after the leakage checks reran on the v2 inputs. 80% ranges' coverage on 2018-2024: matchup pressure 79.7%, matchup stuffs 81.3%, the front's pass next game 81.3%, its run next game 81.3%, rest of season 82.9%, next season 82.6%. The registry pins it as version 2 of both variants.
51. **Leakage:** the checks rerun and pass. The fading prior uses only last season's rating and the schedule (games played before the kickoff). The CEO's window reads only games known before the kickoff (its unit test: a front's effect is exact on a synthetic league, and nothing is known before week 1).

## At the merge (2026-12-01)

Merged into main with line-play on the CEO's approval (2026-12-01: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me."). The spot-check (F317) held and changed nothing beyond the CEO's asks. Status done; the vault stays closed.

## The CEO's answers (2026-12-01, after the merge)

Relayed by the build chat after line-play and dline-play were merged into main. The CEO's words:
- **On the run prior:** "I think we can far away the run prior." The build chat read "far away" as "fade away": fade last season's run rating like the pass rating, the CEO's call over the data and rule k.
- The question on switching to the CEO's own form of the adjustment wasn't answered, so the build's form stays (my lean, call 46).

On branch `claude/line-run-prior-fade`, from main. Odds R4 and R5 were written first (`build/ODDS.md`).

52. **The front's run prior's fade, tried at the CEO's ask, its half-life capped at 4 games** (line-play's `RUN_HALF`, decision 0064 call 55), on `front_run_next_game`. Uncapped, the pick chose 16 games in every season; capped, 4 in every season (`build/run_fade.txt`, `ceo.run_fade`).
    - **Its cost, next game:** −0.46% (−0.78 to −0.14) against the constant prior (weeks 1-4 −0.47%); against no prior, −0.01%, a tie. The uncapped fade would have cost −0.15%.
    - **Over the rest of the season** (reported only: `front_run_rest_of_season` ships without a prior, as before): a capped fade would cost −1.85% (−3.46 to −0.33) against the constant prior.
    - **Next season** (`front_run_next_season`): no cost; it doesn't read the in-season prior.
    - `matchup_stuff_next_game` keeps last season's run rating at full weight (rung 2): the CEO's answer was relayed for `front_run_next_game`. Fading it too is a question for the CEO.
53. **History v3 (the trial):** MLflow run `5cd497c7e16c4290aec6fe94e0a6efb7`, after the leakage checks reran (all pass). Only `front_run_next_game` moved. It stays in MLflow and the outputs but is no longer pinned (call 54).

**The CEO's choice after the trial (2026-12-01, relayed by the build chat):** "Okay, so based on what you just said, I think we should definitely, let's keep the prior full season, full weight. We don't need to fade it away."

54. **The front's run prior is back at full weight; the registry pins history v2 again.** `front_run_next_game` reads last season's run rating unfaded again; the capped fade stays as `ceo.run_fade`'s report. Rebuilt, the in-season history equals v2 (run `e460feda`) to the last digit, so v2 is pinned again. `matchup_stuff_next_game` was never changed.
