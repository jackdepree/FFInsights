# Results: Draft slot (`draft-slot`)

**Date:** 2026-12-13 · **Brief:** [BRIEF.md](BRIEF.md) · **Bets:** [BUILD_BETS.md](BUILD_BETS.md) (committed before any run) · **MLflow experiment:** `draft-slot`, run `0b4d92fc2cae489d9260494c2e330d9e` · **Full report:** [build/report.txt](build/report.txt), gains per season [build/gains_by_season.csv](build/gains_by_season.csv) · **Champion:** none registered; the champion changes only by a merge you approve

## In short

The causal gate failed, so the expert is the **rookie usage prior** (your fallback). A drafted player's pick, position and career year, on a curve that bends and grows by position, removes **39.9% of the squared error** of the position average on rookie usage (classes 2021-2024), and 39.9% on 2017-2020. It beats a plain log-pick line by 3.2% and all 19 shuffled-pick copies. Its 80% ranges hold 79% of the rookies who got on the field. One calibration bar is missed: the chance of getting any snap is off by 4.3 points (the bar is 3), because more drafted rookies play now than the training seasons showed.

**Against the frame** (the brief's "What we expect"):

- **The sunk-cost part is not visible and pick explains a lot:** as expected.
- **Position slopes added nothing once the curve could bend by year** (+0.01%, 90% -0.80 to +0.72). The first look found +2.1% on a log-pick line; the flexible curve with position growth soaks it up.
- **The pick's forecast doesn't help the rookie opportunity board beyond the pick itself** (below).

## The gate (I744)

Contract vacancy (the room left by incumbents whose deals ran out and who didn't re-sign) beside log pick and position, fit on classes 2014-2020, held out on 2021-2024 (1,037 rookies): **+0.44% of squared error (90% -0.08 to +0.98)**. It beats the best of 19 shuffled copies (+0.15%) but the interval includes zero, so by the rule **it fails**. By class: 2021 +0.61%, 2022 +0.14%, 2023 +1.17%, 2024 -0.10%. An empty room is worth +0.08 of a starter's usage from fully held to fully empty.

## The ladder

Squared error of relative usage removed (1.0 is a typical starter), career year 1, classes 2021-2024, each class forecast from earlier seasons only. Intervals resample players.

| Rung | Over the rung below | Over the position average | Takeaway carried up |
|---|---|---|---|
| 0: position x career-year mean | | | |
| 1: log pick, position, year | +37.93% (33.59 to 41.98) | +37.93% | the pick is the signal |
| 2: **flexible curve, growth, shrunk** (ships) | **+3.24% (1.05 to 5.39)** | **+39.94% (35.30 to 44.09)** | the curve bends; positions grow differently |
| 3: boosted trees | -0.08% (-1.47 to +1.42) | +39.89% | ties: a tie goes to the simpler rung |

Over the position average, later years: year 2 +30.6%, year 3 +27.1%, year 4 +27.6% (two test classes).

Rung 2's gain over the log-pick line is uneven by class (2021 +0.6%, 2022 +0.4%, 2023 +8.8%, 2024 +3.8%) but positive in every earlier class too (2.2% to 6.5%, pooled +4.8%, 2.7 to 6.9).

## Validation

| Check | Result |
|---|---|
| Beats the baseline and 19 shuffled-pick copies | yes: +39.9% against the copies' best +0.17% |
| Earlier seasons (2017-2020) | +39.9% over the average (35.5 to 43.9), +4.8% over log pick: **no reversal** |
| 80% ranges, rows with any usage | 79.3% (bar 75-85); 80.7% on 2017-2020; years 2-4: 76%, 79%, 75%; every position 74-90% |
| Ranges with the zeros in (reported, not judged) | 87.2% |
| Range score (average miss of the three quantiles) over the average | +25.7% (22.6 to 28.6) |
| Middle forecast's mean absolute error | 0.225 of a starter's usage, against 0.328 |
| Chance of any usage | **4.3 points off (bar 3): missed**; forecast 81.7%, actual 85.9%. 2.2 points on 2017-2020; years 2-4 3.3 to 4.8 |
| Leakage | each class reads only what was known at its draft; a test changes later seasons and the training rows stay identical; code scan clean |
| Vault | 2025 not read for any fit or score |

Judged the spike way (decision 0014): 14% of the 2021-2024 rookie rows are exactly 0, so the range is judged on rows above 0 and the chance of being above 0 separately.

## Downstream (the no-noise check)

Rookie opportunities per team game (RB, WR, TE), classes 2019-2024, 402 rookies, resampling team-seasons:

| Added | Beside | Gain | 2016-2018 |
|---|---|---|---|
| the prior | draft round (the brief's test) | +2.64% (-3.58 to +8.09) | +6.36% (+0.10 to +13.28) |
| the prior | log pick (the form player-opportunity will start from) | -1.14% (-3.06 to +0.91) | +0.05% |

**Neutral, so it passes** (not clearly worse). On skill players' opportunities, the pick itself already says what the prior says. The prior's use is the other positions, years 2-4, ranges, and snap share.

## Team intent (description only)

Per pick: how empty the room at his position was before the draft (contract vacancy), the team's rank for that room, and its z-score (`team_intent.parquet`, classes 2014-2024). Picks in rounds 1-3 went to rooms +0.16 sd emptier than average, all picks +0.11. The room's emptiness barely repeats season to season (r 0.20, 90% 0.14 to 0.27).

## Football sanity

- No forecast is out of range or out of order. In the 2024 class, no pick is forecast more than 0.02 above the pick before it at its position.
- **Top of the 2024 class** (forecast / actual relative usage): WR #4 ARI 1.10/1.24, WR #6 NYG 1.05/1.27, WR #9 CHI 1.00/1.32, a long snapper or kicker at #122 0.98/0.99, OL #5 LAC 0.94/1.10. **Bottom:** late quarterbacks and linebackers near 0.
- **A flag: specialists.** Kickers and punters taken late are forecast near a full season (0.82 at pick 240, where almost none are drafted), and the curve extrapolates to 1.2 at pick 1, where none are. Don't read the specialist curve away from rounds 4-7.
- Position means for the 2024 class are close to actual except tight ends (0.38 forecast, 0.50 actual, 12 players).
- Your review of the lists is still open (the CEO's spot-check).

## Hunch verdicts

The brief's hunches (H215-H221) were closed at the exploration; this build changes none. One note: H217's held reading (+2.1% on a log-pick line) does not survive the flexible curve (+0.01%). Whether to reread it is yours.

## Bets scored

| # | Bet | Odds | Result | Range |
|---|---|---|---|---|
| B1 | gate holds | 30% | failed: +0.44% | inside (-0.2 to +2) |
| B2 | linear beats the average | 99% | held: +37.9% | inside |
| B3 | structured beats linear | 75% | held: +3.24% | inside |
| B4 | trees beat structured | 12% | failed: -0.08% | inside |
| B5 | beats all 19 copies | 99% | held: +39.9 points over | inside |
| B6 | ranges 75-85% | 60% | held: 79.3% | inside |
| B7 | no reversal | 95% | held: +39.9% | inside |
| B8 | position slopes add | 65% | failed: +0.01% | inside (at the low end) |
| B9 | prior beside round helps the board | 75% | failed: +2.6%, interval includes 0 | inside |
| I531 | vacated opportunities beside capital count | 40% | failed: +0.70% (-0.90 to +2.24), copies' best +1.25% | inside |

All ten landed inside their 80% ranges (the ranges were probably wide).

## Findings

| # | Finding | Confidence | Applies to |
|---|---|---|---|
| F700 | Pick, position and career year remove 39.9% of the squared error of a position-by-year average of rookie usage (2021-2024; 39.9% on 2017-2020), and 31%, 27% and 28% in years 2-4 | strong | every drafted player, 2014-2024 |
| F701 | The pick curve bends and positions grow differently: a flexible curve beats log pick by 3.2% (4.8% earlier); trees add nothing over it | strong | same |
| F702 | Contract vacancy known before the draft adds +0.44% (-0.08 to +0.98) beside pick and position: not clearly anything | suggestive (no effect) | rookies 2021-2024 |
| F703 | Position x pick slopes add nothing once the curve bends by career year and positions grow (+0.01%); the spot-check found the bend alone takes it ([SPOT_CHECK.md](SPOT_CHECK.md)) | strong | same |
| F704 | Beside log pick, the prior adds nothing to rookies' opportunities per game (RB, WR, TE: -1.1%, -3.1 to +0.9) | strong | RB, WR, TE rookies |
| F705 | The share of drafted rookies who get any snap rose: 81% (2017-2020) to 86% (2021-2024) | suggestive | all positions |
| F706 | A team playing its rookies more than the prior says doesn't repeat class to class (r 0.07, -0.03 to 0.15) or between halves of a class (0.05): it isn't the team's trait | strong | teams 2014-2024 |

## Where it misses

Not a player-game model, so the miss lenses don't apply. By group (year 1, 2021-2024), ranges hold least for linemen and defensive backs (74%); the chance of any snap is under-forecast for every class since 2021.

## The case against

- **Most of the gain is the pick, which everyone knows.** Like F533, +39.9% says next season's forecasts need this input, not that PCF has an edge. It was not compared with ADP or ECR.
- **The room is measured by contracts only.** Year signed is all the source gives, so a re-signing after the draft counts as before it (leans toward finding an effect, and it found none). Cuts and trades are not seen.
- **Usage counts injuries and cuts as unused** and the benchmarks come from drafted starters only.
- **The one missed bar** (the chance of any snap) comes from a drift the model cannot see; the ranges inherit it slightly.
- **Rung 2 over log pick is carried by 2023** on the test classes. It holds on the earlier classes.
- **Choices made after looking:** none of the model's settings were changed after its test results. One output fix (the spike mean on rows with no usage) changed no score.

## Pitfalls

- History rows carry forecasts for seasons 2025-2027 (no outcomes). A script under `seal()` must filter `season <= 2024` in the read itself.
- The contract table's `known_at` is approximate (year signed, dated like the draft). Don't use it in-season.

## Not looked at

- Depth-chart outcomes before 2013; the 2025 vault (never opened); ADP or ECR comparisons; undrafted players.
- Live forecasts cover the **2026 draft class only**. The 2025 class's years 2-4 would need reading the 2025 draft rows, which I left sealed.
- I205 (draft round in aging's life table) and I738 (guaranteed money) weren't run: each needs another pipeline; both keep their homes.

## Could be improved

- Weight recent classes when setting the chance of any snap (I760).
- Give specialists their own curve, or none.

## Don't redo

- A room or vacancy input beside the pick (the second look and I744).
- Position x pick slopes on a flexible curve.
- Trees on pick, round, position and year.

## Interface card

| | |
|---|---|
| **Inputs** | `draft_pick.pick`, `contract.signed`, `player_game` (roster, snaps, stats) |
| **Outputs** | `outputs/draft-slot/<run_id>/`: `history.parquet` (classes 2014-2024, career years the training held), `live.parquet` (class 2026, years 1-4), `team_intent.parquet`. Quantities `draft_slot_rel_usage` and `draft_slot_usage` (snap share) with mean, q10, q50, q90 and the spike parts |
| **Level of detail** | drafted player x career year |
| **Interval** | yearly, after the draft |
| **Cadence** | offseason_events |
| **Known at** | the day after the draft |
| **How to use it** | a rookie and early-career snap prior with ranges. For RB, WR and TE opportunities, the pick alone is as good |
| **Feeds** | `player-opportunity`'s rookie rows, `prospects`, `dynasty-values`, the offseason board |

## The CEO's answers (2026-12-13)

1. **Ship it, flagged:** "1; ship it flagged". The prior ships with the calibration miss for the chance of any snap (4.3 points against a bar of 3) flagged in the registry and here; I760 tests the fix.
2. **The vault stays closed:** "2; keep the vault closed". No 2025 class forecasts until the vault opens.
3. **H217 is held in part** ("belt in part" [held in part]), and the CEO's spot-check is H217: [SPOT_CHECK.md](SPOT_CHECK.md). One bent curve takes the slope effect; the CEO's round-1 receivers hold in the rows.
4. **No vetoes** on decision 0096's calls: "5; no vetoes from me".

## Open questions for the CEO (as asked at the build)

1. **Ship it as the prior?** It passed the brief's success tests and missed the general calibration bar for the chance of any snap (4.3 against 3). My lean: ship, with that flagged.
2. **The 2025 class:** its year 2-4 forecasts need the 2025 draft rows read. Do you want that, or does the vault stay whole until February?
3. **H217:** the position-slope effect you hunched vanishes on the flexible curve. Leave the verdict as recorded?
4. **The names:** which of the top 20 and bottom 20 look wrong to you?
