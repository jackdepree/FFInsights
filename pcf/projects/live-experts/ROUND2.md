# live-experts round 2: build report

Branch `claude/live-experts-round-2-40886c`. Brief: [BRIEF.md](BRIEF.md), "Round 2 (2026-12-07)". Nothing here runs live until it is merged and pushed.

## Step 1: the run doesn't miss

**What changed** ([decision 0084](../../docs/decisions/0084-the-ledger-run-does-not-miss.md))
- Every model runs in its own process with its own time limit (3 × its trial time, at least 5 minutes), four at a time. A crash or an overrun is logged and skipped.
- A heartbeat is pushed to `pcf-data/ledger/heartbeat/2026/` when a run starts and when it ends. `pcf ledger score` now lists every scheduled run as ran, nothing due, models failed, failed, died or missed.
- The run asks Windows to stay awake. A failed data pull runs on the data on disk. A failed wrapper step no longer stops the later ones, and the log is written line by line.
- A model that finishes with no rows is recorded.

**Why runs were lost** (from the logs and Windows' event log): Smart App Control once (Nov 19), the PC going back to sleep twice (Nov 21, Dec 3), and one unknown (Nov 22). The empty logs came from the wrapper holding all output until Python exited.

**Tests**

| Test | Result |
|---|---|
| Nothing missed silently | **Pass.** A planted crash (`elo/margin`) and a planted hang (`elo/total`) on the real runner: the run finished in 5.1 minutes, wrote the other three models, logged both reasons and pushed the heartbeat. Also in `tests/validation/test_runner.py` |
| Within the budget (step 1's models) | The 45 live models in **25.2 minutes**, against 54 on Saturday Dec 5, none failed. Without the pull (about a minute) |
| Full pytest | 1043 passed |

- **There are 45 live models, not the brief's 48:** pace has 21 (12 forecasts and 9 yardsticks), not 24.
- **Participation wrote no rows in that trial,** because nflverse hasn't published week 14's rosters yet (it was Monday). It now shows as `no_rows`.
- **Memory is the tight part.** With about 2 GB free at the start, four participation models ran the PC to its limit. A third and fourth job now wait for memory.

**One thing for the CEO (needs a yes):** the scheduled task is set not to start on battery, and to stop if the PC is unplugged. `register-ledger-task.ps1` now turns both off, but only when it is run again. I haven't run it.

**The case against**
- The two sleep failures are inferred from the event log's times. Keeping the PC awake may not be the whole story, and a user choosing Sleep or closing the lid still stops a run.
- Nothing here wakes a PC that is shut down. A missed run is now counted, not prevented.
- 25 minutes was measured on one afternoon's free memory. A busier PC runs fewer at once and takes longer.

**Suggested spot-check:** the planted run's heartbeat in `pcf-data/replay/test-heartbeat/2026/`: two models failed with their reasons, the other three written.

## Step 2: the fantasy core

**What changed**
- **22 forecasts join the run.**
  - `td-expert`: its 7 shipped forecasts, and the season rate as the yardstick.
  - `opportunity-quality`: its 5 champions, and last-4 efficiency as the yardstick.
  - `player-opportunity`: targets, carries and both together, next game and rest of season.
  - `qb-talent`: the listed starter's EPA a dropback, and his value in points.
- The last two run through **adapters** that call their own code at the run's moment (decisions [0085](../../docs/decisions/0085-live-adapters-and-player-opportunity.md), [0086](../../docs/decisions/0086-qb-talent-live.md)). The pipelines gained parameters; their maths is unchanged.
- **Each expert's features are now built once per run** ([0088](../../docs/decisions/0088-one-process-per-expert-for-shared-features.md)). Without this the run would have missed the budget by a wide margin.

**Tests**

| Test | Result |
|---|---|
| Same as the backtest | **player-opportunity: exact** at 2024 week 10 (343 players, six forecasts, no difference). **qb-talent: close, not exact** (below). **td-expert and opportunity-quality:** the harness's own fit and features at the run's moment; their saved histories were refit by season, so rows aren't expected to be equal |
| Before kickoff | The ledger's guards are unchanged: no row for a game that has kicked off, nothing dated after it is written |
| The replay | Weeks 1-13 pushed to `pcf-data/replay/2026/20261207T220920Z_weeks1-13`, none failed. **13 of 14 scorable forecasts are inside their backtest's 90% interval.** Flagged: `td-expert/team_next_volume+line` (team touchdowns), range score 1.724 against an interval of 1.635 to 1.714, just outside. 8 can't be scored yet: the 7 rest-of-season forecasts, and qb-talent's value |
| The scorecards | `pcf ledger score` scores each against its own outcome and pinned backtest. `qb-talent/value` has no outcome to score. **The ECR comparison of targets and carries can't be built:** nflverse's FantasyPros archive holds ranks and projected points only |

**For the CEO's eye**
- **qb-talent's backtest had a little look-ahead.** It measures each play against the whole season's league average, which isn't known mid-season. Live forecasts differ from its history by a median 0.008 EPA a dropback (largest 0.020; value 0.15 points, largest 0.77).
- **player-opportunity's player rungs don't train on 2025:** participation has no walk-forward history for it, and making one would open the vault.
- **The listed starter isn't always who plays** (3 of 26 at 2024 week 10).

**The case against**
- The 2026 live rows are the first time these two pipelines have run on a season in progress. Exact agreement at one 2024 week says the code path is the same, not that 2026's data arrives in the shape 2024's did.
- The weekly roster for a week is published during that week. If it is late, every player model has no rows (now recorded as `no_rows`, but still lost).
- Shared features mean one hung variant takes its expert's remaining variants with it.

**Suggested spot-check:** one starting running back in `player-opportunity/carries` for week 14 or 15: his chance of a snap, his share and his team's carries, against what you'd expect.

## Step 3: who plays and the conditions

**What changed**
- `availability`: `next_logit`, `next3_chain`, `rest_chain`, and its lookup table as the yardstick.
- `environment`: the total ([0087](../../docs/decisions/0087-environment-total-live.md)), set against the closing total beside Elo's.

**Tests**

| Test | Result |
|---|---|
| Same as the backtest | environment: exact at 2024 week 10 (13 games). availability: the harness's own code at the moment |
| The replay | Same run. **All 4 scorable are inside their intervals** (`next_logit`, `next3_chain`, the lookup table, environment's total). `rest_chain` waits for the season to end. In a replay the line is the closing line, so environment's average miss beside the close (10.46 against 10.49 points, 180 games) says nothing |
| The scorecards | availability on its own outcomes and pinned backtests; environment's total against the close |

**A scorecard bug, found and fixed:** availability's 3-game and rest-of-season forecasts were scored while their windows were still being played, counting the games to come as played with no absence. It made `next3_chain` look far worse than its backtest (8.38 against 6.46; fixed: 6.48). The scorecard now scores an outcome only once its last game is known. No other model, round 1's included, had unfinished windows.

**The case against:** environment's total is the market line plus a constant, so its record against the close mostly measures how the line moved after the run. It adds no opinion about the total.

**Suggested spot-check:** `availability/next_logit` for the players listed Questionable in one week: do the chances look like football?

## All three steps together

| Test | Result |
|---|---|
| Within the budget | A full run at a Saturday moment wrote **all 72 models in 22.4 minutes** (the pull adds about a minute; the injury wait can add up to an hour on a day nflverse is late). Run at week 13's Saturday, because week 14's rosters aren't published yet |
| Nothing missed silently | **Pass again on the final code.** The planted crash and hang: 5.1 minutes, the other three models written, both reasons logged, the test heartbeat pushed |
| Full pytest | 1052 passed |

## Technical calls for the CEO to veto

1. Each model in its own process with a time limit of 3 × its trial time, at least 5 minutes; at most four at once, fewer when memory is short; a heartbeat at start and end ([0084](../../docs/decisions/0084-the-ledger-run-does-not-miss.md)).
2. Pipeline experts run through adapters that read `team_game.pregame` (line and listed starter) as of the data pull, not kickoff; player-opportunity doesn't train its player rungs on 2025 ([0085](../../docs/decisions/0085-live-adapters-and-player-opportunity.md)).
3. qb-talent is forecast for the listed starter, measured against the season so far, not the whole season ([0086](../../docs/decisions/0086-qb-talent-live.md)).
4. environment's total is logged as the build ships it ([0087](../../docs/decisions/0087-environment-total-live.md)).
5. One process per expert, so its features are built once ([0088](../../docs/decisions/0088-one-process-per-expert-for-shared-features.md)).
6. The scorecard waits for a window's last game before scoring it.

## Rows for the build chat to log

- qb-talent's backtest measures each play against the whole season's league average (a small look-ahead); a candidate for a re-run on the season so far.
- nflverse's FantasyPros archive has no projected targets or carries, so the brief's ECR comparison of volume has no data.
- The listed starter at the run's moment didn't play in 3 of 26 team games (2024 week 10).
- The brief says 48 live models; there were 45.
- Follow-up, not fixed: the run record's list of uncommitted files loses the first line's leading space (shows `cf/src/...`).

## Questions for the CEO

1. Run `register-ledger-task.ps1` again, so a run starts and keeps going on battery?
2. environment's total is the line plus a constant. Keep logging it, or drop it?

Merging and pushing are the build chat's, on your yes: a push changes what runs live.

## The CEO's answers (2026-12-07)
- **Merge:** "Merge the rounds 2's three steps into main."
- **The scheduled task:** "Rerun the register-ledger-task.ps1 please": run by the build chat on 2026-12-07, so the run starts and keeps going on battery.
- **environment's total:** "Yes we can drop environment's total for now": taken out of `live.ADAPTERS` (decision 0087's note); 71 models run.

## Step 4: the lines, vacated shares and game ranges

Built 2026-12-07 and 08, after the first three steps were merged. Not merged or pushed.

**What changed**
- **19 forecasts join the run (71 → 90).**
  - `vacated-live`: each player's snap, target and carry share, with the change an expected absence makes (3).
  - `line-play`: the line's pass protection and run blocking, next game and rest of season, and the team's pressure with its starting QB (5).
  - `dline-play`: the matchup's pressure (two versions), sacks and stuffs, and the front's pass rush and run defense (7).
  - `game-replay`: ranges for each side's points, the margin and the total (4).
- Each runs through an **adapter** that calls the expert's own code at the run's moment (decisions [0089](../../docs/decisions/0089-line-and-dline-live.md), [0090](../../docs/decisions/0090-vacated-live.md), [0091](../../docs/decisions/0091-game-replay-ranges-live.md)). The pipelines gained parameters; their maths and saved histories are unchanged.
- **`context-live` is left out** ([0092](../../docs/decisions/0092-context-live-stays-out.md)). It says what each play should have produced given the calls made on it, which are known about 14 days after the game. There is nothing to write before kickoff.
- **A bug that only a live run would hit, fixed:** cut at week 2 or 3, vacated-live's walk made no forecasts at all, because no top player had yet missed a game and one part of it had no columns. The backtest walks whole seasons, so it never saw this.

**Tests**

| Test | Result |
|---|---|
| Same as the backtest (2024 week 10) | **line-play, dline-play and vacated-live: means exact** (15 forecasts; vacated also at weeks 2 and 3). **game-replay: the build's centres exactly;** its saved history differs by up to 1.1 points, the noise of its 1,000 random draws. Range widths are close, not exact (below) |
| Before kickoff | The ledger's guards are unchanged. New tests: the result of a game due can't change its own line or defensive-line forecast |
| Within the budget | A full run at week 13's Saturday wrote **all 90 models in 18.9 minutes**, none failed (the pull adds about a minute). The new jobs took 4 to 27 seconds each, under 2 GB each |
| Nothing missed silently | The runner is unchanged since the planted crash and hang above; not run again |
| Full pytest | 1063 passed |
| The replay | Weeks 1-13, none failed, **kept on this PC, not pushed** (the ledger runs this morning). 11 of 19 can be scored; **none is worse than its backtest. 5 are below the 90% interval, that is, better than usual** (below) |
| The scorecards | `pcf ledger score` has an outcome and a pinned backtest for all 19. 8 wait: the 5 pass and pressure forecasts need participation (published after the season), and 3 rest-of-season forecasts need the season to end |

**The replay's 11 scorable forecasts** (range score: the average miss of the range, lower is better)

| Forecast | 2026 replay | Backtest's 90% interval | In 80% range | Unit |
|---|---|---|---|---|
| vacated-live snap share | **3.52** | 3.67 to 3.90 (below) | 81% | points of share |
| vacated-live carry share | **1.046** | 1.054 to 1.166 (below) | 84% | points of share |
| vacated-live target share | 1.53 | 1.46 to 1.60 | 80% | points of share |
| line-play run blocking | **0.252** | 0.253 to 0.287 (below) | 85% | yards a carry |
| dline-play front run defense | **2.140** | 2.144 to 2.385 (below) | 80% | points of stuff rate |
| dline-play matchup stuffs | **2.10** | 2.13 to 2.36 (below) | 82% | points of stuff rate |
| dline-play matchup sacks | 1.12 | 0.98 to 1.15 | 79% | points of sack rate |
| game-replay home points | 2.20 | 2.17 to 2.50 | 88% | points |
| game-replay away points | 2.47 | 2.14 to 2.59 | 78% | points |
| game-replay margin | 3.06 | 2.97 to 3.58 | 83% | points |
| game-replay total | 3.51 | 3.11 to 3.61 | 79% | points |

**Why "better than usual" isn't read as a leak:** the interval draws weeks from all backtest seasons, so it doesn't allow for a whole season being easier. By single season the five have run: snap share 3.59 to 3.99, carry share 1.046 to 1.19, run blocking 0.250 to 0.289, front run defense 2.12 to 2.39, matchup stuffs 2.09 to 2.36. Four of the replay's scores fall inside those. Snap share is 2% better than its best season (2023). Coverage is normal for all five.

**For the CEO's eye**
- **Three backtests drew their ranges with something known only later** (means unaffected). line-play and dline-play used the game's actual number of dropbacks or carries; vacated-live used the whole season's typical week-to-week swing. A live run uses the team's last 8 games and last season's swing instead. Live ranges are 0.89 to 1.07 of the backtest's at the middle game, up to 0.66 or 1.44 for single players or games.
- **Some fits stop at 2024,** because a saved history they read does: the matchup pressure forecast, vacated-live's ranges and pair part, and game-replay's margin width.
- **No playoff rows** from any of the four, and none from vacated-live in week 1.

**The case against**
- 8 of the 19 can't be checked until after the season, and they include the whole of pass protection and pass rush. A broken pass forecast could be logged for months before anyone could tell.
- The live ranges aren't the ones that were backtested. The replay's coverage (78% to 88%) is the only evidence for them, and it covers 11 forecasts.
- game-replay's margin is Elo's with a width, so its record mostly repeats Elo's. The build called it a calibrated range, not an edge.
- The replay is hindsight in one way a live run isn't: it uses the QB who actually started.
- 19 more models mean 19 more things that can fail on a Tuesday; vacated-live and game-replay also fail if availability or Elo does.

**Suggested spot-check:** the Giants' backfield in week 13 (`vacated-live/carry_share`). Cam Skattebo is expected to miss, and Devin Singletary goes from 14% of carries to 56% (range 33% to 86%), against 22% for Tyrone Tracy Jr. Is a 41-point jump for one back football, or too much from a few shared games?

### Technical calls for the CEO to veto

7. A game not yet played takes its team's last-8 average dropbacks or carries for its range ([0089](../../docs/decisions/0089-line-and-dline-live.md)).
8. The matchup pressure forecast is fit on 2016-2024; only the main driver columns are published ([0089](../../docs/decisions/0089-line-and-dline-live.md)).
9. vacated-live's live season takes the last walked season's typical swing, and its pair part is 0 before anyone has missed a game ([0090](../../docs/decisions/0090-vacated-live.md)).
10. game-replay's points are computed exactly rather than drawn 1,000 times ([0091](../../docs/decisions/0091-game-replay-ranges-live.md)).
11. context-live stays out ([0092](../../docs/decisions/0092-context-live-stays-out.md)).

### Rows for the build chat to log

- **F610:** line-play, dline-play and vacated-live backtests set their ranges with information from after the game (the game's own volume; the whole season's swing). Means unaffected.
- **F611:** a backtest's 90% interval from resampled weeks is too narrow for season-to-season ease: vacated-live's snap share score has run 3.59 to 3.99 by season, against a 13-week interval of 3.67 to 3.90.
- **I630** (project; Claude): re-make the three experts' ranges with only what is known before kickoff, and re-check coverage. 80% that coverage moves by under 3 points (middle 1, 80% range 0 to 3). Needs a home or closes (W17).
- **I631** (project; Claude): draw the scorecard's interval by whole seasons as well as weeks, so "outside" means something. 70% that at least 3 of the 5 below-interval forecasts come inside. Needs a home or closes.

### Questions for the CEO

1. Merge step 4? The push changes what runs live, so Thursday's run would be the first with 90 models.
2. game-replay's margin mostly repeats Elo's record. Keep all four ranges, or drop the margin as you dropped environment's total?

### The CEO's answers on step 4 (2026-12-08)

- **Merged** (the CEO: "Merge step 4").
- **game-replay keeps all four ranges**, the margin included (the CEO: "Keep game-replay").
- **No spot-check** (the CEO: "No spot check").
- I630 and I631 are homed in live-experts' next round; F610 and F611 are logged.
