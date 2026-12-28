# Results: Outcome distributions v1 (`outcome-distributions`)

**Date:** 2026-12-27 · **Brief:** [BRIEF.md](BRIEF.md) · **Bets:** [BUILD_BETS.md](BUILD_BETS.md) ·
**Calls:** [decision 0128](../../docs/decisions/0128-outcome-distributions-v1.md) · **Status:**
validating (2025 unopened)

## In short
Bench players now get much better floors and ceilings: below the top 30 at each position, the range
score is 2.6-3.6% better than before, and the top 30 are unchanged. On 2014-2021 real DraftKings
salaries, stacking a quarterback with his own receiver reached the week's top-1% score 35% more often
than the same lineup with a look-alike receiver from another game, in every season, at the same mean
points. So the stacking tool ships.

**Against the frame:**
- The stacking edge is +35% (two receivers +64%), below the exploration's +43%, as expected.
- All-in ranges passed their rule (+4.1%) and are still not the default: against smooth ranges, which
  the rule didn't name, they lose by 3.7% on 2020-2021.
- H286 (cheap tight end) leans the other way, and the test can't settle it.
- FanDuel's price added far more than expected (+1.06% of squared error), and added nothing beside our
  own projection.

**Scorecard:** none (a function on saved forecasts; no MLflow run) · **Vault:** not opened ·
**Versions tried:** range shapes: tiers, smooth, split, all-in; one build

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Beats baselines | Against tier ranges below the top 30: +2.61% (2020-21), +3.61% (2022-24); top 30 tie |
| Calibration and coverage | The 80% range holds 81.2% of 20,304 scoring rows, 2020-2024 (80-83% by position, tier and season) |
| Leakage | A later week's result changes no earlier range (tests); every base forecast is dated before its game. The harness's stacked checks weren't run: this is a function, not a model |
| Football sanity (CEO review) | Not yet |
| CEO spot-check | Not yet |

**Changed from the exploration's numbers.** The ranges now sit on `fantasy-projections`' final
`lasso` and `ecr_blend`, not the exploration's R1. The gain below the top 30 grew (smooth over tiers
was +1.68% then, +2.6 to +3.6% now). `lasso` starts at week 2 of 2020 and `ecr_blend` at 2021, so
`ecr_blend` has no 2020. R1 rerun beside them gives +2.50% and +3.08%.

## The tests

Range score (mean pinball of q10, q50, q90), 90% intervals resampling weeks; + is better. Full lines:
[`build/results/`](build/results/).

| Row | Result | Verdict | Real? / Pays? | Odds → actual |
|---|---|---|---|---|
| Ranges below the top 30 | lasso +2.61% (2.15 to 3.05) on 2020-21, +3.61% on 2022-24; ecr_blend +2.93%, +3.59% | **Passed** | yes / yes | 80%, +2% → +2.6 to +3.6% |
| **I1031** split beats smooth everywhere | lasso +0.12% (-0.01 to 0.25) on 2020-21, -0.07% on 2022-24; ecr_blend -0.20%, -0.03% | **Tie: smooth ships** | unclear (the planted check barely sees 0.3) | 65%, +0.3% → -0.2 to +0.1% |
| **I1029** all-in ranges | +4.09% (3.60 to 4.57) over tier ranges on every listed player, holds 80-81% | **Passed its rule; not the default** | yes against tiers / no against smooth | 75%, +9% → +4.1% |
| **I1032** tie opponents at the ceiling | q90 score: -0.17% (-1.01 to 0.69) on 2020-21, +1.25% on 2022-24 | **Unclear**, not shipped | test can't see it on 2020-21 | 30% → rule not met |
| QB-and-receivers totals | tied holds 75-80%, independent 70-74%; +0.7 to +0.9% range score | **Passed** | yes / yes | |
| I1017 recheck, QB touchdown share | -0.10% (2020-21), +0.03% (2022-24) | **Not used** | unclear | |
| I1018 recheck, fitted far tail | +0.54% (0.26 to 0.84) on 2020-21, +0.02% on 2022-24 | **Ships, small** | yes, weaker since 2022 | |
| **Stacking, matched swap** | top-1% rate 1.22% vs 0.91% (+35%, 31 to 39); QB + 2: +64% (52 to 76); 8 of 8 seasons; mean points +0.08 | **Passed: the tool ships** | yes / in random lineups | stack sees +9% or more |
| **H286** cheap vs expensive TE | -13% (-33 to +7), top-1% rate | **Unclear** | the test can't see 20% | -3% → -13% |
| **H287** hot, underpriced QB vs bad defense | +1.85 points over salary (0.27 to 3.45), 59 QB-weeks; -1.87 beside our projection | **Passed its rule** | yes against salary / no beside our projection | +1.0 → +1.85 |
| **I1061** each part of H287 alone | hot -0.18%, soft +0.12% (-0.04 to 0.29), salary lag -0.01% | **None clears** | unclear | 45% → no |
| **I1078** FanDuel beside DraftKings | +1.06% of squared error (0.81 to 1.34); beside our projection +0.10% (-0.18 to 0.36) | **Passed** | yes / no beside our projection | 45%, +0.3% → +1.06% |
| Salary model (the CEO's lasso) | 2021 dollar misses $381 vs the curve's $419: 8.9% less (5.8 to 12.0) | **Passed** | yes | 85%, 20% → 9% |

**Gains per season** (lasso, % of range score):

| | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Below the top 30, smooth over tiers | +1.78 | +3.21 | +3.52 | +3.26 | +4.12 |
| All-in over tiers, every listed player | +2.15 | +3.72 | +3.47 | +4.83 | +6.05 |
| Fitted tail over counted | +0.80 | +0.32 | tie | tie | tie |

**Stacks per season**, top-1% rate over the matched swap: 2014 +42%, 2015 +36%, 2016 +33%, 2017 +37%,
2018 +22%, 2019 +46%, 2020 +33%, 2021 +33%. **H286:** -36, -35, -22, -25, -28, -5, +1, +51%.
**H287** (points): +5.9, +4.9, -0.5, -0.5, +2.6, +7.2, +0.7, -5.4 (5 to 11 QB-weeks a season).

## Review checks (build chat, 2026-12-28)
- **Good lineups, not only random ones.** The 500 best-projected stacked lineups a week, 131 weeks: top-1% rate 2.30%, against 1.84% for their matched swaps (+25%, 17 to 31) and 1.96% for the best unstacked lineups (+17%, 9 to 25), with the same average points. Smaller than the +35% on random lineups, but it holds. Run after the build's score, so it changes no verdict.
- **Leakage:** scrambling every outcome from 2023 week 10 on moved earlier ranges by 0.0.
- The range, stack, value and touchdown tests reran the same, and a fresh fit matches the saved histories.

## Hunch verdicts
Proposed; the CEO closes them.

| # | Hunch | Proposed verdict | Evidence, with its size |
|---|---|---|---|
| H286 | Stacking a QB with a cheap tight end beats an expensive one | **Unclear** (leans against) | -13% relative on the top-1% rate (-33 to +7). Each against its own swap: cheap +15%, expensive +38%, so both stacks work. Planted: a 20% difference is found in under a third of worlds |
| H286, side bet (Claude 60%) | A TE's touchdown chance is flatter across the ranking and harder to forecast than a back's or a receiver's | **Failed as worded** | Harder: yes (salary removes 3.7% of the error for TEs, 6.5% WR, 10.0% RB). Flatter: no, TEs are the steepest (ranks 13-30 score at 60% of ranks 1-6's rate; WR 79%, RB 66%) |
| H287 | A hot QB facing a bad defense whose salary hasn't caught up beats his salary | **Held against salary; doesn't pay** beside our projection | +1.85 points (0.27 to 3.45), above 18 of 19 shuffled flags; beside our projection -1.87 (13 QB-weeks). "Salary hasn't caught up" is true of 96% of QB-weeks, so the flag is mostly "hot, bad defense" |

## Terms
- **Range function:** takes any forecast and its past misses and returns floors and ceilings.
- **Matched swap:** the same lineup with the stacked receiver swapped for one of like price and
  projection from another game.
- **All-in range:** a range that counts a game he doesn't play as zero.
- **Split range:** tier ranges for the top 30 at a position, smooth ranges below.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F1400 | Ranges that move smoothly with the projection beat one width per tier below the top 30, and tie it in the top 30 | +2.6 to +3.6%, five seasons, two forecasts | strong | QB, RB, WR, TE, half-PPR, 2020-2024 |
| F1401 | Keeping tier ranges for the top 30 on top of smooth ones adds nothing | ±0.2% | suggestive | the same |
| F1402 | A range that includes not playing beats tier ranges, and not a smooth range fit on the same players | +4.1% over tiers; -2.8% under smooth (lasso, all seasons) | suggestive | every listed player |
| F1403 | A quarterback and his receivers must be tied: added independently, their 80% range holds 70-76% | tied 75-80% | strong | QB with WR1, WR2 |
| F1404 | Stacking raises the chance of a top score, not the mean: +35% on the top-1% rate with one receiver, +64% with two | matched swap, 131 weeks, above all 19 null worlds | strong for random lineups | 2014-2021 DraftKings prices |
| F1405 | No sign that a cheap tight end makes a better stack than an expensive one | -13% (-33 to +7) | weak | 2014-2021 |
| F1406 | A hot QB facing a bad pass defense beats what his salary implies; our projection already has it | +1.85 points; -1.87 beside ours | suggestive | 2014-2021 |
| F1407 | FanDuel's price adds to DraftKings' own, and nothing beside our projection | +1.06% squared error | strong / tie | 2016-2021 |
| F1408 | A lasso predicts DraftKings' price better than a curve overall: better at WR ($419 vs $499) and TE ($272 vs $431), worse at QB and RB | 2021 misses | suggestive | salary model |
| F1409 | A fitted curve for the 95th and 99th percentiles beat counting them in 2020-2021 and ties since | +0.54%, then +0.02% | suggestive | q95, q99 |
| F1410 | Salary forecasts a tight end's touchdown worse than a back's or a receiver's, though his chance isn't flatter across the ranking | 3.7% vs 10.0% and 6.5% of Brier score | strong | 2015-2021 |

## The ladder
| Rung | Method | Result vs the rung below | Takeaway carried forward |
|---|---|---|---|
| 0 | One width per position and tier | — | tiers are enough for the top 30 |
| 1 | Smooth quantile lines on the projection | +2.6 to +3.6% below the top 30 | the projection sets the width |
| 2 | Split; all-in mixture | tie; loses to rung 1 | stop |

## Where it misses
The standard lenses need a scorecard run, which this function doesn't have. By hand, lasso, share of
results inside the 80% range: QB 80%, RB 81%, WR 81%, TE 83%; tiers 80-82%; seasons 80-82%; weeks 1-3
81%. Misses below and above are near 10% each; the widest split is TE (8% under, 10% over) and 2024
(8% under, 11% over). Nothing worth an idea row.

## The case against
- **The headline gain is in bench players**, whose ranges few decisions use.
- **The stacking result is about random lineups**, not real opponents, who stack too. No claim about
  money follows. The tool takes the best-projected stacked lineup, which the build's test didn't score;
  the review check above scored the 500 best a week (+25%).
- **Round two's edge fell each season** (+54, +41, +34%); 2014-2021 here shows no trend, but today's
  prices may differ, and 2025 salaries don't exist for free.
- **All-in's pass rule named the weak rival.** It passed against tiers and would have shipped a worse
  range had the smooth comparison not been added.
- **I1031, I1032 and I1017 are weak tests**: a miss there says little.
- **H287 is uneven** (-5.4 to +7.2 by season) on few weeks.
- **The range function moved** out of `fantasy-projections`; a mistake there would reach both. Its
  tests and the product's pass.

## Pitfalls
- A "nothing planted" check run on real data is a real result. The first I1032 check did this, so its
  numbers were seen early ([BUILD_BETS.md](BUILD_BETS.md)); the worlds were redone on swapped misses.
- Name the strongest rival in a pass rule, not the handiest.

## Not looked at
Ranges per stat, kickers and defenses, contest payouts, best-ball drafting, tied draws for picking
lineups, the CEO's hand-saved salary weeks against 2014-2021 (none are filled in yet).

## Could be improved
1. Try the stacking tool on a real DraftKings file the CEO saves.
2. Combine the chance he plays with smooth ranges, so the all-in question has a fair answer.
3. Score the tool's single best lineup a week (the 500 best are done: Review checks).

## Don't redo
Split ranges, all-in mixtures over tiers, ties between opponents on 2020-2021 data, the touchdown
share for QB ranges, hunting for H286 on 2014-2021 (the sample can't see it).

## The vault (not opened)
Frozen: `build/vault.py` with its four pass rules, written before 2025. It needs
`fantasy-projections`' vault first (its 2025 `lasso` and `ecr_blend`), and 2025 runs of
`player-opportunity`, `participation/trees_week` and `participation/active`, published to the main
checkout's outputs. Then, from the `pcf/` that holds those files, on the CEO's word, once:

```powershell
uv run python projects/outcome-distributions/build/vault.py --season 2025 --open --lasso data/interim/fp_build/vault_2025/lasso.parquet --ecr_blend data/interim/fp_build/vault_2025/ecr_blend.parquet --runs player-opportunity=<run> participation/trees_week=<run> participation/active=<run>
```

The dry run on 2024 matches the build (below the top 30 +4.12%). Neither the refusal without 2025
inputs nor the file arguments have been run.

## Interface card
| | |
|---|---|
| **Inputs** | any walk-forward forecast (mean) with outcomes; volume tiers; for the saved histories, `fantasy-projections` `lasso` v1 and `ecr_blend` v1 |
| **Outputs** | `outputs/outcome-distributions/{lasso,ecr_blend}/<run>/history.parquet`: q10, q50, q90, q95, q99, p_dud, p_boom (half-PPR). Functions for pair totals. No q05 is saved |
| **Level of detail** | player-game |
| **Interval** | weekly, 2020-2024 (`ecr_blend` from 2021) |
| **Cadence** | in_season |
| **Known at** | when the base forecast is |
| **How to use it** | ranges assume he plays; show the chance he doesn't beside them |
| **Feeds** | `fantasy-projections`, later start/sit, props-board, dfs-bestball |

## Open questions for the CEO
1. Do the proposed verdicts for H286 (unclear) and H287 (held, doesn't pay) stand?
2. Will you save a week of DraftKings salaries so the tool gets a real trial?
3. Should the tool's lineups go to the prediction ledger before kickoff?
