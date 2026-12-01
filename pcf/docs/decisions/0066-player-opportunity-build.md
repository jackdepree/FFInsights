# 0066: player-opportunity's build, its technical calls

**Date:** 2026-11-30 · **Decided by:** Claude (technical calls, listed for the CEO's veto at merge), inside the agreed brief ([`projects/player-opportunity/BRIEF.md`](../../projects/player-opportunity/BRIEF.md), "The build", agreed 2026-11-30: "Agree as drafted") · **Project:** `player-opportunity` (layer 2, the first composite). Results: [`projects/player-opportunity/RESULTS.md`](../../projects/player-opportunity/RESULTS.md). Odds before any result: [`build/ODDS.md`](../../projects/player-opportunity/build/ODDS.md) (commit 0587183).

## Rows and timing

1. **Rows: every rostered running back, wide receiver and tight end for every game of his team, 2013-2024** (fullbacks counted as backs), whether or not he played: 84,313 rows, 80.3% played. "Rostered" is `player_game.roster` for the game. The ladder's own scores use games he played (the forecast given he plays); the unconditional forecast and the yardstick use every row (the brief: "Every rostered player-game gets a forecast").
2. **Snap share = his offensive snaps over his team's most offensive snaps by any player that game** (the snaps table has no team total). It is the share participation forecasts.
3. **The state for a game is his state after his last game played strictly before it** (`join_asof`, backward, no exact match): the last-8 means, the recency-weighted sums and his last snap share. Missed games add nothing and move nothing (tested: `tests/composites/test_player_opportunity.py`).
4. **The snap forecast is participation's `trees_week` run (2abc96bc), its next-game snap share, and `active`'s run (1a540654) for the chance he plays.** The brief says "participation-live's"; participation's registered next-game forecast is this walk-forward history (it covers 100% of the test seasons' rows, as_of the Saturday run), and nothing called participation-live exists yet. Read from the saved history only (rule e).
5. **Participation starts in 2016, so 2014-2015 (the earlier-seasons check) and the 2016 board season's training use a stand-in:** his last-8 snap share for participation's forecast and his share of the last 8 rostered games played for the chance he plays. Disclosed wherever it's used. The stand-in form loses to rung 0 on the test seasons (opportunities −0.54%), so rung 1's gain is participation's snap forecast, not the per-snap structure (finding F343).
6. **The shipped form is rung 2's Saturday form: the opponent and the team's own volume, no betting line.** The line is known at kickoff (odds-collection#F3), after participation's Saturday moment. Beside the opponent it ties (opportunities +0.09%, −0.04% to +0.24%), so rule k gives the Saturday form, which is also the earlier moment. Rung 2 with the line is saved beside it (`*_kickoff`, as_of kickoff), not shipped.
7. **as_of for the shipped rows is participation's Saturday run (the day before kickoff where it has none); train_end is 1 March of the season** (every fit uses earlier seasons only). The history asserts train_end ≤ as_of; 0 of 558,779 Saturday rows sit at or after kickoff.

## The ladder

8. **Rung 0 is his last-8 counts** (the exploration's baseline). Each rung is a walk-forward least-squares fit per position on the played games of every earlier season from 2016 (rows from 2013 feed the states), forecasts clipped at 0.
9. **Rung 1 = participation's snap share × his pulled opportunities per snap × the team's own last-8 targets (carries),** with his number of earlier games (capped at 8) beside it. The pull: mu + n/(n + k)(x − mu) per position, k from `pcf.validation.stabilize` (`components`, `k_of`) fit on the training seasons only, a game's snap share as its attempts.
10. **The recency weight is picked by the walk:** for each test season, the weight (0, 0.1, 0.2, 0.3; game j back weighs (1 − a)^j over 16 games; 0 is the plain last 8) with the lowest error on the earlier seasons' walk. It picked 0.1 for targets and 0.2 for carries in every season. Copies and ranges use 0.1 for both (the mode), disclosed.
11. **Rung 2 swaps the team's last-8 volume for a forecast of it:** the team's next-game targets (carries) from its own last-8 targets and carries and the opponent's last-8 allowed, walk-forward least squares on team-games from 2013. With the line (spread, total) for the kickoff form.
12. **Rung 3 (designed and undesigned targets apart, receivers and tight ends, 2022 on) uses FTN's 14-day rule as a cut:** week 1 reads every earlier season; week 2 skips last week; week 3 on skips the last two weeks. Fit on 2022 (2023's test) and 2022-2023 (2024's). It tied rung 2 (+0.01%), so it doesn't ship and rung 4 (trees) isn't run (the brief: only if rung 3 beats rung 2). The designed and undesigned forecast is therefore not saved.
13. **The obvious-input check:** rung 1 against rung 0 plus participation's snap share as a plain input. Rung 1 ties it (−0.18%). Rung 1 still ships over rung 0: it is the brief's rung, it clears rung 0 and its copies, and the plain form isn't a rung of the ladder. Reported as F342 for the CEO; see the open questions.

## Scores and nulls

14. **Gains are shares of the simpler side's squared error; 90% intervals resample team-seasons (1,000 draws).** "Counts" = the interval clears 0; "tie" = it straddles 0.
15. **Copies:** for rung 1, the pulled per-snap rates moved together among same-position players of the same global week; for rung 2, the team volume forecast moved among teams of the same week. 19 each, seeds from the config seed. On the yardstick, `score_input`'s own copies.
16. **Ranges: a negative binomial (Var = m + phi m²) around each forecast, phi by moments per position and target on the walk's earlier seasons' games played (Poisson where phi is 0), mixed with a point at 0 of weight 1 − the chance he plays for the unconditional form.** Coverage is reported two ways: inclusive (a count on a bound counts, which flatters counts near 0) and randomized (the randomized PIT within 0.1-0.9, exact under a right model; tested). The range score is the mean pinball loss over q10, q50 and q90, in targets (carries) a game.
17. **The earlier-seasons check (W14) is 2014-2015, trained from 2013:** snap counts start in 2013, so 2013 is only history (the brief said 2013-2015). Run on the shipped form too (`build/earlier_saturday.py`): ties, no reversal.

## The yardstick

18. **Every board season 2016-2024 gets the input** (the boards train from 2016): 2017-2024 from fits on 2016 onward, 2016 from 2014-2015 with the stand-ins. The first run gave inputs for 2019-2024 only, so the board's 2019 fold trained with none (every 2019 gain was 0); that run was stopped and replaced.
19. **Inputs are unconditional (× participation's chance he plays) except the per-snap rates.** Scored beside crude and beside participation, 19 copies, with `played` passed so I259's check runs on every frame (all 1.000/1.000).
20. **"Rung 2 beside the per-snap rate" is scored by hand** (`build/backlog_boards.py`): `score_input` can't put a frame column in both forecasts, so its row in `yardstick.txt` equals the row above and is superseded.
21. **I259: `score_input` gains `played` and `allow_leak`.** `coverage_check` compares each input's coverage on played and unplayed board rows and refuses an input whose missing rows follow who played (a gap of 0.05 or more), unless `allow_leak`. A package change to the yardstick, with a test; existing callers are unchanged (both default off).

## The backlog

22. **Discovery scripts for the backlog** in `projects/player-opportunity/build/` (`backlog_players.py`, `backlog_team.py`, `backlog_boards.py`), importing the night batches' scripts (`n1_momentum`, `n2_faced`, `n12_common`, `n12_two_taxes`) so each graduate is tested in the form that graduated. Nothing from them ships in v1.
23. **The team-side inputs (I183, I213, I214, I51) are scored on the team's targets and carries (2019-2024, the shipped team model with and without the input, 19 copies moved among teams of the same week) and then carried to players through the shipped rung.** No player-level copies: the team-level null decides.
24. **I183's form is N2's frame: the opponent defense's adjusted faced pass rate over expected and shotgun rate before the game** (no-huddle tied in N2 and is left out). I252 reruns N2's own forecast (`n2_faced.fit`) by era and by half of the season.
25. **I214's parts and I215's tax are N12's (`taxes`, one fit, the part's columns);** I215 on the receiving board only (the brief's board), split 2022-2024 and 2019-2021 by the weather rule (0063, call 16).
26. **I51's chance is N1's walk-forward logistic rebuilt from `n1_qb.py`** (it saved no output), scored as a team input.
27. **I138's recalibration is a walk-forward logistic of played on participation's chance and the listing (status and practice line), from 2016;** scored on listed rows and on every row through the unconditional forecast.
28. **I220's correction is a walk-forward mean miss of participation's snap share off a bye (N1's flag), by starter and backup (N1's depth 1).** H135 is read on the same rows by thirds of last-8 snap share; a proposed verdict only (the CEO closes hunches).
29. **I189 uses roles-archetypes' role (history run 696a3f0b), his main row (most snaps) last season, mapped to coarse roles with N2's map;** players without one keep their position's k (76.2% of test rows have a role). The first run read the position group by mistake and was rerun (`--only189`, noted in its output).
30. **I246 is void as run:** qb-talent's saved history (run cfa68589, v2) has forecasts only for games the QB played (coverage 0.99 played, 0.00 not: I259's leak) and is stamped at kickoff, a day after the board's moment. Run with `allow_leak` only to see the size; no verdict is drawn. A fair test needs qb-talent to forecast every rostered QB game before Saturday.
31. **I191 is run on the rushing rest-of-season board** (the brief holds the second round's horizon, but it is N1's graduate and the task lists it), beside participation, and by hand beside participation plus rung 1's carries a snap.
32. **I258 isn't run:** it needs H144's play-level chance model refit with this season's role (a retrospective, session-sized model; rule m), outside the build's time box. I203, I149, I152, I184 and I250 wait for the second round (the brief); I145 needs the CEO's yes.

## Shipping

33. **Ships: rung 2's Saturday form, unconditional and given he plays, with ranges; the team's volume; opportunities per snap (means).** MLflow run `3eb90c49c3e6446b9cea9af222e5184b` (experiment `player-opportunity`), history `outputs/player-opportunity/3eb90c49.../history.parquet`, 773,694 rows (18 quantities × 42,983 rostered player-games, 2019-2024). An earlier logged run the same night (71fc0c1c) lacked the per-snap rates and is superseded. Not registered as a champion yet: that waits for the CEO's merge.
34. **I138's recalibrated chance doesn't replace participation's chance in v1,** though it counts on every row (+0.43%): its gain is carried by 2022-2024 (2019-2021 slightly negative), so it graduates flagged small, and swapping it in is a question for the CEO (v1.1).
35. **No package change to participation, environment or stabilization.** The yardstick change is call 21.
36. **`shuffle_conditions`' unrepeatable copies (0063, call 15) aren't used here;** every copy in this build sorts first and is repeatable (tested).

## The CEO's answers (2026-12-01)

The CEO: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me. And then after everything, after all the projects, we can push to GitHub." Calls 1-36 stand.

37. **I138 stays out of production; its chance is saved as a stress-test reading** (the CEO: "We can always keep it and just use it if we want to stress test something ... But for production, for the build, it should not be."). `build/save_i138_reading.py` reruns its walk-forward logistic and writes `<interim>/player-opportunity-build/i138_recalibrated_chance.parquet` (2017-2024) with a `use` column saying so. Nothing in production reads it; the shipped chance is participation's (call 34).
38. **The spot-check of rung 2's team volume** (the CEO: "Yes, the spot checks should be those suggested for."; `build/spotcheck_team_volume.py`) changes nothing that ships. The windows are point-in-time (0 of 500 hand recomputes differ), and the opponent's part adds +0.28% on opportunities (+0.12 to +0.45). The own volume's fit carries +1.61% of rung 2's +1.89%. F341's wording is corrected to say so. The alternative (own last 8 only) is built with `team_walk` directly, since `with_team_hat` always adds the opponent's columns.

## At the merge (2026-12-01)

Merged into main on the CEO's approval (2026-12-01: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me."). The spot-check (rung 2's team volume) held and changed nothing that ships. Conflicts with line-play and dline-play (IDEAS, FINDINGS, KNOWLEDGE, CONSISTENCY, NIGHT_BATCHES, HUNCHES) kept both sides; the hunch tally was recounted (154 hunches: CEO 70/62/17/5). Status done; the vault stays closed.
