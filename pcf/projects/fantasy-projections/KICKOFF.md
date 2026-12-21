# Kickoff: fantasy projections v1 (`fantasy-projections`)

> Strategy chat, 2026-12-21. The CEO: "Merge retro 13 and kick off fantasy-projections v1". This was chosen over `prospects` after the CEO asked when to build the public and production products. The roadmap's checkpoint at the 2027 draft is "a first end-to-end product (weekly fantasy projections with uncertainty) working on historical data."

**The question:** for every QB, RB, WR and TE in next week's games, what fantasy points will he score, with a floor and a ceiling, in any scoring format (PPR, half, standard, custom)? And how far are those points from ECR?

**Why v1 skips the registry's dependencies.** The registry lists `outcome-distributions`, `prospects`, `crowd` and `kicker-dst` as inputs, and none of them is built. v1 is deliberately thin. It uses only what is done, and each missing piece stays a named gap. Its other job is to show which experts move the final number (experts are feature makers).

## The usual way

The industry's projections (FantasyPros' sources, ESPN and the sites behind ECR) build a **stat line**, then score it.
1. **Team volume:** plays, then the pass/run split.
2. **Player shares:** targets and carries.
3. **Efficiency:** yards per target and per carry, catch rate.
4. **Touchdowns:** from red-zone shares or from yards.
5. **Score the line** with the league's rules.
- **Ranges** are usually a floor and a ceiling from each player's historical spread, often by position and tier.
- **Consensus** (ECR) averages many experts' *ranks*, and it is hard to beat: F9 shows ECR beats every box-score baseline PCF can build (range score 1.382 against the lasso's 1.446, 2022-2024).

**PCF's version** of the stat line, from built experts:

| Line | Source (done) |
|---|---|
| Targets, carries next game | `player-opportunity` (snaps × share per snap × team volume) |
| Who plays | `availability`, `participation` |
| Yards (pass, rush, receiving) | `crude-forecaster`'s lasso, or opportunity × an efficiency rate |
| Touchdowns (scored, thrown) | `td-expert` |
| Receptions | targets × catch rate (`skill-over-expected`, F14) |
| Interceptions, fumbles, 2-pt | **gap**: season rates, shrunk |
| Ranges | **gap** (`outcome-distributions` is unbuilt): walk-forward residual quantiles by position and tier, as the baselines did (79-81% held, F12) |

## Two analogies

1. **Insurance pricing: frequency × severity.**
   - Actuaries don't model the total claim cost directly. They model how many claims (frequency) and how big each one is (severity) separately, then multiply.
   - The two parts have different stability: frequency is steady, severity is noisy.
   - In football, opportunity is frequency and efficiency is severity. F1 and F36 say the share is the player's and steady, while efficiency is noisy.
   - **It predicts** that composing parts beats a direct points model mainly for players whose volume changed: a new team, a new role, an injury ahead of them.
2. **Weather forecasting: model output statistics.**
   - Physics models give raw forecasts that are biased and too sure of themselves. Forecasters fit a thin regression of the observations on the raw outputs, which corrects the bias and sets the spread.
   - In football, the composed stat line is the raw model, and a small calibration layer on its walk-forward misses fixes the bias and the ranges.
   - **It predicts** that the layer's gain is mostly in the ranges and the extremes (the high-volume players), not the middle.

## The data menu (W30)

| Data | Years | Known at | Note |
|---|---|---|---|
| Each expert's walk-forward forecasts (player-opportunity, crude-forecaster, td-expert, availability) | 2016-2024 (+2025 vault) | the Saturday run | the stat line's parts |
| nflverse weekly player stats | 1999- | after the game | actual fantasy points, any format |
| FantasyPros ECR (weekly, rank-to-points curve) | 2021-; Saturday snapshots 2022-2024 | Saturday | the bar (`baselines/ecr`) |
| Baselines: last 4 games, season so far, last season, lasso | 2016- | Saturday | VALIDATION section 6 |
| Collected prop lines (The Odds API) | 2026 season only | as collected | a live check later, not v1's yardstick |

- **Data wall (W26):** everything is observable. Fantasy points are counted from box scores.
- **Not on the menu:** kickers and DST (`kicker-dst` unbuilt; v1 leaves them out), and rookies' first game beyond what player-opportunity already gives from draft-slot.

## Technical calls (Claude's; the CEO can veto any)

1. **Positions:** QB, RB, WR and TE. Next game first; rest of season is v2.
2. **ECR is not an input** in v1. The bar is then to **match** ECR: the 90% interval of the range-score gap includes zero or is better (VALIDATION section 6). Feeding ECR in would make the bar "beat it", and v1 would learn nothing about our own parts.
3. **Scoring:** the stat line is stored and scored at read time, so every format comes from one forecast. The yardstick is half-PPR, with PPR and standard reported.
4. **Ranges:** walk-forward residual quantiles (q10, q50, q90) by position and volume tier.
5. **The yardstick:** the range score on Saturday-run rows, 2022-2024 (ECR's rows), with 2025 as the vault, opened once. All four box-score baselines are reported too.
6. **Ladder:**
   - R0, ECR-free baselines (the lasso);
   - R1, the composed stat line;
   - R2, R1 plus the calibration layer (analogy 2);
   - R3, a direct lasso on the experts' outputs, to test whether composing beats it (analogy 1).

## Claude's odds

Written after the CEO's hunches, beside each one, so they don't anchor them (the charter: the usual way, analogies and data first, no recommendation yet). They're written before any test runs.

## Next

The CEO's hunches, with confidence only and no size. Then the exploration, run by a Sonnet session, which tests the hunches and the odds above on 2022-2024 and ends in go or no-go.
