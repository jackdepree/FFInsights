# 0067: night batch N4 (misses after a change), its technical calls

**Date:** 2026-12-01 · **Decided by:** Claude (technical calls, listed for the CEO's veto at merge), inside the batch's home ([`projects/NIGHT_BATCHES.md`](../../projects/NIGHT_BATCHES.md), N4; run by a session the build chat started after `player-opportunity`'s build: "if usage is left, run night batches N4 and then N7") · **Projects:** team-efficiency, pace, Elo, qb-talent, the crude forecaster (discovery: nothing ships). Report: [`projects/retro/batches/N4.md`](../../projects/retro/batches/N4.md).

## Shared

1. **Scripts, not package code.** Every idea is a discovery script in `projects/retro/batches/n4_*.py`. They read the saved walk-forward histories, qb-talent's package and saved v2 outputs, and the yardstick's saved passing board. No package code changed. A graduate is built by the build that takes it.
2. **Branch.** `claude/batch-n4-n7`, cut from `main` at 43bfc8b, which has qb-talent's v2 code and histories (run `cfa68589a8f64f238f565524d81c34f5`). Nothing was merged in.
3. **The vault stays closed.** Each history read is a pinned run that stops at 2024, filtered to `game_id < 2025`: Elo margin `21082e26`, pace `runs_full` `252161d4` and `dropbacks_full` `d39f53b1`, team-efficiency `off_next3_ridge` `ad4e5099` and `def_next3_ridge` `7c022658`. The defense runs `66ea75df` and `b32a3d69` have 2025 rows, so they aren't read. Outcomes come from a gateway limited to 2015-2024. qb-talent reads 2006-2024.
4. **Seasons.** The team histories start in 2016. A shift fit on earlier seasons uses 2016 onward and scores 2017-2024. The rows' "tuned on 2007-2015" couldn't be done, and there's no earlier window (disclosed). qb-talent scores 2016-2024 with 2010-2015 as its earlier window (W14). The passing board scores 2019-2024, with 2018 as its earlier season.
5. **Change flags (I47's rules, `n4_common.events`).**
   - A new head coach: the season's first-game coach differs from last season's final regular-season coach. Flagged in games 1-4.
   - An in-season QB change: the starter differs from the team's last game's starter. Flagged in games 1-4 of the new starter's run.
   - Off bye: the tag table's `tag_off_bye`.
6. **Intervals and pass rules.** Team rows resample weeks (1,000 draws). qb-talent's rows use its own `gain`: dropback-weighted, QBs resampled, 2,000 draws. A shift clears if its interval on the flagged rows sits above 0 and all rows' point gain is ≥ 0 (N4.md, written before the run).

## The ideas

7. **I41.** The shift is the earlier seasons' mean miss on flagged rows. The extremes check regresses the miss on the flag and on last season's level (the team's mean outcome less the league's), weeks resampled. It graduates flagged small (2021 and 2023 carry it).
8. **I54.**
   - (a) A flat shift.
   - (b) qb-talent v2's `next_game_epa_per_dropback` for the new starter at this game, less the old starter's last forecast before kickoff (an as-of join), times a slope fit walk-forward with no intercept. A row without both forecasts gets 0 (2% of rows).
   - (a) and (b) together: the shift fit on (b)'s leftover misses, scored from 2018.
   - The flat shift graduates: (b) ties, and the two together tie against the shift alone (rule k).
9. **I56.** A shift on pace's `_full` runs and dropbacks in the first game after a bye.
10. **I85.** Coverage is the share of outcomes inside q10-q90. The widening scales both halves of the range around q50 by one factor (1.00-2.50, steps of 0.05), fit walk-forward on earlier flagged rows to 80% coverage. It's scored by the range score (the mean pinball loss over q10, q50 and q90) on the flagged rows. Elo flags a game if either team is in games 1-4 after a change.
11. **I148.** Retro 4's alarm, rebuilt on the pinned fast-trait histories: shotgun and tempo from schemes-v2, pass rate over expected and no-huddle from pace. Each trait's misses are standardized and averaged over two games; the top 5% sound the alarm for the next game. Known changes are dropped: a new coach's or a new starter's games 1-4. The shorter memory adds a walk-forward weight (clipped to 0-1) times the gap between the last 2 games' EPA a play (from the team-game stats) and the forecast.
12. **I247.**
    - Four bins of dropbacks seen before the game (`st_seen` in qb-talent's values: under 100, 100-250, 250-400, 400+). Each bin's offset is the earlier seasons' mean miss of v2 on backup starts (from 2007; at least 20 rows, else 0), added to v2.
    - v2 already carries the flat offset, so this scores the bins against it. Rookie status isn't in the cached tables, so it's untested.
    - It graduates. Its earlier-seasons tie and the bins' origin go in the case against, and I380 re-tests it as a smooth prior.
13. **I240.** Rung 2's design (M1 and the seven context columns) is fit walk-forward on earlier movers only (at least 15), against rung 1 on movers, pooled 2010-2024, at floors 200 and 100. The shipped rung 2 on the same movers is reported for reference.
14. **I245.** On 100-300 dropback pairs at the 100 floor: qb-talent's rung 5 (the season-end rating, fit on every pair), and a rung 5 fit on the thin pairs only, each against rung 1.
15. **I68.** Two Saturday-known inputs on the passing board, joined by game and team: his run of consecutive starts through the team's last game (0 if he didn't start it, capped at 8), and a new in-season starter in starts 1-4. Scored beside participation and against the crude forecast alone, with 19 copies, on every row and on the flagged rows.
16. **H141** (the CEO's; a proposed verdict only).
    - (1) Garbage time is the possession team's win chance under 0.1 or over 0.9 (play-by-play's `wp`, on every dropback). The share is over each QB's career dropbacks before kickoff, by kickoff order.
    - (2) The opponent is qb-talent's `rating_opponent_defense` at kickoff (its r with the game's EPA is +0.096, so higher means softer), against all QB games.
    - (3) The usual starter's last game with 15+ dropbacks before his team's first forced start, against his other games that season, by sacks plus QB hits a dropback and his mean score differential.
    - (4) Stands in for down-weighting garbage dropbacks: a walk-forward slope on garbage share (centred on earlier backup starts) added on backup starts.

## Homes

17. **The graduates go to `team-strength`:** I41, I54 and I247, with the new idea I380. It's the registry's first model that reads Elo, team-efficiency and qb-talent together (`depends_on`). A row is added to NIGHT_BATCHES' builds table. The report asks the CEO whether a short v3 should take them first.
18. **I68's Saturday form is I51** (the probable starting QB, graduated in N1 and built in `player-opportunity`), so no new idea is opened for it.

## The CEO's answers (2026-12-01)

Relayed by the build chat, quoted as given. The full text is in [N4.md](../../projects/retro/batches/N4.md#the-ceos-answers-2026-12-01).

- The spot-checks: "Yes, the spot checks should be those suggested for. I think those 4 are good."
- H141: "I think we can keep Hunch 141 open for the game plan built around him part. I think that could be interesting if we can squeeze that in somewhere and try and test that."
- The graduates' home: "I think N4 should go into team strength."
- Vetoes: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me. And then after everything, after all the projects, we can push to GitHub." Calls 1-18 stand.
- The CEO's read on I54 is logged as ideas I381-I383 (below).

## Calls added after the answers

19. **I247's graduate becomes two bins** (under 100 dropbacks seen, 100+), by rule k. The spot-check (`n4_i247_spotcheck.py`) found two bins tie four on 2016-2024 (+2.50% against +2.53%) and do better on 2010-2015 (−0.99% against −1.69%, both ties). The earlier window ties because the gradient barely exists before 2016 (v2's miss under 100 dropbacks −0.011 against −0.069), not because of 2015 (without it −0.43%, still a tie). Nothing ships yet: `team-strength` isn't built.
20. **H141 (5) compares within a team-season.** For each team-season with both, the mean of the backup starts less the mean of the usual starter's games (qb-talent v2's rows, `how` "usual starter"), averaged over team-seasons and resampled by team-season (1,000 draws). The play mix comes from play-by-play's regular-season runs and passes: `pass_oe` (percentage points), shotgun, air yards on attempts (sacks out), the share at 20+ air yards, and FTN's play action on attempts (2022-2024). Forced, planned and under-100 splits use v2's `how` and `st_seen`. The r with v2's miss is a reading after the game, not a pay test.
21. **I381's first look** compares N4's games 1-4 after an in-season change with the same team's games before any change that season (`since_qb` empty), 2015-2024, by the same paired method.
22. **I383 closes "not planned".** The psychological domain (chemistry, communication, fit as a backup) has no free data. It can be reopened if a free source turns up.
23. **The new ideas I381, I382 and I384 are homed in `team-strength`**, with N4's graduates (the CEO's "N4 should go into team strength"). I384 (a backup start lowers the team's pass rate over expected) is H141 (5)'s pay test; H141 itself stays open.
