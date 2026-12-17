# expectation-audit's build: odds and pass rules, written before any run (2026-12-17)

Branch `claude/expectation-audit-build-e5df79`, from `main` c254e99. All runs on a copy of the data folder in this worktree's `pcf/data/` (gitignored), so no shared table is overwritten before the merge. Seasons end at 2024 (`seal()` in every script).

## The noise ceiling (from the first look)
- **The most a leak could be worth:** our refit trained in-sample through 2019 beats the walk-forward one by 0.7% (EP), 0.7% (CP), 1.3% (`xpass`), 2.0% (WP), 2.8% (xYAC), 5.9% (Vegas WP) of play-level loss. nflverse's measured edge is a fraction of that.
- **What a consumer can see:** xYAC and CP enter each consumer as one input among many, summed over a player's catches, so the expected move is a small fraction of the play-level edge. Fitting noise: a second seed moves a refit's loss by 0.03% to 0.28%.

## The rules (decided before the runs)
- **Step 1 (xYAC) and step 2 (`xpass`):** the swap is a leak and level fix the brief decided on, so it ships unless a consumer's rerun is **clearly worse** (the 90% interval of new minus old sits below zero) on its own target, or its shipped check stops passing (beats its baseline, its shuffled copies, its ranges in 75%-85%). A tie ships the swap.
- **Where the target itself is the measure** (schemes-v2's pass rate over expected, stabilization's YAC and pass rate over expected), old and new have different targets, so each is read against its own baselines, and the paired comparison is made on a common raw target (the next game's pass rate; the next season's yards after the catch).
- **Step 2, which replacement (I878):** recentred nflverse `xpass` replaces `pcf_xpass` only if it beats it **clearly on both** play-level log loss (2010-2024, seasons resampled) and the next game's pass rate from the season to date. Otherwise `pcf_xpass`, already built (the simpler side). Recentring: each play's nflverse `xpass` plus the league's (pass - xpass) over this season's earlier weeks, pulled toward last season's with a weight of 2,000 plays.
- **Step 3 (EP, CP, WP):** keep nflverse's unless a consumer's rerun on a walk-forward refit is **clearly better** (90% interval above zero) on its own target. A tie keeps nflverse's. EP is read through team-efficiency, CP through qb-talent and stabilization, WP through the neutral-situation flag (tendencies): how many plays flip and how far team-season rates move.
- **Step 4, H260:** an expectation's over-expected measure "pays" if it counts on the yardstick beside participation (`score_input`: clears its interval and its 19 shuffled copies). H260 **holds** if in-band (R² 0.20-0.80) measures pay more often than out-of-band ones with a one-sided Fisher p under 0.10; **fails** if their rate is not higher; otherwise unclear. Read at the play level (primary) and on game sums (secondary).
- **Step 4, I873:** an event "adds" if the given-the-event measure counts on the yardstick beside participation **and** the before-the-snap measure. I873 holds if at least one of the listed cases adds.
- **Step 5, I877:** live-now survives if the lagged call rates keep a third or more of the calls' gain over the situation for time to throw **or** depth of target (context-live's walk, 2023-2024). Otherwise live-now is dropped and the CEO is told. If it survives, stop and ask (variant of context-live, or a new expert `context-now`).

## Choices fixed before the runs
- Walk-forward xYAC and CP: the first look's features, boosted trees, up to 10 earlier seasons from 2006, at least 1 (pace uses 3; one season is about 11,000 completions, enough for these small models, and 3 would blank 2007-2008). 2006 stays empty.
- Step 4's expectations: one uniform walk-forward set from the situation plus next-day fields (shotgun, no-huddle), so every outcome has 2009-2024. context-live's own histories start at 2023, too short for the boards (2016 on). Pressure is a QB hit or a sack (play-by-play); time to throw and participation's pressure are left out (known only after the season).
- Step 4's I873 events are play-by-play only: the run's side and gap (rush yards, run success), the catch point (yards after the catch), the throw's depth and side (completion). FTN's events start in 2022, too short for the boards.

## Claude's odds (2026-12-17, before any run)
| Bet | Odds | Size |
|---|---|---|
| S1a opportunity-quality (`eff_trees`): the xYAC swap moves its range score by under 0.1% | 90% | 0.00% (80% -0.03% to +0.04%) |
| S1b qb-talent: rung 2's forecasts move under 0.1% of squared error | 80% | 0.00% (80% -0.1% to +0.1%) |
| S1c stabilization: YAC over expected keeps its verdict (beats the raw rate next season, same shipped rung or average) | 75% | the season-to-season repeat moves under 0.05 |
| S1d no consumer is clearly worse | 90% | |
| S2a schemes-v2: the pass rate over expected forecast still passes, and the common-target move is under 0.5% | 80% | 0% (80% -0.3% to +0.4%) |
| S2b td-expert's champions move under 0.1% of log loss | 90% | 0.00% |
| S2c stabilization: the team pass rate over expected verdicts unchanged | 85% | |
| S3a team-efficiency with walk-forward EP is clearly better | 10% | 0% (80% -0.5% to +0.3%) |
| S3b a CP consumer is clearly better with walk-forward CP | 10% | 0% (80% -0.2% to +0.2%) |
| S3c under 3% of plays change their neutral flag with walk-forward WP | 65% | about 2% |
| S4a H260 holds at the play level (the CEO 25%) | 25% | gap +10 points (80% -25 to +40) |
| S4b H260 holds on game sums | 20% | |
| I873 (IDEAS.md, 2026-12-15) | 35% | +0.2% |
| I877 (IDEAS.md) | 35% | 15 points of the gain kept (80% 0 to 40) |
| I878 (IDEAS.md) | 55% | -1.2% log loss |

## Addendum, before step 4 ran: the measures and how they are scored
- **Outcomes and boards** (each measure is scored on its one board): the rusher's run outcomes (yards, stuffed, 10+, success, first down, touchdown) on the rushing board; the QB's dropback outcomes (pressure, sack, yards, 20+ pass, success, first down, touchdown) on the passing board; the receiver's attempt outcomes (depth of target, completion, yards after the catch) on the receiving board; the team's penalty and pass-or-run on the team board. EP and WP have no player or team "over expected" of their own beyond EPA, so they are listed, not scored.
- **The history:** the measure over the last 16 games known by the board row's moment. Play level: residuals summed over those games, divided by plays plus 50. Game level: residuals summed by game, summed over those games, divided by games plus 4. No history is 0, for played and unplayed rows alike.
- **"Pays":** `score_input`'s `counts` beside participation (players) or Elo (teams), 19 shuffled copies.
- **R², the x-axis:** play level, the share of the outcome's variance the walk-forward expectation removes; game level, the same on each player's or team's game sums (actual against expected). Band 0.20-0.80 at the level being read.
- **I873's test:** the board with the before-the-snap measure, against the board with both; the given-the-event column is shuffled within each week for the 19 copies. Cases: rush yards and run success given the run's side and gap, yards after the catch given the catch point (`pcf_xyac`), completion given the throw's depth and side.
