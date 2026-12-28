# outcome-distributions v1: bets and rules, written before any build score

2026-12-27. Odds and ranges are the [brief](BRIEF.md)'s rows, unchanged. Anything below that the
brief didn't fix is a build call, made here before scoring. A rule that has to change later is
recorded at the bottom with the reason.

## The forecasts the ranges sit on

- **Pinned histories** (registry `history_runs`, fantasy-projections v1): `lasso` (our shipped
  model without rankings) and `ecr_blend` (the shipped blend). Half-PPR.
- **2020-2021 coverage, known before scoring:** `lasso` covers both (from 2020 week 2). `ecr_blend`
  starts in 2021, so it has **no 2020**. `r1` (pinned, from 2019) is reported beside `lasso`
  because it brings 2019's misses to 2020's first weeks. The exploration's own R1 isn't used: the
  pinned histories cover the seasons.
- **What changes from the exploration's numbers:** different middles (the lasso, not R1; the net
  blend, not the old blend), and no 2019 misses for the lasso, so its early 2020 ranges are
  missing or thin. The exploration's gains aren't expected to reproduce to the digit.
- **Scored rows:** ECR's Saturday rows for Sunday and Monday games (fantasy-projections'
  yardstick), players who played. Past misses come from every earlier history row that played.
- **Top 30:** rank of projected points within position and week, 1-30.
- **Intervals:** 90%, resampling weeks. Gains are also reported by season. A tie goes to the
  simpler side. The ECR blend gets the same ranges as ours.

## Tests

| Test | Odds | Expected (80% range) | Pass rule (as built) | Planted / nothing planted |
|---|---|---|---|---|
| Ranges below the top 30 ship (split against tier ranges) | 80% clears | +2% below the top 30 (+0.5% to +4%) | On 2020-2021: interval above zero on rows ranked below 30; 80% ranges hold 75-85%; top-30 rows not clearly worse | widths scaled by player in a planted world; tier ranges against themselves |
| I1031 split against smooth everywhere | 65% | +0.3% (0% to +0.7%) | 2020-2021, all rows: interval above zero. A tie goes to smooth everywhere, **unless** smooth is clearly worse than tiers for the top 30 | outcomes of top-30 rows stretched away from smooth's middle |
| I1029 all-in ranges | 75% | +9% on all listed players (+3% to +12%) | Every listed player (no-show = 0), 2020-2021 and all seasons reported: interval above zero against position-and-tier ranges fit on the same rows, and 80% ranges hold 75-85% | chance of playing shuffled among players of the same week and position |
| I1032 ceiling-only opponent tie | 30% | +0.3% on q90 (-0.6% to +1.2%) | 2020-2021: q90 score of opposing pairs' sums, interval above zero and above 19 shuffled copies | a shared shock in both teams' outcomes |
| I1017 recheck, QB touchdown share | (no new odds; exploration +0.48%) | | Used only if on 2020-2021 QB rows the interval is above zero and it beats 19 shuffled copies | a width effect on the share |
| I1018 far tail | (graduated) | | Fitted tail beats counted quantiles at q95+q99 on 2020-2021, interval above zero; otherwise counted | known tail on made-up data |
| QB-receiver totals | | | Combined 80% range holds 75-85% on 2020-2021 | independent draws shown beside |
| Matched swap (the tool ships) | | | Real DraftKings salaries 2014-2021, QB + 1 receiver, top-1% rate: interval above zero, above all 19 null worlds, mean points level | shared shocks 0-8 points, 200 worlds each |
| H286 cheap against expensive tight end | CEO 35%, Claude 40% | -3% relative (-25% to +20%) | Same salary cap, best-projected lineups: top-1% rate, cheap minus expensive, interval above zero. Then each against its own matched swap. Smallest visible difference reported **first**; if above 20% and the rule fails: "unclear" | shock shared by QB and the cheap tight end (equal spread on the other arm); null worlds |
| H287 hot underpriced QB | CEO 20%, Claude 25% | +1.0 points (-0.6 to +2.4) | 2014-2021: points above salary-implied, flagged QB-weeks against other QB-weeks at the same salary, interval above zero | +3 points added to flagged weeks; flags shuffled |
| I1061 each part of H287 alone | 45% | +0.3% (-0.2% to +0.9%) | Each part added to salary alone, forecast on later seasons: range score, interval above zero, above 19 shuffled copies | a known effect of each part |
| I1078 FanDuel adds to DraftKings | 45% | +0.3% squared error (0% to +0.9%) | As written in `retro/dreams14/final.md`: by position, walk-forward 2016-2021, interval by player above zero and gain at least 0.2% | as written there: 19 swaps within position, week and price band; +0.4 points per $500 comes back within 0.2 |
| Salary model (lasso) against the price curve | 85% | misses by 20% less (5% to 35%) | Fit 2014-2020, scored on 2021: mean absolute miss in dollars lower, interval above zero. Otherwise the curve stays | |

## Build calls

- **Salary-test projection (2014-2021):** our histories start in 2019, so matched swaps and H286
  use a walk-forward fit of DraftKings points on salary, last-8 DraftKings points and the closing
  team total, by position, on earlier weeks only. It stands in for "a like projection".
- **Lineups:** QB, 2 RB, 3 WR, TE, FLEX, no defense; cap 47,000, floor 42,000 (round two's). Pool:
  the week's 20 QB, 40 RB, 50 WR, 20 TE highest salaries among players who played.
- **Cheap / expensive tight end:** bottom half of that week's pool tight end salaries / top five.
- **H287's flag:** at least 3 earlier games this season; last 3 games' average at least 4 points
  above the season average to date; opponent among the 7 worst in passing yards allowed per game
  to date; salary no more than $1,000 above the salary before those 3 games. "Good quarterback"
  isn't a filter: the data can't see it.
- **All-in ranges:** the mixture of "plays" (past misses on his position and tier around his
  projection) and "doesn't" (zero), weighted by the pinned chance he plays. I1016's coverage
  problem is met by one width factor per week chosen on earlier weeks only (to 80% coverage),
  shrinking q10 and q90 toward q50.
- **Name matching** RotoGuru to nflverse by season, week, team, position and cleaned name;
  unmatched rows are dropped and the share reported.
- **The vault** (2025) stays closed. The build ends at the command that would open it.

## Power checks, run before the real range tests (`build/ranges_tests.py power`, lasso)

Planted worlds swap each row's miss within week, position and tier, then add the effect.

| Test | Nothing planted | Planted | Read |
|---|---|---|---|
| Split against tiers, below top 30 | -0.34% to +0.00% (3 seeds) | widths following projection (0.10, 0.15, 0.20 per sd): +0.31%, +0.84%, +1.53% on 2020-21 | sees 0.3%: can see the bet's +2% |
| I1031 split against smooth, all rows | -0.02% to +0.17% (split really is a bit better when tiers are the truth) | the effect under the top 30 only: +0.09% (0.15), +0.19% (0.30) | **weak**: the planted effect is no bigger than the floor, so a pass under 0.2% shows little |
| I1029 all-in (chance shuffled) | -15% / -13% | played with the stated chance: +6.7% | no false pass; sees the effect |
| I1017 QB touchdown share | -0.07% (beats 2 of 5) | 15% wider per sd of share: +0.11% 2020-21 (interval spans zero) | **can't see it** on 750 rows: a miss is "unclear" |
| I1018 tail, made-up data | (not applicable) | known tail: fitted error 1.52/2.88 against counted 1.72/3.68 (q95/q99, n 150) | sound |
| I1032 opponent tie, q90 | -0.25% / +0.17% | shared shock of 0.3, 0.5 sd: -0.45%, -0.74% on 2020-21 | **can't see it** on 2020-21: a miss is "unclear" |

The planted I1031 effect differs from the one named in the table above (top-30 outcomes stretched
away from smooth's middle): a smooth line has the tier steps in it, so the effect that favours the
split is one below the top 30 that drags the shared line.

## Changes made after a score

None to any rule. One slip: the first I1032 "nothing planted" run used a shock of zero on the real
outcomes, so it was the real test. Its two numbers (q90 score -0.17% on 2020-21, +1.25% on
2022-24) were seen before this file's power section was committed. The rule above was already
committed and is unchanged; the planted worlds were redone on swapped misses.

**Added after the range scores (a stricter comparison, not a loosened rule):** I1029 was also
compared with smooth ranges fit on the same listed rows (`build/allin_vs_smooth.py`), because
smooth, not tiers, is what ships after I1031's tie. All-in passes its written rule and loses this
one on our forecast, so it isn't the shipped range.

## Salary tests: build calls and power, before their real scores

- **Salary rows:** DraftKings 2014-2021, matched to nflverse 98.8% of rows with points (99.8% of the
  dearer half). "Played" = has an nflverse stat line.
- **H286 "best-projected lineups":** per week and arm, the 500 highest-projected of 20,000 random
  valid lineups holding a QB and his own team's tight end. Cheap = pool tight ends at or below the
  pool's median salary.
- **H287 comparison rows:** each team's dearest QB who played, with at least 3 earlier games.
- **Salary model:** lasso per position on last-8 points and its rank, earlier games, team total,
  spread and ECR rank where there is one. Last week's salary is left out, because the seasons it
  would stand in for have none.

| Test (`build/value_tests.py power`) | Nothing planted | Planted | Read |
|---|---|---|---|
| H287 (60 flagged of 3,072) | interval above zero in 4% of 100 | +1: 18%; +2: 53%; +3: 86% | sees about +3 points; the expected +1 is mostly invisible, so a miss is "unclear" |
| I1061 hot form (on 11%) | -0.43% | +3 points: +0.24% (spans zero) | **weak** |
| I1061 soft defense (on 24%) | 0.00% | +1.5: +0.40% (above zero) | sound |
| I1061 lagging salary (on 96%) | -0.10% | +3: 0.00% | **can't be tested**: almost every QB-week has it |
| I1078 | +0.19 points per $500, gain +0.18% (+0.10 to +0.26) | +0.4 comes back as +0.59, +0.40 above the empty world | the swap isn't empty (a price band still carries level), so the real gain has to beat the 19 swaps, not only zero |

### Stacking power (`build/stacks.py power`, 131 weeks, 200 worlds per shock), before the real runs

A shock is points added to a QB and his tied players together; "found" is the share of worlds whose
interval is above zero.

| Test | Nothing planted | Planted: true effect (found) | Read |
|---|---|---|---|
| Matched swap, QB + 1, top-1% | -0.1% (3%) | +3% (46%), +12% (100%), +26%, +41% | sees about 10% |
| Matched swap, QB + 2 | +0.3% (6%) | +10% (57%), +39% (100%) | sees about 20% |
| **H286**, cheap minus expensive | +0.4% (4%) | +8% (16%), +18% (30%), +30% (54%) | **can't see 20%**; half-width 19-28%: a miss is "unclear" |
| H286, cheap against its own swap | +0.6% (4%) | +11% (48%), +22% (91%) | sees about 20% |


### H286's side bet (rule written before its score; odds: Claude 60%, `HUNCHES.md`)

"A tight end's chance of a touchdown is flatter across the ranking and harder to forecast than both
a back's and a wide receiver's." 2015-2021, players with a DraftKings salary who played; the
forecast is a logistic curve on salary, fit by position on earlier seasons. **Harder:** the share of
Brier score it removes (against the position's earlier touchdown rate) is lower for TE than for RB
and for WR, both differences' 90% intervals (weeks resampled) below zero. **Flatter:** touchdown rate
of salary ranks 13-30 over ranks 1-6 is higher for TE than for both. **Nothing planted:** salary
shuffled within week and position removes about 0%.
