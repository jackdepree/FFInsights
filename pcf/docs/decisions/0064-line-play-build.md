# 0064: line-play's build, its technical calls

**Date:** 2026-11-30 (the night of 30 November - 1 December) · **Decided by:** Claude (technical calls, for the CEO's veto) · **Project:** `line-play` (the build of the agreed brief, `projects/line-play/BRIEF.md`, "The build (agreed 2026-11-30)"; the CEO, 2026-11-30: "A", "A, both", and the go: "Please run both line-plays and the player opportunity builds.") · **Results:** `projects/line-play/RESULTS.md` · **Odds:** `projects/line-play/build/ODDS.md`, written before any result · **Vetoes:** open

Every call below is a technical call (CLAUDE.md, "Technical calls and taste calls"). The CEO may veto any of them before the merge. The taste calls are questions in RESULTS.md ("Open questions for the CEO"). The call numbers are the ones the code's docstrings cite.

## The data (`data.py`)

1. **Every input is read a season at a time through the gateway and cached** in `interim/line_play_build/`. Two views:
   - **the live view** (play-by-play, the schedule and the pregame starter, weekly snap counts, PFR's weekly advanced stats) for every in-season forecast;
   - **the retrospective view** (participation's pressure flag and pass rushers, who was on the field) for the targets, rung 2's prior and the plus-minus only.
2. **A dropback** is `qb_dropback == 1`, spikes out, regular season, 2006-2024. The 2025 vault is never read.
3. **Sacks and hits:** a dropback with a sack or a QB hit (play-by-play's flags) counts once.
4. **Linemen** are roster positions OL, T, G, C (and the longer labels). The live starting five comes from weekly snap counts (2013 on); the plus-minus uses participation's linemen on the field (2016 on).
5. **PFR's inputs** are team sums: the passers' `times_pressured` and the runners' carries and yards before contact, by the team the player played for. A team-game with no PFR row has no PFR input.

## The frame (`frame.py`)

6. **The live expectation for sacks and hits** is the league's rate in **last season's** cell (down × distance band × shotgun). No pass-rusher count live: participation's is retrospective and FTN's starts in 2022. 2006 has no last season, so it is burn-in.
7. **The opponent's habit, live:** its previous 16 known games' residual, pulled toward 0 by 300 dropbacks (150 carries for runs). The pulls are fixed guesses, not fit. Each past game's habit is the one known before that game.
8. **PFR's league means** are the ones known before each kickoff: this season's known games, with last season's mean counted as 2,000 dropbacks (1,600 carries). 2018, PFR's first season, uses its known games alone. The league's yards before contact a carry moves up to 0.5 yards between seasons, too much for last season's mean alone.
9. **The window:** the line's previous 8 games whose input was known before the kickoff, across seasons, looking back at most 12 games. PFR's lag (about 8 days) means its window usually skips last week's game.
10. **The expected five** is the previous game's five linemen with the most snaps (ties broken by id). Snap counts are known a day after the game.
11. **Snaps together** is a stand-in: over the team's earlier games where all five played, the sum of the fewest snaps among them. Snap counts don't say who was on the field together.
12. **The pass target (poe)** is the exploration's measure: pressure (participation's flag, or a sack) less the league's rate in its season × down × distance × pass rushers × shotgun cell, less the defense's season habit with this game left out. 2016-2024.
13. **The earlier seasons' target** is sacks and hits over expected, built the same way (season cells without the rushers, the defense's habit with this game left out). Participation's pressure doesn't exist before 2016.
14. **The run target takes the defense's habit out too**, as poe does: yards before contact a carry, less the season's league average, less the defense's season habit with this game left out. The brief named only the league average. A reading on the brief's plain target (`build/run_plain.txt`) gives the same verdicts and slightly larger gains (rung 2 +2.79% next game, against +2.67%).
15. **No situation adjustment for runs.** PFR's yards before contact are per player-game, so there's no per-play down, distance or box to adjust by.
16. **The rest-of-season target** is the dropback-weighted (carry-weighted) mean over this game and the rest of the season.

## The plus-minus (`ridge.py`)

17. **A ridge per season** on each dropback's poe, with the linemen on the field and the passer (+1 each), no intercept. The strength is picked walk-forward from 100, 300, 1,000 and 3,000 by 5-fold held-out games, summed over seasons up to the fitted one. It picked 1,000 every season, as the exploration did.
18. **A lineman with no value last season gets 0** (the average). The five's mean is over all five.

## The ladder (`ladder.py`, `report.py`)

19. **k (the pull)** comes from `pcf.validation.stabilize.components` on team-seasons (the adjusted residual over its dropbacks), fit on the seasons before the row's. Sacks and hits: 238-283 dropbacks; PFR's pressures 276-328; yards before contact 343-418 carries; poe 132-230 (the exploration's guess was 400).
20. **A source's first season borrows its own season's k** (2007 for sacks and hits, 2016 for poe, 2018 for PFR). Those rows are training only: 2007 is never scored, and the PFR rung has no fit in 2018.
21. **Every rung is a walk-forward weighted least squares fit with an intercept.** It's weighted by dropbacks with a pressure read (carries for runs) and needs 200 earlier rows. Rung 0 is the intercept alone: the league average of the target over earlier seasons.
22. **Test seasons:** pass 2018-2024; PFR's comparison 2019-2024 (its fit needs a season); runs 2019-2024 (rung 2 from 2020, its prior needs a PFR season before).
23. **Gains** are shares of the weighted squared error, with 90% intervals from 2,000 resamples of team-seasons. A rung ships if it clears the rung below; a tie goes to the simpler rung (rule k).
24. **The copies:** the rung's columns, shuffled together among teams in the same season-week (between seasons: the same target season), refit through the same walk. A rating counts if its interval clears 0 and it beats all 19.
25. **The range:** a normal range whose variance is a + b / n, fit on earlier seasons' squared misses (n = the game's dropbacks or carries). The range score is the mean pinball loss at 10%, 50% and 90%, against the league average's range built the same way.
26. **Rung 2's prior** is last season's participation poe for the team, pulled by its own k. For runs it's last season's yards before contact over expected, pulled the same way.
27. **Rung 3 is tested beside the rung that shipped below it.** For pass that's rung 1, since rung 2 tied. For runs it's rung 2.
28. **Weeks 1-4** is a reading on the same fit (fit on all weeks, scored on weeks 1-4 only), as the brief's B3 asked. A rung that only adds the prior in weeks 1-4 was also tried, after the run, and ties (`readings.txt`).
29. **I301's half-life** (4, 8, 16 or 32 games) is picked each target season by earlier seasons' walked error.
30. **Next season:** team-season pairs walked by target season, needing 60 earlier rows (pass) or 30 (runs). Target seasons are 2019-2024 for pass and 2020-2024 for runs.

## Downstream, checks and outputs

31. **The yardstick** scores the pulled live rates (`m_sh`, `m_yb`, last season's run rating), not the walked forecasts. The walk's slope only rescales them, the board's lasso rescales again, and the rates reach the board's first seasons. Each is scored alone and beside efficiency and participation, with 19 copies.
32. **The leakage checks:** the code scan, known-at (every window, the five, the starter, the priors), future deletion (8 cutoffs, 180 team-games), shuffled test labels, the vault. All pass (`build/leakage.txt`).
33. **The history's variants:** `in_season` (per team-game) and `between_seasons` (per team and target season). `train_end` is the last play of the seasons the walk was fit on.
34. **`pressure_next_game`** (rung 1 plus the starter's own pressure part, I300) is its own quantity. `line_pass_next_game` stays the line's rating without the QB's part, so experts that add their own QB term don't count him twice.
35. **The between-seasons pass rating is the retrospective one** (participation's poe, pulled). Beside it the live sacks-and-hits rating ties (+4.6%, −0.3 to +9.1), and alone the live one doesn't beat its copies. Runs use the run rating. Input season 2024's rows are the 2025 priors.
36. **Next season's ranges** use one variance per target season: the weighted mean of earlier pairs' squared misses.
37. **What ships** (rule k):
    - pass protection, next game and rest of season: rung 1 (sacks and hits);
    - run blocking: rung 2 (PFR's yards before contact and last season's run rating);
    - between seasons: the retrospective pass rating and the run rating;
    - the five's mean plus-minus, snaps together and the starter's part as columns.
38. **One registry id** (`line-play`), with cadence `[in_season, retrospective]` and two history variants, as qb-talent did. The retrospective variant feeds the in-season one only as last season's prior (rule m). Splitting it into `line-play-live` and `line-play-retro` would change no number.
39. **The earlier-seasons check scores rung 1 on its own target** (sacks and hits over expected) on 2008-2015, beside the same score on 2018-2024.
40. **I302** (the week-of-season term) was tested on 2008-2015 only, because the misses table that suggested it read 2018-2024.
