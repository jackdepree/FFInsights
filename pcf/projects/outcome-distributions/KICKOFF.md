# Kickoff: outcome distributions (`outcome-distributions`)

**Date:** 2026-12-21 · **Picked by the CEO** (2026-12-21: "let us do outcome-distributions next"; retro 13's pitch M) · **Registry:** `idea` · **Layer:** 2 (a composite) · **Cadence:** in_season

## The question

For every player and stat that PCF forecasts next week, what is the **whole range of outcomes**, not just the middle: the floor, the ceiling, the chance of a dud and the chance of a boom? And do those ranges **hold**: do 80% ranges catch 80% of outcomes, for every kind of player and week? Today every expert makes its own ranges, mostly from its own past misses. Retro 13's P40 says Claude's ranges and the betting board's run narrow, and fantasy-projections v1 skipped this expert as a dependency.

## The usual way

Professionals get distributions three ways:
- **Monte Carlo simulation** of the game, by play or by drive: draw the team's plays, each player's share and each play's result many times, and read the spread of totals. This gives teammate correlations for free (a QB and his WR1 boom together).
- **Distributional regression:** fit the quantiles or a parametric shape (normal, gamma, negative binomial for counts, zero-inflated for players who may not get the ball) directly on past outcomes, with inputs for the player and the game. NGBoost and quantile forests are the machine-learning versions.
- **Reading the market:** prop lines give the median, and their prices (where we have them) give the spread. DFS sites publish floor and ceiling percentiles.

Ranges are judged by **calibration** (does the 80% range catch 80%, in every slice) and by **sharpness** (narrower is better once calibrated). The range score does both at once.

## Two analogies

1. **Weather ensembles.** A forecast office runs its model 50 times from slightly different starting points and reads the spread. A raw ensemble is too confident, so they calibrate it on past misses (the rank histogram: did the truth land in the middle of the ensemble as often as it should?). An ensemble also shows *which* days are uncertain, not only how uncertain the average day is.
2. **Portfolio risk.** Each player is an asset. A risk desk models each asset's volatility (which clusters: a wild week is followed by wild weeks), the fat tails (rare big days carry the totals), and the correlation between assets (teammates move together, opponents against). Value-at-risk is a floor; the expected shortfall below it is how bad a dud is.

## The data menu (W30)

Plain facts, no ideas.

| Source | What it has | Years | Level | Known before kickoff? |
|---|---|---|---|---|
| **The experts' walk-forward histories** (`history_runs` in the registry) | Each built expert's forecast for every past row, made from earlier data only; many already carry q10, q50, q90 (crude-forecaster, player-opportunity, td-expert, availability, war, stabilization's rates) | 2016-2024 (2019-2024 for some); 2025 vault closed | player-game, team-game, player-season | yes, by construction |
| **fantasy-projections' ranges** (exploration) | Walk-forward residual quantiles by position and volume tier; 80% coverage 82% | 2022-2024 | player-game | yes |
| **nflverse weekly stats** (`player_stats`) | Every player's actual stat line: passing, rushing, receiving, TDs, fumbles, 2-pt, fantasy points | 1999-2024 (2025 vault) | player-game | no (outcomes) |
| **Play-by-play** | Every play's yards, EPA, success, touchdown, players involved | 1999-2024 | play | no (outcomes); summaries of past plays yes |
| **Participation and snaps** | Who was on the field; snap shares | snaps 2012 on; on-field 2016 on | player-game, play | past weeks yes |
| **Injury reports and availability** | Status, practice, the health-state chain (F72) | 2009 on | player-week | yes (Friday) |
| **ECR** | Rank, best, worst and the experts' spread (`ecr_sd`) | weekly 2021 on; Saturday 2022-2024 | player-week | yes |
| **Game lines** (ESPN, nflverse) | Open and closing spread and total | nflverse 1999 on; ESPN open/close 2022 on | game | the opener yes; the close at kickoff |
| **Player props** (ESPN, The Odds API) | Open and current prop lines; ESPN has **no prices**, The Odds API has prices (FanDuel, anytime TD) | ESPN 2022 on (deep from 2024); The Odds API from 2026-10-28 | player-game | yes |
| **Findings on spread** | Poisson works for 1+ TDs, not 2+ (F67); rest-of-season TDs wider than Poisson (F70); rate ranges hold once scaled on earlier misses (F117, F127) | | | |

**What free data can't see:** the price on most props before 2026-10-28, so a market *distribution* (not just a median) exists only for this season; teammate correlations from the market (no same-game-parlay prices); practice reports' detail beyond the status; anything inside the game as it happens (live prediction is a non-goal).

**Depends on, unbuilt:** `game-simulator` (the registry lists it as a dependency). A v1 can skip it, as fantasy-projections v1 skipped this expert, or be the first piece of it.

## Ids

New ids for this project start at **H277** and **I1014** (above `pcf/fantasy-projections`' H276 and I1013, W36).

## Next

The CEO's hunches, with confidence only. Claude's odds, the "What we expect" frame and the technical calls come after them, so they don't anchor the hunches.
