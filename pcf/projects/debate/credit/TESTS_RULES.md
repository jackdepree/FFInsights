# The credit debate's tests: rules before any result

2026-12-26, for I1523, I1524 and I1522 ([`REVIEW.md`](REVIEW.md)), in that order. Committed before any result was opened. The odds are the idea rows' own and aren't changed. Experiments only: nothing in `src/` or in what ships is edited, no saved history is written over, 2025 and 2026 aren't read, nothing is downloaded. H386 and H387 (the CEO's screen and checkdown splits) aren't used. Code in [`tests/`](tests/).

**Seen before writing:** REVIEW.md's counts (`dropped.py`), the limits side's `verdicts.md`, the column names and yearly hurry, hit and sack totals in PFR's table. No forecast, value or correlation.

## Shared

**The baseline** is WAR version 5 as shipped: run `d846b05cdf274a33af1d2236ceb404b1` (`units.parquet`, `history.parquet`). My copy of the pipeline must first reproduce it: the weekly `mean` to 1e-6 and `forward_points` to 1e-6. If it doesn't, the tests stop until I know why.

**A variant** changes how offense touches are counted, then refits everything that is fitted on earlier seasons only: replacement levels, the stabilization K, the in-season update, the weekly least squares and the board's multipliers. VOE, the rushers' hits, the quarterback's seat and the lineup are unchanged.

**Weekly judge.** The shipped walk-forward least squares (`uv0, std, Pv, Pg, P820, Pgu, qb`, both sides fit together), squared error on **offense** rows. "Error removed" = 1 - variant's / version 5's. **Main window 2021-2024.** Earlier: 2018, 2019 and 2020, each alone and pooled. 90% range from teams resampled (WAR's own `error_gain`); season-weeks resampled beside it. Defense rows and both sides are reported.

**Roster-change judge** (`pcf.experts.voe.rct`, offense): a team's EPA over expected a play, from last season's own rate plus the players it used (share of plays x last season's value). **The deciding value is the forward value a play** (`forward_points / plays`, the player value WAR publishes). The weekly forecast's own centred rate is reported beside it and decides nothing. The result is the variant's gain minus version 5's, in points of last season's error (`rct.versus`), column weights fit walk-forward. **Main window 2021-2024.** Earlier: 2019 and 2020 (walk-forward), and 2018 (weights from the other seasons, a look-ahead in the weights only). Forward value starts in 2017, so 2017 as a target can't be done for it and training starts at 2018.

**Pass rules (I1523, I1524).**
- No harm, weekly: offense error removed over 2021-2024 is **-0.1% or more**.
- No harm, roster change: the difference over 2021-2024 is **zero or more** ("doesn't fall", read literally).
- "Better forecast": the weekly 90% range is wholly above zero.
- **Block:** any earlier season, or the earlier seasons pooled, with a 90% range wholly below zero, on either judge.

**Planted checks** (200 draws each, before the variant's own result is read). The made-up outcome is version 5's forecast, plus k x a hidden part, plus version 5's own residuals resampled by season-week (team rows for the roster-change test, resampled by team). For a planted gain the hidden part is what version 5's columns can't rebuild of the variant's forecast; for a planted loss it is what the variant's columns can't rebuild of version 5's. Both forecasts are refit on each draw, and k (zero or more) is set so the variant's **average** gain over the draws is the planted size. (Changed once, before any result: the first construction, k x (variant - version 5), can't plant a loss because the refit learns either sign.) "Found" = the 90% range lies wholly on the planted side of zero. Seen = found in at least 60% of draws.

| Claim | Planted |
|---|---|
| I1523 better forecast | +0.05% weekly offense error removed (the row's middle) |
| I1523, I1524 no harm, weekly | -0.1% (a loss) |
| Roster change doesn't fall | -0.3 points (a loss the size of the limits side's middle) and +0.3 |
| I1524 better forecast | +0.15% (the row's upper end; its middle is 0, which can't be planted) |

A claim whose planted check fails is called **"can't see it"** and its real number is shown but is no verdict.

**What each result is called** (per judge, then together):
- **passes:** both no-harm rules met, planted losses seen, no block.
- **passes on the weekly error; roster change can't see** (or the reverse): the rule that can be seen is met, the other's planted loss isn't found. The numbers of both rules are still stated, met or not.
- **fails:** a rule that can be seen isn't met, or there is a block.
- **can't see it:** neither judge sees its planted loss.
- **better forecast:** as above; else "no clear gain".
- A tie goes to version 5 (the simpler: it ships). "Passes" means the change can be made without harm, not that it's proven better.

**Rebuild.** [`tests/rebuild.py`](tests/rebuild.py) computes each deciding number again with its own counting code, calling none of the first scripts' functions (the package's own are allowed).

## I1523: backs' catches

- **A back** is a player whose position group that season is RB (WAR's own grouping; fullbacks included).
- **His touches** are his runs (weight 1) and his targets (weight 0.5). His rate is (weighted mean EPA - replacement) x summed weights / plays on the field. **Replacement** is the 25th percentile of that weighted mean over all backs with 50+ touches (runs and targets counted, unweighted).
- **The passer** gets weight 0.5 on targets to backs and 1 on everything else, and his mean and replacement use the same weights. WR and TE are unchanged.
- Counts used for reliability (the 50-touch floor, the stabilization K, the in-season blend) are unweighted touches. Weights change means and values only.
- The season board (`war.split`) isn't changed or tested.
- **Also reported:** the order of running backs (2024 and all seasons pooled: rank correlation with version 5, biggest movers), and Christian McCaffrey's rows by season (value and rank among backs). A face check; it decides nothing.
- **Side readings, labeled, deciding nothing:** (a) the back credited whole, as receivers are today (his targets weight 1, the passer 1); (b) receivers' and tight ends' runs counted too (weight 1), on top of the main variant.

## I1524: one payment

- Every target whose receiver is an RB, WR or TE: passer 0.5, receiver 0.5. Dropbacks without a target stay the passer's whole. A receiver of any other group is paid nothing today, so the passer keeps the whole play; the count is reported.
- **Check:** on every targeted play the two weights sum to one. A planted double payment (one play's passer weight set back to 1) must be caught.
- Same judges and rules against version 5. Its change **beyond I1523** is reported the same way (weekly and roster change, main and earlier), and decides which of the two is preferred: if I1524 doesn't clearly beat I1523 it isn't called better than it.

## I1522: hurries

- **Events.** Hits and sacks: I820's, from play-by-play, over dropbacks on the field (participation). Hurries: PFR's `def_times_hurried` summed over the same season's regular games, over the same dropbacks. PFR's total "pressures" isn't used (it contains sacks and hits). The predictors are season s-1 and the target is season s, so no event is on both sides.
- **Seasons** 2018-2024, DL and LB with 150+ dropbacks on the field in both seasons. Each rate is centred by season and group (PFR's hurry count drifts by year).
- **Groups:** linemen (depth chart DE, DT, NT, DL); edge (OLB whose pressures are more than half of pressures plus coverage targets that season, F1127's rule); inside linebackers (ILB, MLB, LB). Other OLBs are left out.
- **Forecast.** Least squares for each group, on season pairs that end before the target season: next rate from this hits-and-sacks rate, without and with the hurry rate. Target seasons 2020-2024 (2019 has no earlier pair).
- **Deciding:** squared error removed by adding hurries, **linemen and edge together**, 90% from players resampled: passes if above zero. A tie keeps hits and sacks alone. Inside linebackers, each group, movers (another main team in season s) and each season are reported. A range wholly below zero in any season is reported as such.
- **Planted:** +3% less error (the row's middle) on linemen and edge. Both forecasts are refit on each draw.
- **Defense roster-change test.** Defense EPA over expected a play from last season's rate plus two sums: version 5's plus-minus part (`multiplier x (rate - repl)`) and a rusher term, the walk-forward forecast above (zero for a player without one), from hits alone against hits and hurries. Values of season s are forecasts for s+1 fit on pairs ending in s or before, so they exist from 2019. **Main window: targets 2021-2024**; 2020 reported (weights from the other seasons). "Team defense better too": the difference's 90% range wholly above zero; "worse": wholly below. Planted: +1 point of last season's error (my choice; the row gives no size) and -1.
- **Live timing** is stated, not tested: PFR's weekly file arrives about 8-9 days after the game.

## Not possible as written
- "2016-2024" in the idea rows: WAR's weekly forecast exists from 2018 (2016 has no earlier rating, 2017 has no earlier games to fit on). The roster-change test on forward value starts at 2018.
- "2018-2024" for I1522: the first forecast that can be scored is 2020 (2018 is the first predictor season, 2019 the first fit).
- I1522's defense test can't start before 2020 for the same reason.
