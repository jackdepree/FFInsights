# Results: Expectation audit (`expectation-audit`)

**Date:** 2026-12-17 · **Brief:** [BRIEF.md](BRIEF.md) · **Odds and pass rules:** [build/BUILD_BETS.md](build/BUILD_BETS.md), committed before any run · **Decision:** [0101](../../docs/decisions/0101-expectation-audit.md) · **Champion:** none (an audit; no model of its own)

**One rule written before the runs fired on td-expert; the CEO approved the exception** (2026-12-17: "Keep the swap"). See below.

## In short
PCF's own expected yards after the catch (walk-forward, so it never sees the season it scores) replaces nflverse's in opportunity-quality and qb-talent, and our expected pass chance replaces nflverse's `xpass` everywhere. Almost nothing downstream moves. Expected points, win chance and completion chance stay nflverse's. Live-now is dropped.

**Against the frame** ("an audit of a company's books: most accounts fine, a few known restatements, the swap barely moves rankings"):
- **Matched:** the swaps barely move rankings; our own expectations needed no work.
- **Went against it:** stabilization's next-season yards-after-catch forecast got clearly worse on our expectation (only in target seasons to 2019), so it keeps nflverse's. Its team pass-rate-over-expected now ships a next-season forecast where it shipped the average. Live-now keeps far less than the two thirds lost that we expected: nearly all of the calls' gain is lost.

## The approved exception (td-expert)
The rule said a swap ships unless a consumer is **clearly worse**. Three of td-expert's rest-of-season forecasts are clearly worse on the new pass-rate column, by 0.01% to 0.04% of their loss (the other four tie; mean forecasts move about 0.1% to 0.3%).
- **Decided:** keep the swap. The CEO, 2026-12-17: "Keep the swap". No second, nflverse pass column for td-expert.
- **The case as it was put:** the brief ordered the swap, the column is shared with schemes-v2, and the old side had a small look-ahead (nflverse's `xpass` saw the seasons it was scored on), so losing that edge is expected. That last argument came after the result.

## Checks
| Check | Result |
|---|---|
| Consumers no clearly worse | **fails** for td-expert's three rest-of-season variants (above) and stabilization's YAC over expected (reverted); passes elsewhere |
| Leakage | the rebuilt expectations fit earlier seasons only; scripts run sealed to 2024 |
| Vault | not opened |
| Tests | 1110 passed before the last script fixes (scripts only, no package code since) |
| CEO spot-check | a new pick proposed in [SPOT_CHECK.md](SPOT_CHECK.md) (the evidence behind H260's verdict), done 2026-12-22: the CEO meant "the stats that repeat and describe real traits", so H260 was reopened on that reading, tested in N27 and closed "couldn't see it" |

## What changed, consumer by consumer
| Consumer | Swap | Result |
|---|---|---|
| opportunity-quality (`eff_trees`) | xYAC | range score 0.8067 to 0.8071 (-0.05%, 90% -0.14 to +0.04): a tie; the range holds 86% of games, as before |
| qb-talent | xYAC | next season tie (rung 2 +0.6%, 90% -1.3 to +2.4); in season identical; rung 1 still ships |
| schemes-v2 pass rate over expected | `pcf_xpass` | beats the team's own season so far by 10.1% and 11.5% (10.0% and 11.3% before); 80% ranges hold 79.5%; next game's raw pass rate: tie, slightly better |
| td-expert | `pcf_xpass` | four variants tie; three rest-of-season variants -0.01% to -0.04% (above) |
| stabilization YAC over expected | xYAC | **reverted**: next season's raw yards after the catch, correlation 0.173 to 0.160 (90% of the change -0.026 to -0.002) |
| stabilization team pass rate over expected | `pcf_xpass` | in season tie; next season now ships "pull" (+22% over the team's own average, 90% +14 to +29) |
| qb-talent, stabilization | our completion chance (test only) | none clearly better; stabilization's next-season target depth clearly worse (-1.6%). nflverse's stays |
| team-efficiency | our expected points (test only) | none clearly better on both the old and new measure; the offense's rest-of-season forecast is clearly worse (-0.8% and -0.4%). nflverse's stays ([build/ep_compare.txt](build/ep_compare.txt)) |
| tendencies' neutral flag | our win chance (test only) | 3.0% to 4.3% of plays flip; team-season neutral pass rates correlate 0.993 (gap 0.5 points, teams differ by 4.9). nflverse's stays |

## Hunch verdicts
| # | Hunch | Verdict | Evidence |
|---|---|---|---|
| H260 | Expectations with R² 0.20 to 0.80 matter most (CEO 25%) | **failed on helping a forecast** (closed 2026-12-17, W39); **reopened 2026-12-22** on the CEO's meaning, stats that repeat, and closed the same day: **couldn't see it** (N27, F980) | over-expected measures that pay on the yardstick: play level 0 of 3 in the band, 3 of 15 outside; game sums 4 of 15 in, 1 of 3 outside. The ones that pay at both levels are the QB's dropback yards, success and first downs (+0.6% to +1.0%), whatever their R². Real? no. Pays? no |
| H261 | Conditionals rescue too-random outcomes (CEO 35%) | failed (proposed by the exploration) | unchanged by the build |

## Findings
| # | Finding | Confidence |
|---|---|---|
| F850 | **Each team's last known call rates can't stand in for this play's calls:** of the calls' gain over the situation they keep 22% on time to throw and nothing on throw depth, pressure, completion or sack, no better than next-day fields alone | strong |
| F851 | **Recentring nflverse's `xpass` beats `pcf_xpass` play by play (-1.3% log loss) but forecasts next game's pass rate worse (+1.0% squared error)** | strong |
| F852 | **Walk-forward expected yards after the catch changes almost nothing downstream;** the one loss is stabilization's next-season forecast, only where nflverse's model had seen the target season | suggestive |
| F853 | **Yards after the catch given where it was caught adds +0.03% beside the before-the-snap expectation** (game sums; up in 5 of 6 seasons). The run's gap and the throw's depth add nothing clear | suggestive |
| F854 | **The over-expected measures that pay are the QB's dropback yards, success and first downs, and 2020 carries much of it** (play level: up in 4 of 6 seasons; +3% to +4% in 2020, negative in 2024) | suggestive |
| F855 | **Pass rate over expected forecasts as well or better over our pass chance than over nflverse's** | strong |
| F856 | **Refitting win chance walk-forward barely moves who counts as neutral** | strong |
| F857 | **Our walk-forward completion chance is no better than nflverse's for any consumer** | suggestive |
| F858 | **Our walk-forward expected points don't help team-efficiency:** its own measure (the EPA it forecasts) changes with the swap, and against either version no forecast is clearly better | suggestive |

## The ladder
No new model climbs one: each swap is read against the old column, and the tie rule (keep nflverse's for EP, WP, CP) named the simpler side before the runs.

## Gains per season (W13)
Step 4's inputs: [build/gains_by_season.csv](build/gains_by_season.csv). F854's three dropback measures are **flagged small**: carried by 2020.

## The case against
- **The leak argument was never the test.** "No consumer moved" can mean the leak is too small to matter, or that our checks are too blunt to see it. opportunity-quality's and qb-talent's ties have wide intervals for qb-talent (±2% on 439 rows).
- **stabilization's exception rests on one split** (the CEO decided it, 2026-12-17: "Keep nflverse's"; the leak argument stands). The gap sits in target seasons to 2019 and vanishes from 2020, which is what a leak looks like, and also what a few odd seasons look like. I kept nflverse's by the rule; the leak argument says ship ours.
- **H260 was tested on one set of expectations** (situation plus next-day fields, trees). Richer expectations would move the R² values, and which measures sit in the band.
- **The dropback measures could be a 2020 story** (no crowds, odd passing year).
- **td-expert's "clearly worse" is real in the arithmetic.** It is tiny, but it was my own rule.

## Pitfalls
- Plays without a down (kickoffs, extra points) get nonsense from a model fit on downs: the first expected-points correction averaged -0.39 points a play before this was caught.
- The stored `team_game.tendencies` and `team_game.efficiency` (November) are older than nflverse's last revision of its EPA. A rebuild moves `pass_gain`, `shotgun_gain` and efficiency by itself, so both sides of the expected-points test were rebuilt from today's data.
- `pcf.data.tables` exports a function called `build` that hides the module of that name.

## Not looked at
- Whether the step-4 over-expected measures repeat season to season in this form: the build scored only what they pay, so no new rows in CONSISTENCY.md.
- voe still reads nflverse's xYAC and completion chance (I879).
- `player_style/expected.py` repeats part of the new expectation code (decision 0101).
- The brief's gap map (blitz chance, targets per route): not in the build's five steps.
- Shuffled-copy checks were not rerun for the swapped consumers: their forecasts barely move.

**Backlog run:** I873, I877, I878. **Fitting but not run:** I381 and I384 (homed in N21), I443 (the simulator's), I612 (a network method, homed), I264 (kicker-dst's).

## New ideas (night batch EA1)
| # | Idea | Odds and size |
|---|---|---|
| I879 | voe reads walk-forward xYAC and completion chance | 10% clearly better; 0% (80% -0.2% to +0.2%); the point is consistency |
| I880 | A team's next-season pass-rate-over-expected forecast (now shipping) adds to its pass yards in weeks 1-4 | 20%; +0.1% (80% -0.2% to +0.6%) |
| I881 | QB dropback success over expected still pays with 2020 left out | 40%; +0.4% (80% -0.2% to +1.0%) |

## Odds scored
| Bet | Odds | Result |
|---|---|---|
| S1a opportunity range score moves under 0.1% | 90% | held |
| S1b qb-talent rung 2 moves under 0.1% | 80% | **failed** (+0.6%, a tie) |
| S1c stabilization YAC verdict unchanged | 75% | held |
| S1d no consumer clearly worse (xYAC) | 90% | **failed** (stabilization) |
| S2a schemes-v2 passes, common target moves under 0.5% | 80% | held (0.2%) |
| S2b td-expert moves under 0.1% | 90% | held (0.04% at most) |
| S2c team pass rate verdicts unchanged | 85% | **failed** |
| S3a walk-forward EP clearly better | 10% | failed, as expected |
| S3b walk-forward CP clearly better | 10% | failed, as expected |
| S3c under 3% of neutral flags flip | 65% | **failed** (3.7%) |
| S4a H260 at the play level | 25% | failed |
| S4b H260 on game sums | 20% | failed |
| I873 | 35%, +0.2% | held, +0.03% |
| I877 | 35%, 15 points kept | failed |
| I878 | 55% | failed |

## Technical calls (for veto at merge)
All in [decision 0101](../../docs/decisions/0101-expectation-audit.md), and keeping the swap for td-expert above (approved by the CEO, 2026-12-17).

## Interface card
| | |
|---|---|
| **Inputs** | play-by-play; no model outputs |
| **Outputs** | `play.xyac` (`pcf_xyac`: expected yards after a catch, per completion); `team_game.tendencies` now over `pcf_xpass` |
| **Level of detail** | play |
| **Interval** | 2007 on |
| **Cadence** | in_season |
| **Known at** | with the play-by-play, the day after a game |
| **How to use it** | subtract from yards after the catch; fit on earlier seasons only |
| **Feeds** | opportunity-quality, qb-talent; pass rate over expected feeds schemes-v2, td-expert, stabilization |

**After the merge:** rebuild `play.xyac`, `team_game.tendencies` and `player_game.opportunity` (with `play.xfp`) in the main data folder. Saved histories of the consumers above are from the old columns until rerun.

**Champions:** no `champion` field changes.

## Questions for the CEO (all closed, 2026-12-17)
1. ~~td-expert: keep the swap (what's built), or apply the rule strictly?~~ **Answered 2026-12-17:** "Keep the swap".
2. ~~stabilization: keep nflverse's yards-after-catch expectation (the rule), or ship ours on the leak argument?~~ **Answered 2026-12-17:** "Keep nflverse's". The leak argument stays in "The case against".
3. ~~Live-now is dropped by the rule you agreed. Is there a football reason to build it anyway?~~ **Answered 2026-12-17:** "No, leave it dropped".
4. ~~For H260's sake: when you say an expectation "matters", do you mean its over-expected number helps a forecast (what I tested), or something else, such as telling a story about a player?~~ **Closed with H260, 2026-12-17:** put to the CEO explicitly; the reply raised no objection, so H260 closed as failed (W39). No separate definition of "matters" was recorded.
