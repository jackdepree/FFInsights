# 0070: night batch N7b (coaches and calls, second night), its technical calls

**Date:** 2026-12-02 · **Decided by:** Claude (technical calls, listed for the CEO's veto at merge), inside the batch's home ([`projects/NIGHT_BATCHES.md`](../../projects/NIGHT_BATCHES.md), N7b). It was run by a session the build chat started, after game-replay's build ("if usage is left, night batch N7b") · **Project:** retro (night batches) · **Report:** [`projects/retro/batches/N7b.md`](../../projects/retro/batches/N7b.md)

## Shared

1. **One script, not package code:** `projects/retro/batches/n7b.py`.
   - **What it reads:** play-by-play (`play.pbp`, regular season, 2006-2024); participation's pass rushers and pressure flag (`play.participation`, 2016-2024, for I262 only); the game table (schedule, pregame lines and coaches, result); the coordinator table (`interim/coordinators/coordinators.parquet`, decision 0068); and game-replay's walk-forward coach habit (`ladder.coach_shift`, decision 0069).
   - **What it reuses:** N7's `plays`, `coaches`, `boot_r` and `boot_gap`, and `n7_coord`'s `coord`, `pairs`, `norm` and `last_name`.
   - Every read stops at 2024.
2. **A call's risk** is the league's sd of EPA for that call in its cell, fit on the other seasons (leave one season out).
   - **The cell:** down × distance band (1-3, 4-7, 8+) × field zone (own 1-20, 21-80, the red zone). A cell with under 30 plays in the other seasons falls back to the call's own sd.
   - **The calls:** a designed run; a kneel; a pass by air yards (behind the line, 0-9, 10-19, 20+); a dropback with no air yards (a sack, a scramble, a throwaway). Each is split by shotgun, except the kneel. Spikes are left out.
   - **Risk over the cell** is the call's risk less the mean risk of every call made in that cell that season. It takes the situation mix out, leaving the choice.
   - nflverse's EPA is in-sample before 2020. It is used only as the outcome whose spread is measured.
3. **Score bins:** leading by 9+, 1-8, tied, trailing by 1-8, trailing by 9+, by the score before the snap. Halves: quarters 1-2 and 3 on (overtime counts in the second half).
4. **Intervals:**
   - A mean difference resamples games (1,000 draws, multinomial weights on per-game sums).
   - An r resamples teams (N7's `boot_r`).
   - A forecast gain resamples season-weeks (`n4_common.gain`).
   - I385 resamples teams.

## The hunches and ideas

5. **H163:** teams leading by 9+ against trailing by 9+, by half. The mean risk of their calls; the same on risk over the cell; with kneels out; the call mix; and the gap by season.
6. **H164:**
   - **The state:** a team-game's halftime margin is the score at the first play of the third quarter.
   - **The calls:** its second-half risk while leading (or trailing) is the mean of its calls' risk less the league's mean in the same season × score bin × half, over 8+ plays.
   - **Expected win chance at the half** comes from a logistic on the halftime margin, the team's spread and their product, fit leave one season out. nflverse's `wp` isn't used.
   - **The test:** thirds within each season. Win (1, ½ for a tie, 0) less expected, safest third against riskiest; for the inverse (trailing at the half), riskiest against safest.
7. **H164's habit form, added after the first results:**
   - **Why:** the inverse came out with the same sign as H164 (riskier trailing teams win less), so the written form reads the game's course back.
   - **The form:** each team-game takes the team's risk over the league's from its previous 16 games (plays weighted, games before this one only, across seasons). A leading habit needs 60+ plays; the whole-game habit needs 300+.
   - **Placement:** it runs last, so the earlier forms' draws are the first run's.
   - **It decides the proposed verdict,** because only it is free of the game's course.
8. **I266:** the whole-game risk over the league's (same season × score bin × half), 30+ plays. Expected win chance is the pregame logistic on the spread alone, fit leave one season out. A second form uses the half's expected win chance; the habit form is as in call 7.
9. **H165:** the tilt.
   - **The measure:** a team-season's second-half risk over the league's (season × score bin) when leading by 9+, less when trailing by 9+. It needs 20+ plays in each state and is centred by season.
   - **Head coaches:** N7's rule (his last game's coach for t, the opening coach for t+1).
   - **OCs:** from the coordinator table. The last-named OC (`oc_final`, else `oc`) for t, and the opening OC for t+1, matched by normalized name.
   - **Movers:** the same name on a different team the next season.
   - **Within a season:** odd against even weeks, 10+ plays a state.
10. **I265:** game-replay's pooled coach habit (`coach_shift(bins=False)`, column `g0`: walk-forward, coach games before kickoff). The two coaches' habits are summed for the game.
    - **The test:** least-squares lines fit on earlier seasons only (400+ rows): the total on the closing total, with and without the habit; and the absolute margin on the absolute closing spread, the same way.
    - **Scoring:** squared error. Test window 2016-2024; earlier window 2010-2015.
11. **I262:**
    - **The rate:** blitz pressure is the pressure rate on dropbacks with 5+ pass rushers, centred by season, per defense-season.
    - **The movers:** a DC named last at t on one team and opening at t+1 on another.
    - **The fit:** one least-squares fit, the new team's rate on his old team's rate and on the new team's own rate at t. Pairs resampled.
12. **I385:** N7's I251 pairs (`n7_coord.pairs`, the defense's part of the faced pass rate over expected, last 8 of t against the first 8 of t+1), with both seasons' DC named.
    - **The test:** the plain carry against the carry multiplied by "DC kept" (a new DC's carry set to 0, so the line pulls it to the league).
    - **Scoring:** leave-one-season-out lines, squared error, teams resampled.
13. **I400's repeat parts:** five tendencies, each centred by season (and by bin for the binned ones): pass rate over expected, shotgun, no-huddle, deep share (air yards 20+), and fourth-down go over expected (N7's cells).
    - **The bins:** early downs (1-2) against third down. For fourth-down go: 1-2 yards against longer.
    - **The comparison:** the season-to-season r pooled against binned, and the head coach's stayers-less-changers gap by bin (N7's `boot_gap`).
    - **Not done here:** the forecast part stays with `play-caller` (decision 0069, call 39).

## Closings

14. **Proposed only; the CEO closes them:** H163 held, H164 failed, H165 failed.
15. **Claude's to close:**
    - **Killed:** I266, I265, I262 and I385.
    - **I400:** its repeat parts are closed in the row, and the row stays open for `play-caller`.
16. **Findings and logs:** F408-F412 in `FINDINGS.md`; the call-risk measures in `CONSISTENCY.md`. No new hunches, and no new ideas: H164's cleaner causal test is a question for the CEO, not an idea.

## The CEO's spot-checks (2026-12-02)

Picked by the CEO ("Both": H164's mirror test with the habit form, and game-replay's B8). Run after the result, in `projects/retro/batches/n7b_spot.py` (results in `N7b.md`).

17. **One side per game:** each game keeps the home or the away side, chosen with seed 20261202, so the leading and trailing samples share no game. The in-game and habit forms are re-run on that half.
18. **Habit windows:** the previous 8, 16 and 32 games. The plays floor scales with the window: 30, 60 and 120 plays while leading (or trailing).
19. **Close games:** within 8 points at the first play of the fourth quarter.
    - **In-game form:** the fourth quarter's own calls while leading (or trailing), 5+ plays.
    - **Expected win chance:** refit at the start of the fourth (the margin, the spread and their product, leave one season out).
    - **Habit form:** the 16-game habit.
20. **Outcome:** no verdict changes. H164 stays proposed failed, and I266 stays killed.
21. **The CEO closed H163-H165 as proposed** (2026-12-02: "As proposed"): H163 held; H164 and H165 failed. Real?: H163 yes, H164 no (not shown), H165 partly. Pays?: H164 no; H163 and H165 not tested.
