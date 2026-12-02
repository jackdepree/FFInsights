# 0069: game-replay's build, its technical calls

**Date:** 2026-12-01 to 2026-12-02 (overnight, after dline-play's and player-opportunity's builds) · **Decided by:** Claude (technical calls, for the CEO's veto) · **Project:** `game-replay` (the build of the agreed brief, `projects/game-replay/BRIEF.md`, "The build (agreed 2026-12-01: "So I agreed to the build draft")").

Every call below is a technical call (CLAUDE.md, "Technical calls and taste calls"). The CEO may veto any of them before the merge. The taste calls are questions in RESULTS.md ("Open questions for the CEO").

## The data (`data.py`)

1. **Read through the gateway, cached once** (`interim/game_replay_build/`): play-by-play and the game table (schedule, closing lines, head coaches, scores) at the end of time, regular seasons 2006-2024; every window is then cut by kickoff (a team's earlier games only), as line-play and dline-play do. The leakage checks verify the cut.
2. **A snap** is the exploration's: a run, a pass, or a penalty with no snap counted, with a down; kneels and spikes out. Its yards include an accepted penalty's yards (for the offense when the defense is flagged). Flags: interception, fumble, first down by penalty, no snap counted (the down is replayed).
3. **A simulated drive** has a first snap and didn't end at the half or the game's end (91% of drives). Its start is the first snap's yardline, down and distance.
4. **Fourth downs:** every go (run or pass), field goal or punt, with the head coach (play-by-play's) and a neutral flag (the score within 16, more than 5 minutes left: H162's situations).
5. **Team codes** are nflverse's current ones (STL is LA, SD is LAC, OAK is LV), so a relocated team's window runs across its move.
6. **The 2025 vault stays closed.** No cached table holds a season after 2024 (the vault check).

## The replay (`engine.py`)

7. **Drives a game:** the offense's last-8 mean of simulated drives, rounded at random (11.4 gives 11 drives 60% of the time, 12 40%), so the mean is kept.
8. **Drive starts:** drawn from the offense's last-8 drive starts (yardline, down and distance together). The brief's design: the opponent's kicking and turnovers don't move the start.
9. **The matchup:** each snap comes half the time from the offense's last-8 snaps and half from the snaps the defense allowed in its last 8 (the brief).
10. **The league mix:** within the chosen pool and bucket, the league's snaps in the bucket come in at weight 5/(n+5), n the pool's snaps in the bucket (the exploration's). The league's pool is the previous season's snaps (complete before the season starts).
11. **League tables from earlier seasons only:** the fourth-down go/kick/punt shares by distance band (1, 2-3, 4-6, 7+) and 10-yard field bin, the field-goal logistic on distance, the rate a fumble is lost, all fit on 2006 to the season before (2007, the burn-in season, uses 2006).
12. **The red-zone share applies only to a red-zone snap drawn in the red zone** (a 3-yard score from the 3 becomes a score from the 15). Found in the first timing run: in the plain shuffle a midfield snap drawn in the red zone was shrunk to a yard or two (12.9 points a team-game against 18.3 after the fix). The situation replay always draws red-zone snaps in the red zone, so it doesn't change.
13. **Interceptions are kept** (partly skill); **fumbles are lost at the league's rate** (luck). A touchdown is 7.
14. **Left out:** return and defensive scores, safeties, two-point tries and missed extra points. The walk-forward shift (call 20) takes their average in.
15. **The two sides are drawn independently** (no shared pace or game state), as in the brief.
16. **Windows** are a team's last 8 regular-season games before the row's kickoff, across seasons (fewer in 2006, which is only a pool).

## The ladder (`ladder.py`, `report.py`)

17. **Seasons:** replays 2007-2024 (2006 is only a pool); every calibration and rung 0's lines are fit on earlier seasons from 2007, so 2007-2008 are the first fits. **Scored:** test seasons 2016-2024 (Elo's history; 2,367 games); the earlier-seasons check 2009-2015 (1,792 games; the brief's 2008-2015 less 2008, which has no earlier season to calibrate on).
18. **Rung 0's margin centre** is Elo's saved forecast (the registry's pinned v1 history) from 2016; before 2016, where Elo's history doesn't exist, a walk-forward line on the two teams' last-8 margins (pulled toward 0 by 4 games, the exploration's). **Its total centre** is a walk-forward line on both teams' last-8 total points (their scored plus allowed, averaged).
19. **Rung 0's width** is the residual sd of its centre on earlier seasons (from 2007; the 2016 width reads the line's misses before Elo's history starts). Quantiles are the normal's at 10, 50 and 90%.
20. **The replay's calibration, walk-forward:** a shift (the mean miss of the replay's centre on earlier seasons: the home field and the left-out scores) and a width factor about the centre (0.40 to 2.00 by 0.02, the lowest range score on earlier seasons). One shift and one factor a season, for margin and total apart.
21. **Rung 3** is the better replay's shape (its draws less their mean) on rung 0's centre, with its own walk-forward shift and factor. The brief recentres the margin on Elo; the total is recentred on rung 0's total centre the same way (the rating supplies the centre, the replay the spread).
22. **The better replay** is chosen on the margin's range score on the test seasons; a tie goes to the plain shuffle (rule k). Rungs 3, 4 and the copies use it.
23. **Rung 4, the coaches' habit:** the head coach's neutral fourth downs in every game before the kickoff (any team, any season), go (1) or not (0) less the league's neutral go share for the cell (earlier seasons), summed and pulled toward 0 by 50 decisions. In the replay it is added to the league's go share in every cell (clipped to 0.5%-99.5%), with kick and punt scaled to fill the rest. First version measured against the all-situations table, which put every coach below the league (−0.04): fixed before any result.
24. **Rung 4b (I400):** the same habit measured within each distance band (1, 2-3, 4-6, 7+), each pulled by 12.5 decisions, and applied band by band.
25. **The expert's bar:** 19 shuffled copies of the better replay. In each, within every week, each team's pools (offense, defense and drives, at its own game) go to another team playing that week. Each copy has 1,000 runs and is calibrated walk-forward the same way; the real replay must score below all 19 on the test seasons. Run for the replay's own centre and for rung 3.
26. **No noise:** rung 3 against rung 0 (the downstream baseline with and without the replay's shape); it fails only if clearly worse (the interval below zero).
27. **The market's cone:** the closing spread (home margin) and total as the centre, with a normal width from earlier seasons' misses. Reported, not a rung.
28. **Elo's own quantiles:** the pinned v1 histories (margin and total), test seasons only.
29. **The range score** is the mean pinball loss over q10, q50 and q90, in points. Gains are percent of the base's range score; intervals are 90%, from 2,000 resampled season-weeks.
30. **The PIT:** the randomized PIT of the outcome under the calibrated draws, in deciles, chi-square on 9 degrees of freedom.
31. **Runs:** 1,000 for every rung and every copy. A season takes about 7 seconds at 1,000 runs, so the brief's fallback (fewer runs for the comparisons) wasn't needed.

## Checks and outputs (`checks.py`, `history.py`)

32. **Leakage** (`leakage.txt`): the code scan; known-at (team games in kickoff order, 200 sampled windows recounted directly from the last 8 earlier games, Elo's forecasts made by the kickoff, league tables from earlier seasons); future deletion at 8 Sunday cutoffs (2016-2024, weeks 3-17: everything after the cutoff deleted, the next week replayed with the same seed); test labels (a season's outcomes shuffled: its calibrated cones don't move, the next seasons' do); the vault.
33. **What ships:** rung 0 for both the margin and the total. Rung 3 ties it on both (rule k: the tie goes to the simpler). Its draws are normal, drawn jointly with the margin-total correlation of earlier seasons' misses. Home and away points are half the total plus and minus half the margin.
34. **The replay's draws are saved beside it, unshipped** (variant `engine`: rung 3, the plain shuffle's shape on rung 0's centre), for the game simulator's build to test on its own targets. They tie the shipped cone here.
35. **Rows** start in 2009 (the first season with an earlier season for every fit); `as_of` is the kickoff; `train_end` the end of the season before.

## The chances margin (B7, `report.chances`)

36. **Expected points at a drive's start:** the mean real drive points (touchdown 7, field goal 3) by 5-yard start bin, fit on earlier seasons (2006-2007 on themselves: burn-in only, before any forecast). Every drive with a first snap counts.
37. **The input:** its last 8, pulled toward 0 by 4 games (as the real margin's), home minus away; next game's home margin from walk-forward lines; squared error. Test 2016-2024; earlier 2010-2015 (the lines need two seasons).

## Found at the end

38. **The saved draws are clipped at 0 points a side** (rule h): the shipped normal cone puts 1.5% of side draws below 0 (the replay's draws 0.3%). The history's quantiles come from the unclipped draws (every side's q10 is well above 0).
39. **I400's remaining parts and I385 get new homes** (W17): this build tests only I400's fourth-down part (rung 4b) and doesn't forecast a team's pass rate or play mix. I400's repeat parts (down-binned tendencies, stayers against changers) and I385 (a new defensive coordinator and the faced pass rate) read the coordinator table and the calls, N7b's data, so they move to night batch N7b; I400's forecast part (the down-binned inputs on a play-mix target) has no target in any planned build and is homed with the parked `play-caller` expert.
40. **I431's empirical quantiles aren't shipped tonight:** the total's gain sits on the tie line (+0.09%, low end +0.00%) and the earlier seasons tie; the shipped cone stays normal so its quantiles and draws agree. I431 graduates flagged small for the game simulator's build.

## The CEO's spot-checks (2026-12-02)

Picked by the CEO ("Both": B8's recentred rank, and N7b's H164). Run after the result, in `projects/game-replay/build/spot_b8.py` (results in `RESULTS.md`).

41. **Two more sets of 19 copies of the plain shuffle, 1,000 runs each:**
    - **set B** is the build's week scheme with new seeds (copy 100-118);
    - **set C** gives every team-game's pools to a random team-game of the same season, any week (copy 200-218).
    - **Why set C:** the season scheme takes more of a team's identity out than the week scheme, which keeps each copy's games in their week.
    - **The cost:** it can hand a week-3 game the pools of a week-15 game from another team. That is later league data, never the game's own teams, and it can only make a copy look better.
    - **Storage:** only each copy's per-game summaries are kept (`draws/spot_*.npz` in the data dir), not its draws.
42. **The rank's spread:** season-weeks resampled (2,000 draws, seed 20261201); the real cone's and each copy's range score are recomputed on each draw. Reported as the median rank, its 90% range, and the share of draws ranked first.
43. **Outcome:** what ships doesn't change. The recentred margin's rank is the middle of every set (9, 10, 10 of 20), so F400 stands. The recentred total's lead over its copies is fragile (ranked first in 26-51% of draws).

## At the merge (2026-12-01)

Merged into main on the CEO's approval (2026-12-02: "Yes, merge and push"). The spot-check (B8, the recentred rank) held in three copy sets and changed nothing that ships. Status done; the vault stays closed.
