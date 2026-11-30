# 0061: qb-talent's build, its technical calls

**Date:** 2026-11-29 (the night of 29-30 November) · **Decided by:** Claude (technical calls, for the CEO's veto) · **Project:** `qb-talent` (the build of the agreed brief, `projects/qb-talent/BRIEF.md`; the CEO's approvals, 2026-11-28: "1; yes I approve. 2; yes the brief should add value in points to his team. 3; agree as is. 4; qb talent build will run when I give the go"; the go, 2026-11-29: "start both") · **Results:** `projects/qb-talent/RESULTS.md` · **Odds:** `projects/qb-talent/build/ODDS.md`, written before any result · **Vetoes:** none (the CEO, 2026-11-30: "no vetoes." on calls 1-42, and again on calls 43-45) · **Merge:** approved (the CEO, 2026-11-30: "yes please merge into main.")

Every call below is a technical call (CLAUDE.md, "Technical calls and taste calls"). The CEO may veto any of them before the merge. The taste calls are questions in RESULTS.md ("Open questions for the CEO"). The call numbers are the ones the code's docstrings cite.

## The data (`data.py`)

1. **Every input is read a season at a time through the gateway and cached** in `interim/qb_talent_build/`. Two views:
   - **the live view** (`play.pbp`, `player_game.roster`, `team_game` schedule, pregame, result, pace) for every forecast;
   - **the retrospective view** (participation, FTN, NGS, PFR) for the map and the style ability only.

   The cache is a copy of rows read through the gateway, so the code scan names its reads (call 32).
2. **A dropback** is nflverse's `qb_dropback == 1` (scrambles in, kneels and spikes out), regular season, credited to `id`. **A QB designed run** is a run whose rusher has 50+ dropbacks that season. The cutoff keeps backs and receivers who threw one trick pass out.
3. **EPA over the situation** is EPA less the season's league mean in its cell (down × distance band × field zone × score state), as in decision 0055, call 3. Designed runs use the mean of all runs in their cell.
4. **Seasons 2006-2024.** CPOE starts in 2006, and the CEO asked for the re-tests "on 2006 onward". The 2025 vault is never read: no cached table holds a season after 2024 (the leakage report's fifth check).

## Next season's ladder (`nextseason.py`)

5. **The rows and the target.**
   - Rows are QB season pairs with 200+ dropbacks in both seasons. The 100 floor (100+ in both seasons) is the second reading.
   - The target is next season's EPA per dropback over the situation, less that season's mean over the floor's rows, weighted by his next-season dropbacks.
   - Tests are 2016-2024 and the earlier-seasons check is 2010-2015. Every fit reads targets before the row's.
6. **The next-season context (rung 2)** is known by the season's first kickoff:
   - **Receivers:** the receivers on his next team's first-game roster, each scored on last season's catch and YAC over expected per target, pulled by targets / (targets + 60).
   - **The line:** last season's QB hits plus sacks per dropback, a stand-in. The free data has no blocking grades.
   - **The run game:** non-QB designed-run EPA a carry.
   - **Pace:** plays a game and the no-huddle share.
   - **The schedule:** next season's opponents at their last-season EPA per dropback allowed.

   Each term gets one weight, fit walk-forward. His team is the first team he's on a roster for that season, else last season's main team.
7. **The credit split (rung 3, I196)** is a sparse ridge per season on the QB, the targeted receiver, the offense and the defense.
   - The penalty comes from the grid 400 to 409,600, chosen by an inner walk on earlier targets.
   - **Flagged:** the inner walk chose the grid's top (409,600) for every target from 2010. The ridge's QB term then is close to his own mean, so rung 3 nearly re-reads rung 1. Larger penalties weren't tried, because the test-season readings flatten from 6,400 up (+2.34% to +2.22%).
8. **Rung 5 (I224)** is the rating's value at the end of season s, taken from the run chosen for season s+1, which is known by then. **The 100 floor** means 100+ dropbacks in both seasons. **Rung 1's 80% range** adds three parts:
   - his talent's spread (b² σ²/(n+k));
   - a drift, the mean of earlier targets' squared misses beyond talent and noise;
   - next season's noise at last season's dropbacks.

## The rating (`rating.py`)

9. **The rating's model.** Each game's EPA per dropback = his talent + the defense's allowed level + noise (variance σ²/dropbacks).
   - **σ²** is 2006's per-dropback variance (2.598). **τ²**, a new QB's spread, is σ²/k with k from 2006's stabilization fit (0.00654, k 397).
   - A new defense starts with a variance of 0.004.
   - All three numbers come from 2006, which no test or earlier-check season reads before it's over.
10. **The drifts are chosen walk-forward.** There are four drifts (a QB's between games, across a season break, a defense's game and season), over a 192-point grid. Season T uses the grid point with the best one-step predictive log likelihood over every game from 2006 to T−1. The fifth look picked them once, on 2016-2017.
11. **No leak inside a game:** all of a game's rows take their pre-game values before any row of that game updates. A test checks it on synthetic rows.

## The in-season update (`inseason.py`)

12. **The rows.** Every QB game with a dropback is a row, and every forecast reads only earlier games.
    - It's scored on games with 15+ dropbacks: the next game weighted by its dropbacks, the rest of the season by his remaining dropbacks.
    - **The rest of the season uses the same rows and the same rungs,** each fit to the rest-of-season target.
13. **Rung 1 (the brief's first update):** his season-start value (last season's M1 × the second pull's slope, or 0 without a 200+ season) is carried as k dropbacks of prior. This season's dropbacks then update it through the same shrink.
14. **Rung 2 (I221 with the opponent):**
    - **The pool** weights this season, last season and the one before by 1, δ and δ² (δ in 0, 0.25, 0.5, 0.75, 1), shrunk by k.
    - **The opponent** is its pooled allowed rate: this season's earlier games plus half of last season's, shrunk by kd.
    - **δ and kd are chosen per season** by the least in-sample error on earlier seasons. A tie goes to the earlier, simpler candidate.
    - **Flagged:** kd first had the grid 250-2000 and chose 2000, its edge, so the grid was extended to 8000. It now chooses 8000 in most seasons, again the edge, so the opponent's part may want an even harder shrink (I243).
15. **Ranges are normal, with variance from earlier seasons.**
    - **The rating's:** b²(var_q + var_d) + σ²/expected dropbacks.
    - **Rung 2's (the report's reading):** earlier seasons' mean squared miss × dropbacks, over his expected dropbacks.
    - **Expected dropbacks** are his dropbacks a game so far this season, else last season's, else 30, with a minimum of 5.

## Designed runs (`runs.py`, H136)

16. **H136 as worded.** One pull on his EPA per play over all his dropbacks and designed runs, against two separate pulls (his passing, and his designed-run EPA a carry), combined by his last-season mix of the two. Next season, 200+ dropbacks in both seasons.
17. **The QB-run premium** (a designed run's EPA over all runs in its cell) uses only QB seasons with 20+ designed runs, the fifth look's definition, averaged over earlier seasons.
    - The first run used every QB season and got −0.128 a carry, against the fifth look's +0.09. QB seasons with under 10 designed runs average −0.5 a carry: aborted snaps and broken plays, not designed runs.
    - The report shows the premium by band, so the choice is visible.

## Value in points and the market (`value.py`, I199)

18. **His rate before each game** is the shipped in-season rung's QB part: rung 2's walk-forward weight on his pooled rate, times the pooled rate. The opponent's part is left out, since it isn't his. Its sd is the pool's posterior spread.
19. **The usual starter** has the most dropbacks in the team's earlier games that season. In week 1, it's last season's main QB if he's on the first-game roster, else the starter. **A backup start** is a game whose starter (`team_game.qb_id`, known before kickoff) isn't the usual starter.
20. **Replacement level** for season T is the mean pre-game rate of starters in backup starts of seasons before T (−0.027 EPA a dropback from 2010).
21. **His team's expected dropbacks a game** are last season's a game, then this season's so far, shrunk with 4 games of last season's weight.
22. **The value.**
    - **Passing** = (rate − replacement) × expected dropbacks.
    - **Running** = (his designed runs a game − a replacement's) × the premium.
    - **The 80% range** comes from his rate's sd. **A season** is 17 games in the report; the saved history uses the team's games left (call 37).
23. **The market check** fits each game's closing home spread, as the home side's expected margin.
    - **The terms:** home field, team-season ratings (+1 home, −1 away), and β × (the home starter's value less the usual starter's, minus the away side's).
    - **The fit** is by Frisch-Waugh with a sparse least squares, so β is read from starter changes within a team-season. The interval comes from 1,000 resamples of home team-seasons.
    - **Readings:** the actual margin is the second. The margin beyond the spread was added after the run, so it's marked as a reading.

## The map (`mapping.py`)

24. **The map reads the retrospective view** (participation, FTN, NGS, PFR) as a retrospective output; no forecast reads it.
25. **Domain 1, does it follow him:** split halves (odd and even weeks) stepped up to a season, plus stayers' and movers' season-to-season r and the share kept. Each has a 90% interval from 1,000 QB resamples, at the 200 floor and at 100.
26. **Domain 2, does it move his outcomes:** each stat's out-of-fold share of the spread of his game EPA per dropback, and apart his game CPOE. It's computed leaving one season out, on games with 15+ dropbacks, and read alone. The exploration's drop-one unique share wasn't refreshed.
27. **The corners:** "follows him" means stayers' r of 0.30+ with movers keeping 50%+; "matters" means a share of 2%+. The same rule as the exploration.

## The style ability (`style.py`, I197)

28. **The eight items:** sacked, scrambled, out in under 2.5 seconds, past the sticks, deep, completed, intercepted and pressured. Each item's difficulty is a per-season logistic on the situation's cell, the pressure, the coverage and shotgun. The ability runs 2016-2024, since participation's pressure and time to throw start in 2016.
29. **The loadings are fit once, on 2016-2017, and frozen.** Each season's abilities are then fit with the loadings fixed, by L-BFGS in torch. Its sd comes from the curvature at the fit.
30. **I197's tests:** last season's ability beside each outcome's own baseline, walk-forward, targets 2018-2024, 200+ dropbacks in both seasons, against 19 copies with the ability shuffled within each season.

## Downstream (`downstream.py`)

31. **Two downstream readings.**
    - **The yardstick:** the shipped in-season rate (his part, and his part plus the opponent's) scored on the yardstick's QB passing yards boards (next game and rest of season) beside participation, with `score_input` and 19 copies shuffled within each week.
    - **Team-efficiency** (`team-efficiency/off_next3_change` v1): our starter-less-usual rate difference beside its published offense rating and the opponent's defense rating, on the team's EPA per dropback that game. It's walk-forward 2017-2024 (its history starts in 2016), on backup starts and on every team-game.

## Checks (`checks.py`)

32. **The leakage checks.**
    - **The code scan** allows only named reads: the package's own cache, its reports and its source. No file imports around the gateway, and none imports a random splitter.
    - **Future deletion** runs at 8 Sunday cutoffs. Every game from a day after the cutoff is deleted, and the window's own results (that day) are wiped. The window's 154 games must keep their pre-game values.
    - **Why one day:** the first try used a 7-day window. That window can hold a team's Monday game and its next game, whose pre-game values rightly read the first one, so 58 values moved without any leak.
33. **The roster is read only where it was known by kickoff** (`D.roster()`). The known-at check found 79 raw roster rows stamped a day after their game. Three of them reached a forecast: 2016 Arizona's and New England's receivers in the next-season context. None was a QB. Re-running moved rungs 2-4's next-season gains by at most 0.02 points; no verdict changed.

## The saved history (`history.py`)

34. **Six variants**, `outputs/qb-talent/<variant>/<run_id>/history.parquet`, all in one MLflow attempt (run `8d3aa1042522416892448b6220ec5485`): talent, rating, value, next_season, traits and map.
    - In-season rows are stamped at their kickoff. Retrospective rows are stamped 1 March after their input season.
    - `train_end` is the last play known in the seasons the weights were fit on.
    - 2006's rows are left out: no fit read anything before them.
35. **The talent variant's ranges.**
    - **His talent:** the pool's posterior sd.
    - **The next game:** that sd plus σ²/expected dropbacks (coverage 81.5% on 2016-2024).
    - **The rest of the season:** that sd plus σ²/(expected dropbacks × the team's games left) (coverage 75.7%; too narrow, Could be improved).
36. **Next season's history covers every QB season with 100+ dropbacks.** It uses the slope fit on 200-floor pairs with earlier targets, and the drift from those pairs' misses. Input season 2024's 47 rows are the 2025 priors, fit on every pair through 2024 (no 2025 outcome is read). Coverage is 82.6% on 2016-2024.
37. **Value's rest-of-season row** is the game value × the team's games left, as if he starts them all. At week 1 it is his season value.
38. **The traits and the map.**
    - **The traits** are designed runs a game (a Poisson-style range), the run part of his value a game, the style ability and the interception rate.
    - **The interception rate carries `card = "luck"`**, the CEO's product rule: it stays in his rate but is shown as luck. Fumbles lost and non-interception-worthy interceptions also go in the map as luck.
    - **The map's rows are descriptions:** q10 = q50 = q90 = the reading, with the 90% interval in `lo90` and `hi90`.

## What ships

39. **Next season: rung 1** (his pulled EPA per dropback × the second pull's slope). Rungs 2-5 tie with it on 2016-2024 (the tie goes to the simpler rung). Rung 1 clears the league average on both windows and beats 19 of 19 shuffled copies.
40. **In season: rung 2** (his pooled rate beside the opponent's allowed rate), on the next game and the rest of the season.
    - **The next game:** rung 2 clears rung 1 on both windows.
    - **The rest of the season:** it clears on 2016-2024 and ties on 2010-2015 (−0.05 to +7.63), which isn't a reversal under W14 as amended.
    - **The rating (rung 3) doesn't ship:** it ties rung 2 on the next game (+0.55%, −0.08 to +1.29) and loses on the rest of the season (−6.23%).
41. **No model is registered in MLflow's registry tonight.** The histories are pinned in the registry's `history_runs`, as aging's were. Registration waits for the CEO's merge approval.
42. **One expert, with some retrospective rows.** The registry keeps qb-talent's cadence `[in_season]`, as the brief set it. Three histories (`next_season`, `traits`, `map`) are retrospective, and each of their rows says so in its `cadence` column. The gateway then shows them to an in-season reader only for finished seasons (rule m).
    - **Rule m's split** into two experts (`qb-talent` and a `qb-talent-retro`) wasn't made, since the brief agreed one expert. The map is the only output that reads post-season data (participation, FTN, NGS, PFR).
    - **If the CEO vetoes this,** the map and the style ability move to a retrospective expert of their own, with no change to their numbers.

## After the CEO's spot-check (2026-11-30): v2

The CEO: "spot check the backup-start miss please." The spot-check (`projects/qb-talent/build/spotcheck_backup.txt`; RESULTS.md, "The spot-check") found the miss real: v1's next-game forecast ran 0.086 EPA a dropback too high on backup starts. It was below zero in 9 of 9 test seasons and on 2010-2015, and no shuffled copy reached it. So these three calls are new, listed for veto. The saved history is v2: run `cfa68589a8f64f238f565524d81c34f5`. v1's run `8d3aa1042522416892448b6220ec5485` stays pinned beside it.

43. **Replacement level is the averaged backup start** (`value.py`):
    - **The level:** for season T, it is backup starters' actual EPA a dropback in the backup starts of seasons before T. That counts 2007 on, games with 15+ dropbacks, dropback-weighted: one number a season, −0.087 to −0.098.
    - **Why:** the CEO's answer 3 allows it: "I think we can use a generalized value for replacement level but we should not use the actual individual's backup as the value."
    - **Why not v1's level:** v1 used the backups' mean pre-game forecast (−0.026), and that forecast was the thing running 0.086 too high.
    - **What it changes:** every usual starter's value rises by about 2.6 points a game. Value differences, and with them the market slopes, don't see the level. v1's level is kept in the value history as `repl_v1`.
44. **The shipped next-game forecast adds a walk-forward backup-start offset** (`value.py`, `history.py`):
    - **The offset:** when today's starter (`team_game.qb_id`, known before kickoff) isn't the usual starter, his rung 2 forecast adds the mean miss on backup starts of the seasons before. That runs −0.060 to −0.079 a season.
    - **Where it applies:** the same offset goes on the starter's rate in his value (`bk_off`). The rest-of-season forecast and `talent_epa_per_dropback` (his part) are left without it. The miss fades over a run of starts (5th on −0.033), and his talent isn't the situation.
    - **Why it ships:** it beats rung 2 on the next game on both windows (+1.26%, +0.78 to +1.85; +0.62%, +0.06 to +1.24), with 9 of 9 test seasons positive. It's the simplest form of I242.
    - **Its known flaw:** it's flat. It is still too kind under 100 dropbacks seen (−0.069) and too harsh at 400+ (+0.072). I242's scaled prior (N4) has to beat it.
45. **Rung 2 without the offset is saved beside it** as `next_game_epa_per_dropback_rung2`, a reading:
    - **The yardstick's passing board:** v1's rung 2 is clear there (+1.09%), while v2 ties (+0.20%).
    - **Team-efficiency:** v2's starter difference is clear beside its offense rating (+0.88%), while v1's added nothing.
    - **So:** each downstream reader picks its column, and feature selection decides (rule k: an expert's own target decides what ships; downstream decides use).
    - **The version:** `model_version` becomes v2.

## The CEO's answers (2026-11-30)

Relayed from the build chat, word for word:
1. "spot check the backup-start miss please." (Done: calls 43-45.)
2. "yes close h136 as failed." (Closed in HUNCHES.md.)
3. "The replacement level does not need to move to actual backup starts, unless we are averaging those values. I think we can use a generalized value for replacement level but we should not use the actual individual's backup as the value." (Call 43.)
4. "yes I think we can test the qb rate in the yardstick. Yes the play by play rating can stay as a saved reading." (Tested on the passing board, F188 and call 45. A standard yardstick input is crude-forecaster's change, I246. The rating stays saved.)
5. The vault wasn't answered; it stays closed.
6. "no vetoes." (Calls 1-42.)
7. On calls 43-45: "no vetoes." They stand.
8. "yes please merge into main."
9. On why a barely-seen backup plays worse than his numbers: "yes I would argue that when we have observed his play time, the backup played in either garbage time or that the team changed the game plan to fit his needs. But when the backup is forced to play spontaneously then he performs worse because the situation is unfavorable. It could even be the case that they play more often against good defenses or that they play in poor situations (even for the starter) because the start has gotten hurt or benched. I would argue that starters are more likely to get hurt when they are in more stressful and difficult situations because they are pushing their bodies harder. You can log that as a hunch for 40% confidence." (Logged as H141, open, homed in night batch N4.)

## At the merge (2026-11-30)

Merged into main on the CEO's approval (2026-11-30: "no vetoes." and "yes please merge into main."), after the spot-check of the backup-start miss changed what ships (v2, calls 43-45). The CEO's hunch on the backup miss is numbered H141, not H137 as the branch first wrote it, because line-play's kickoff (not yet merged) holds H137 to H140. Status done; the vault stays closed.
