# Aging: the CEO's spot-check of snaps left (F146)

**Asked** 2026-11-28 (the CEO: "spot check snaps left in career for aging"). F146 says the chained forecast of snaps left beats the life table by 32-45% of the squared error, but its mean runs 5-25% high (QBs: 1,365 forecast, 1,095 seen). Why, and should what ships change?

## Odds, written before any number was looked at (2026-11-28, 11:00 local)

How the chain makes snaps (decision 0056, calls 14 and 16): each season ahead, the chance he's still playing × his share if he plays × the origin season's median full-season team snaps on his side (players with 15+ roster weeks). His share is taken **over the weeks he was on a roster**. So there are three candidates:

- **A. The denominator.** A share over roster weeks, times a full season of team snaps, credits a player cut, traded out or put on a reserve list mid-season with a whole season. The outcomes count only the snaps he played. If survivors average about 85-90% of a season on a roster, that alone is a 10-15% overcount.
  - **Claude: 65%** that A is more than half the bias.
- **B. Call 16, the median team snaps.** The league's median, not his team's. Teams differ by about ±5%, but roughly symmetrically, so this should add little to the mean.
  - **Claude: 15%** that B is more than a fifth of the bias.
- **C. The chain.** Survival may be overstated, or a survivor's fed-back share may fall more slowly than real survivors' shares do. The chained seasons left is not biased high (QBs 2.47 forecast against 2.65 seen), so survival isn't the problem; the share path could be.
  - **Claude: 20%** that C is more than half the bias.

**If A holds,** the fix is a scale for the part of a season a survivor spends on a roster, by position, fit on transitions known at the origin.
- **Expected size:** the bias falls from 5-25% to within ±5% at 8+ of 11 positions (70%).
- **Squared error:** about +5% better (80% between +1% and +12%), the same as I201's odds. It is I201, done for a reason.
- **What ships changes** only if the fix is clear (a 90% interval from resampling players that clears 0), with the coverage of the 80% range still 75-90%.

## What we found (2026-11-28, 11:00-11:10 local)

**One season ahead** (target seasons 2016-2024, the snap walk's rows). The forecast is his chance × his share if he plays × the median team snaps. The gap to the snaps he really played splits three ways:

| Position | Rows | Forecast | Seen | Too high by | The share forecast | Median against his team (B) | The partial season (A) | Survivors' part of a season on a roster |
|---|---|---|---|---|---|---|---|---|
| QB | 801 | 352 | 311 | +13.5% | +4.4% | -1.8% | +11.0% | 0.85 |
| RB | 1,604 | 219 | 182 | +20.3% | +6.3% | -1.7% | +15.7% | 0.78 |
| WR | 2,236 | 358 | 302 | +18.7% | +6.5% | -1.5% | +13.8% | 0.78 |
| TE | 1,255 | 327 | 279 | +17.3% | +6.2% | -1.5% | +12.6% | 0.82 |
| OL | 3,224 | 506 | 432 | +17.3% | +6.3% | -1.5% | +12.5% | 0.82 |
| LB | 2,700 | 339 | 298 | +13.6% | +2.7% | -1.8% | +12.8% | 0.81 |
| DB | 3,792 | 421 | 348 | +21.0% | +9.0% | -1.8% | +13.8% | 0.79 |
| K | 261 | 117 | 90 | +30.6% | +10.8% | -0.9% | +20.7% | 0.81 |
| P | 228 | 133 | 107 | +24.0% | +11.5% | -0.7% | +13.2% | 0.87 |
| LS | 219 | 123 | 109 | +13.7% | +4.0% | -0.7% | +10.4% | 0.90 |

(DL is like the rest.)

- **A held** (Claude 65%). The partial season is two-thirds or more of the bias at every position: +10% to +21%. Survivors spend 78-90% of a season on a roster (cut, traded away, on a reserve list). The chain credits a full season.
- **B failed** (Claude 15%). The league median against his own team is small and runs the other way, -0.7% to -1.8%. Call 16 isn't the cause.
- **C, in part.** The share forecast itself runs +3% to +11% high one season out. It is fit weighted by the team's opportunities, so on an unweighted count a backup's forecast runs high. Over a whole career the chain also offsets survival: its seasons left runs -10% (TE, WR) to +14% (K) against seen. That's why the career-long bias varies more by position than the one-season bias.

**The fix: scale the chain's snaps** by the part of a season a survivor spends on a roster.
- **How:** for each position and origin, the snaps survivors played over what the chain would have credited them, on seasons up to the origin only (`career.roster_part`; 0.85-0.95).
- **Applied to:** the chained mean, its simulated ranges and the life table's snaps.
- **Scored:** origins 2015-2023, scored through 2024, players resampled.

| Position | Seen | Unscaled | Scaled | Bias before → after | Squared error, scaled against unscaled | 80% range covers (scaled) | Ships |
|---|---|---|---|---|---|---|---|
| QB | 1,095 | 1,365 | 1,289 | +24.7% → +17.7% | **+5.13% (+2.45% to +7.70%)** | 76.8% | **scaled** |
| RB | 525 | 617 | 545 | +17.5% → +3.7% | +0.77% (-2.36% to +4.72%) | 86.0% | unscaled (tie) |
| WR | 912 | 1,043 | 955 | +14.4% → +4.8% | +0.02% (-1.99% to +2.54%) | 85.4% | unscaled (tie) |
| TE | 854 | 984 | 900 | +15.3% → +5.4% | +1.31% (-1.34% to +4.40%) | 84.9% | unscaled (tie) |
| OL | 1,394 | 1,549 | 1,421 | +11.1% → +1.9% | +0.89% (-0.70% to +2.62%) | 77.3% | unscaled (tie) |
| DL | 1,036 | 1,086 | 1,001 | +4.9% → -3.4% | -1.08% (-2.88% to +0.75%) | 82.3% | unscaled (tie) |
| LB | 930 | 1,025 | 948 | +10.2% → +1.9% | +0.58% (-1.04% to +2.36%) | 83.6% | unscaled (tie) |
| DB | 1,066 | 1,348 | 1,229 | +26.4% → +15.3% | **+3.68% (+1.99% to +5.57%)** | 83.7% | **scaled** |
| K (life table) | 315 | 361 | 313 | +14.6% → -0.6% | +3.83% (-4.51% to +11.60%) | | unscaled (tie) |
| P (life table) | 347 | 399 | 373 | +15.0% → +7.5% | +2.82% (-1.00% to +6.68%) | | unscaled (tie) |
| LS (life table) | 381 | 440 | 411 | +15.5% → +7.9% | **+5.29% (+0.85% to +8.88%)** | | **scaled** |

- **The bias bet failed** (Claude 70% for within ±5% at 8+ of 11). After the scale it is within ±5% at 6 (RB, WR, OL, DL, LB, K's life table), just over at TE (+5.4%), and still +15% to +18% at QB and DB.
  - The rest is C, the share forecast (+4% to +9% one season out at QB and DB), and the scale doesn't touch it.
- **The size bet held where it pays:** +3.7% to +5.3%, inside the 80% range (+1% to +12%), at QB, DB and LS. It ties at the other 8.
- **Coverage:** still 77-86% where the chain ships. Young starters' coverage falls (QB 66.9%, OL 59.9%): the ranges were already narrow for them, and the scale moves them down.

## Verdict

- **The bias is mostly a units mismatch in the chain (A).** His share is over his roster weeks, but it was multiplied by a full season of team snaps. Call 16 (the league median) isn't the cause. The chain's survival offsets part of it at some positions.
- **What ships changes, at three positions** (the rule written first, then rule k):
  - snaps left is scaled at QB (about 6% lower), DB (about 9% lower) and LS (about 7% lower);
  - the other 8 positions stay as they were, because the scale ties on squared error there, though it would remove most of their bias.
- **The question this leaves for the CEO** (asked before the merge):
  - Ship the scale **everywhere**? That gives a mean within ±5% of what's seen at 6 of 11 positions, for no clear loss in squared error anywhere.
  - Or **only where it's clear**, as rule k says? That is what's on the branch.
  - A dynasty or `career-snaps` user who adds snaps up will read a mean 10-17% high at RB, WR, TE and OL under rule k.
  - Claude's view: rule k's way is on the branch, but this is a units fix, not a new input, and a tie on squared error with a much smaller bias is a fair case for everywhere.
- **What would change the answer:** a weighted share forecast on an unweighted count (C) is the remaining bias at QB and DB. I201 stays open, renamed to that part.

## The CEO's answer (2026-11-28)

"Scale it at every position as a units fix."

- The scale now ships on the chain at every position (QB through DB), not only where it clears (decision 0056, call 32's exception to rule k). K and P keep the unscaled life table; LS keeps its scaled one.
- History saved again as run `4118d457`. Bias after it: within about ±5% at RB, WR, TE, OL, DL and LB; QB +17.7%, DB +15.3%; LS +7.9%; K and P about +15% (unscaled).
