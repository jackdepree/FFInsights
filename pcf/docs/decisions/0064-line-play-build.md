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

## The CEO's answers (2026-12-01)

Relayed by the build chat. The CEO's words, where they apply to line-play:
- **Spot-checks:** "Yes, the spot checks should be those suggested for. I think those 4 are good." For line-play that is F306 (run blocking forecasting the next game).
- **The QB's share of the pressure:** "I think we should. I mean, so the QB's share of pressure rate and like their own consistent impact on pressure rate, I think should be like stripped out of offensive line. But what I mean by that is like the offensive line's pressure rate should be adjusted for the quarterback's performance, basically. So if the quarterback is really bad at getting pressures, like they accumulate a lot of pressures because of the quarterback, that should not hurt the offensive line's rating, right? But what I don't mean is that like if a quarterback is really good at avoiding pressures, then what if we keep that measure in and ignore the quarterback and just say, oh, it's actually for the offensive line. The offensive line's really good at it. No, it should be accounted for. It should be adjusted. So if a quarterback is good at it, it should not look like the offensive line is good at it. It should look like the quarterback is good at it."
- **Last season's ratings:** "ratings should be used as like priors. They should fade in to the first couple of weeks of the next [season] because that should increase accuracy and help with correction."
- **Vetoes and merge:** "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me. And then after everything, after all the projects, we can push to GitHub."

The build chat's instruction for both: ship the QB-adjusted rating and the fading prior if they don't lose; rule k otherwise. The code is `pcf.experts.line_play.ceo` (steps `spotcheck`, `qb`, `fade`, `nextq`). Odds C1-C9, S1 and S2 were written first (`build/ODDS.md`).

41. **The spot-check of F306** (`build/spotcheck_f306.txt`) holds the finding:
    - the pull doesn't carry it: rung 1 with k = 0, 100 or 1,000 carries gains +1.96%, +1.98% and +2.03% (fitted k: +1.88%);
    - PFR's numbers read a week later than their known-at still clear (+1.77%; rung 2 +2.23%);
    - the plain target gives +2.79%;
    - 2024's second half lines up by team at r 0.60.
    - **One flag for rule k:** the raw window (the defense's habit not taken out) beats the adjusted one alone (−0.31%, −0.58 to −0.01) and ties it inside rung 2 (−0.06%, −0.33 to +0.20). Rule k would ship the raw window, which is simpler. It's not changed here: it's beyond the CEO's two asks, so it goes to the CEO first.
42. **The starter's part is his ridge value as is (scale 1)** (`ceo.slopes`, a reading). How much a starter's last-season ridge value moves a game's pressure:
    - for QBs who changed teams: 1.25 (sacks and hits 1.26), because their line is new;
    - for stayers: 2.95, because their line came with them;
    - within team-seasons: 2.40 pooled, but −3.0 to +5.8 season by season, too noisy to fit walk-forward.
    - A between-team slope fit on the seasons before (2.2-2.9) was tried first. It took part of the line out with the QB, and the line's own pressure then stopped being forecastable (+0.82%, not beating its copies).
43. **`line_pass` forecasts the line's own pressure:** pressure over expected less the starter's part (`poe_q`; over the rest of the season, each game's starter's part, `poe_rest_q`). The starter's part is last season's ridge value (I300's), known before the kickoff. A starter with no value from last season counts as 0.
44. **The window isn't QB-adjusted, because it loses.** `m_shq` takes each past game's starter's part (× its dropbacks) out of that game's sacks and hits.
    - On the line's own pressure it loses to the plain window: −0.47% next game (−0.72 to −0.19), −2.50% over the rest of the season.
    - Alone it doesn't beat its copies (+1.33%, −0.28 to +3.04).
    - The plain window ships, fit on the line's own pressure: +1.78% (+0.16 to +3.54), beating its copies.
    - **The cost:** the rating's correlation with the starter's part stays 0.34 (with `m_shq` it would be 0.22). A pressure-prone QB still lands partly on the line through the line's own past games. This is the CEO's open question 1. `m_shq` is saved as a column so it can be read either way.
45. **A first design was dropped:** the window's starters' part as its own column (`qb_w8`), fit by the walk. It took a positive weight (+0.93), so it carried the QB rather than taking him out.
46. **The fading prior:** last season's rating × 0.5^(games played this season / h), with h from {1, 2, 4, 8, 16} games. h is picked for each target season by the earlier test seasons' walked error (the first season uses 16). Games played is the team's games this season before the kickoff (the schedule).
47. **The pass prior is last season's line pressure with that season's QBs' parts out** (that season's ridge values, scale 1), pulled by the pressure k.
    - The fading prior ties rung 1 (+0.35%, −0.47 to +1.08) and ties the constant prior (−0.24%), so it ships under the CEO's rule.
    - h picked: 16 (2018), 1 (2019-2022), 2 (2023-2024).
    - Weeks 1-4: +0.94% (−0.03 to +1.87).
    - Over the rest of the season it ties too (+1.51%), and ships the same way.
48. **The run prior keeps its constant form.** The fading prior loses to the constant one: −0.24% next game (−0.38 to −0.10), −0.90% over the rest of the season. h is picked at 16 games in every season. Last season's run rating keeps helping all season, as PFR's lagged rate stays thin. Rung 2 ships as before.
49. **Between seasons, `line_pass_season` is the season's line pressure with its QBs' parts out.** It ties the old rating on next season's line pressure (−0.54%, −1.28 to +0.20) and beats its copies (+12.4%), so it ships. `line_pass_next_season` forecasts next season's line pressure (its own QBs out).
50. **`pressure_next_game` is unchanged** (the line's window and the starter's part, on pressure over expected). The QB-adjusted window ties inside it (−0.07%).
51. **History v2:** MLflow run `bfc3af4e70a144eeb4364f4c3dcb7414`, pinned as version 2 of both variants in the registry. dline-play's rung 4 reads v2.
52. **Leakage:** the five checks rerun and pass.
    - `m_shq` uses the same checked window function, and only inputs known before the kickoff: the starter's value is last season's, and the scale isn't fit.
    - Games played is the schedule.
    - The future-deletion check doesn't recompute `m_shq`, which isn't shipped as a rating.
53. **The earlier seasons can't test the QB adjustment.** The starter's part needs participation's ridge (2016 on), so before 2017 every starter's part is 0, and the adjusted target and rating equal the old ones there (F308 stands).

**The CEO on the opponent adjustment (2026-12-01, relayed by the build chat), the part for the line:** "I think we should definitely adjust the offensive line play ... an offensive line and defensive line, their performance is so intertwined, because they're going head-to-head, exactly head-to-head, on every single play. So I think it should be adjusted." The full answer is quoted in dline-play's [decision 0065](0065-dline-play-build.md).

54. **The line's windows stay opponent-adjusted, pass and run: the CEO's call over rule k.** The spot-check's flag (call 41) found the raw run window better alone (−0.31% for the adjusted one) and tied inside rung 2 (−0.06%), so rule k alone would ship the raw window. The CEO's answer keeps the adjusted one. This answers RESULTS' open question 2; nothing that ships changes.
    - **How the line's adjustment compares with the CEO's form.** The CEO's form: each opponent's usual rate from its games not against this team, the line's effect as its rate less those usual rates, the next game's forecast as the next opponent's usual rate plus the line's effect. Here each past game's sacks and hits (or yards before contact) has the defense's habit taken out: its previous 16 known games' residual, pulled toward 0 by 300 dropbacks (150 carries). The line's window is the mean of those differences over its previous 8 games, so the line's effect is the CEO's. Three things differ: the habit is pulled, not raw; it is 16 games, not 8; and it can include an earlier meeting with this same line (a division rematch). The target takes the defense out with its season habit, this game left out, so the next opponent's part isn't forecast here: it sits in dline-play's rating and in `pressure_next_game`'s consumers.
    - The CEO's exact form is run as a third window in dline-play (decision 0065), where the next opponent is part of the forecast. Its result applies here in kind; line-play's windows aren't re-run.

## At the merge (2026-12-01)

Merged into main with dline-play on the CEO's approval (2026-12-01: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me."). The spot-check (F306) held and changed nothing beyond the CEO's asks (the QB adjustment, the fading priors, the opponent adjustment). Status done; the vault stays closed.

## The CEO's answers (2026-12-01, after the merge)

Relayed by the build chat after line-play and dline-play were merged into main. The CEO's words:
- **On how far the line's rating should leave the QB out (RESULTS' open question 1):** "I think the current version is enough, maybe you can create an idea or note that can be tested later."
- **On the run prior:** "I think we can far away the run prior." The build chat read "far away" as "fade away": fade last season's run rating like the pass rating, the CEO's call over the data and rule k (fading lost in both builds).

On branch `claude/line-run-prior-fade`, from main. Odds R1-R3 were written first (`build/ODDS.md`).

55. **The run prior's fade, tried at the CEO's ask, its half-life capped at 4 games.** The pick from 1, 2, 4, 8 or 16 games (call 46) chose 16 in every season, which halves the prior only by the season's end. Capped at 4 (`ceo.RUN_HALF`, from 1, 2 and 4), last season's run rating is half its weight after 4 games, a quarter by week 9 and under 6% by week 17. The pick then chose 4 in every season.
    - **Its cost, next game** (`line_run_next_game`, 2020-2024): −1.15% (−1.68 to −0.68) against the constant prior; against no prior, −0.26% (−0.83 to +0.25), a tie. The uncapped fade would have cost −0.24%.
    - **Over the rest of the season** (`line_run_rest_of_season`): −3.89% (−6.15 to −1.80) against the constant prior; against no prior, +1.69%, a tie.
    - **Next season** (`line_run_next_season`): no cost. It is forecast between seasons from the season's rating and doesn't read the in-season prior.
    - **The run rating no longer clears the expert's bar.** Against the league average it gains +1.55% (−0.10 to +3.07) next game, beating its 19 copies (best −0.08%) but with an interval that touches zero, so it doesn't count. With the constant prior it gained +2.67% (+0.91 to +4.31) and counted. PFR's 8-day lag keeps the live rate thin all season, and last season's rating was carrying it. It was saved as history v3 and put back to the CEO with these costs (call 58).
56. **History v3 (the trial):** MLflow run `41efe33c1f1f469d85ff81b03e2d330e`, after the leakage checks reran (all pass). Only the run quantities moved. It stays in MLflow and the outputs but is no longer pinned (call 58).
57. **The CEO's answer 1 is idea I304** (`IDEAS.md`, homed in night batch N8): how much further the line's rating could leave the QB out (it still moves with the starter, r 0.34), tested later. The shipped form stays.

**The CEO's choice after the trial (2026-12-01, relayed by the build chat):** "Okay, so based on what you just said, I think we should definitely, let's keep the prior full season, full weight. We don't need to fade it away."

58. **The run prior is back at full weight; the registry pins history v2 again.** `ceo.RUN_FADE` is `False`, so `fading()` ships the constant run prior again; the capped fade stays in the code as a switch, and `build/fading_prior.txt` still reports the trial. The run rating clears its copies' bar again: +2.67% (+0.91 to +4.31), copies' best +0.04%. Rebuilt with the fade off, the in-season history equals v2 (run `bfc3af4e`) to the last digit, every quantity and row, so v2 is pinned again rather than a fourth version saved.
