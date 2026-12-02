# line-play's build: odds written before any result

> Written 2026-11-30, late evening local, before the build's code ran a single test (the CEO's go, 2026-11-30: "Please run both line-plays and the player opportunity builds."). The brief's own odds B1-B10 (Claude, 2026-11-30) stand as written and are copied here unchanged; this page adds the bets the brief didn't price, and the backlog's. Ranges follow W19: a method on the same data gets a low end below zero; a new column of information gets a high end at least twice its middle. The 2025 vault stays closed.

**The setting:** the live rating reads play-by-play from 2006; participation's pressure over expected (the target, and rung 2's prior) exists 2016-2024; PFR's weekly stats 2018-2024. Pass-protection test seasons 2018-2024 (the walk needs two seasons of targets to fit on); the earlier-seasons check scores the sacks-and-hits rating on 2008-2015 against its own target (next game's sacks and QB hits over expected), since participation's pressure doesn't exist there. Run blocking: next game and rest of season on 2019-2024, next season on targets 2020-2024 (PFR starts in 2018).

## The brief's bets (copied unchanged)

| # | Bet | Odds | Size |
|---|---|---|---|
| B1 | The live pass rating (play-by-play and PFR) beats 19 copies on next game's poe | 85% | +4% of the league average's squared error (80% +1.5% to +8%) |
| B2 | The live stand-in agrees with participation's poe at r 0.7+ per team-season | 60% | r about 0.75 (80% 0.55 to 0.88) |
| B3 | Rung 2 (last season's prior) clears rung 1 on weeks 1-4 | 55% | +2% of weeks 1-4's error (80% −1% to +6%) |
| B4 | Rung 3 (the expected five's mean and snaps together) clears rung 2 | 30% | +0.3% (80% −0.3% to +1.0%) |
| B5 | The run rating beats its copies on next season's yards before contact | 70% | +15% of the league average's squared error (80% +4% to +30%) |
| B6 | The run rating beats its copies on next game | 35% | +0.2% (80% −0.2% to +0.8%) |
| B7 | The line's pass rating adds beside the QB's plain sack rate on next game's sacks | 60% | +0.6% (80% −0.2% to +1.5%) |
| B8 | The line's ratings count on the passing-yards board (next game) | 25% | +0.2% (80% −0.3% to +0.8%) |
| B9 | The line's ratings count on the rushing-yards board (next game) | 30% | +0.2% (80% −0.3% to +0.8%) |
| B10 | The live pass rating reverses on 2006-2015 (W14's block) | 10% | |

## The build's added bets

| # | Bet | Odds | Size (middle, 80% range) |
|---|---|---|---|
| B11 | PFR's weekly pressures clear sacks and QB hits alone (the CEO's "A, both"), next game's poe, test seasons | 35% | +0.3% of the sacks-and-hits rung's squared error (−0.3% to +1.0%) |
| B12 | The live stand-in (sacks and hits over expected) agrees with participation's poe at r 0.5+ per team-game | 45% | r about 0.48 (0.35 to 0.62) |
| B13 | The sacks-and-hits rung (rung 1) alone beats its 19 copies on next game's poe | 85% | +3.5% of the league average's error (+1.2% to +7%) |
| B14 | The pass rating beats its copies on rest of season's poe | 85% | +12% of the league average's error (+4% to +24%) |
| B15 | The pass rating beats its copies on next season's poe | 80% | +12% (+3% to +25%) |
| B16 | The run rating beats its copies on rest of season | 60% | +3% (+0.5% to +8%) |
| B17 | Rung 2's prior clears rung 1 over the whole season (all weeks), pass | 40% | +0.4% (−0.3% to +1.2%) |
| B18 | Some rung above 1 ships for pass protection (clears the one below it) | 45% | |
| B19 | The pulled constant fit with `stabilize` lands within a factor of 2 of the exploration's 400 dropbacks | 55% | |
| B20 | The pass rating's 80% ranges cover 75-85% of next games (test seasons) | 65% | coverage 80% (74% to 86%) |
| B21 | Rung 1 for runs (PFR's lagged yards before contact) beats the league average clearly on next game | 30% | +0.2% (−0.2% to +0.7%) |

## The backlog (written before its tests; numbers from this build's range I300-I339)

| Idea | Bet | Odds | Size (middle, 80% range) |
|---|---|---|---|
| I300 | The starting QB's own part of the pressure (last season's ridge value) adds beside the line's rating on next game's poe | 40% | +0.4% (−0.2% to +1.2%) |
| I301 | A decaying weight on the line's past games (half-life fit on earlier seasons) beats the fixed previous-8 window | 30% | +0.1% (−0.3% to +0.5%) |
| I99 (line part) | The build's outputs carry the line's pressure part for N8 to compose; no test of its own here | | |

## Added during the build (2026-11-30, after the misses table, before its test)

| Idea | Bet | Odds | Size (middle, 80% range) |
|---|---|---|---|
| I302 | A week-of-season term (weeks 1-4, 5-12, 13+) beside rung 1 clears on **2008-2015** (sacks and hits over expected, next game), seasons the misses table never saw. The misses table (2018-2024) showed +0.72 points in weeks 1-4 and −0.58 from week 13. | 45% | +0.2% (−0.1% to +0.6%) |

## The CEO's answers (2026-12-01): odds before the tests

The CEO asked for the line's pass rating with the starter's own part taken out, both ways, and for last season's ratings as priors that fade over the first weeks. Bets written before any of these ran (Claude, 2026-12-01, 08:05 local).

| # | Bet | Odds | Size (middle, 80% range) |
|---|---|---|---|
| C1 | On the line's own pressure (the starter's part out), the window's starters' part (`qb_w8`) beside the line's sacks-and-hits window beats the window alone, next game | 35% | +0.2% (−0.3% to +0.8%) |
| C2 | The QB-adjusted line rating beats 19 copies on the line's own pressure, next game | 85% | +2.5% of the league average's error (+0.7% to +4.5%) |
| C3 | The adjusted rating's correlation with the starter's part (`qb_pm`) is at most half the old rating's | 60% | |
| C4 | The fading prior (the QB-adjusted retrospective rating) beats the QB-adjusted rung 1, next game | 40% | +0.3% (−0.3% to +1.0%) |
| C5 | The fading pass prior doesn't lose (its interval isn't below 0) | 90% | |
| C6 | The fading run prior beats the constant run prior (rung 2), next game | 25% | +0.1% (−0.3% to +0.5%) |
| C7 | The fading run prior doesn't lose to the constant one | 85% | |
| C8 | The pass fade's half-life picked is 4 games or less in most test seasons | 55% | |
| C9 | The QB-adjusted between-seasons rating beats its copies on next season's line pressure | 70% | +10% (+3% to +20%) |
| S1 | Spot-check F306: with the exploration's pull (k = 100 carries) the run rating keeps under half its gain | 30% | |
| S2 | Spot-check F306: with PFR's yards before contact read a week later than their known-at, run rung 1 still clears the league average | 65% | +1.2% (−0.3% to +2.5%) |


## The CEO's answers after the merge (2026-12-01): odds before the run-prior fade

The CEO: "I think we can far away the run prior" (read by the build chat as "fade away"). Last season's run rating fades in both builds, with the half-life capped at 4 games so it's mostly gone by midseason. Bets written before it ran (Claude, 2026-12-01, 14:25 local):

| # | Bet | Odds | Size (middle, 80% range) |
|---|---|---|---|
| R1 | line-play: the capped run fade loses to the constant run prior, next game (`line_run_next_game`) | 75% | −0.4% (−0.8% to −0.1%) |
| R2 | line-play: it loses to the constant prior over the rest of the season | 85% | −1.5% (−3% to −0.3%) |
| R3 | line-play: the capped run fade still beats no prior, next game | 40% | +0.3% (−0.3% to +0.9%) |
| R4 | dline-play: the capped run fade loses to the constant prior on the front's own run rating, next game (`front_run_next_game`) | 70% | −0.25% (−0.5% to +0.05%) |
| R5 | dline-play: the same on the front's rest of season | 75% | −0.6% (−1.5% to 0%) |

Next season's forecasts don't read the in-season prior, so the fade can't move them: no bet.
