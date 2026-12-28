# Results: team capital (`team-capital`) v1

**Date:** 2026-12-27 · **Brief:** [BRIEF.md](BRIEF.md) · **Bets:** [BETS.md](BETS.md) · **MLflow experiment:** `team-capital` (run `d05943aa`, in the build's worktree) · **Champion:** `pcf.experts.team_capital` version 1 · **Status:** validating, 2025 vault closed · **Decision:** [0127](../../docs/decisions/0127-team-capital-v1.md)

**Read:** WAR version 7 (decisions 0118, 0130, 0140), saved run `2793e278`, seasons before each deal only. Aging's `next_share` version 1, saved run `4118d457`. VOE isn't read by v1. WAR and VOE are unchanged; WAR never sees money.

## In short
Pay sharpens next season's snap share more than we expected, and the causal gate passed: when a veteran's guaranteed money runs out, his snaps fall further than those of matched players. The contract forecaster beats the five closest players' deals by 28% of squared error; its range failed, so it ships as a single price.

**Against the frame** ("the second appraiser knows who has a job; pay sharpens playing time a little; the forecaster is good on ordinary deals and low on stars"):
- **"A little" was wrong.** March pay takes 3.3% off the error (expected 0.8%) and the offseason's new deals another 5.3% (expected 2.5%).
- **Aging runs high on veterans:** its forecast is 3.1 points of snap share above what happened (33.1 against 30.0). Pay-aware A is within 0.3.
- The forecaster is low on stars, as expected (2.1 points of the cap on deals of 5% or more).

## Dating the deals
53% of veteran deals signed 2012-2024 could be dated from the ESPN transaction wire (59% of those at 5% of the cap or more, 2016-2024). The brief's first match said 69% and 65%; no saved script reproduces those. By year: 29% (2018), 48% (2019), 40% (2020), 62-66% (2021-2024). The wire has no sentence at all for some large deals (Russell Wilson 2022, Dak Prescott 2024). Undated deals are left out of everything that needs a date.

## Verdicts
Gains are the fall in squared error. Intervals are 90%.

| Row | Claim | Odds | Result | Verdict |
|---|---|---|---|---|
| **I1143** | Snaps fall when the guarantees are used up | 45% | **-4.9 points** of snap share (-6.6 to -3.3); matched players moved together before (-0.3, -1.4 to +0.9); below zero in all 7 seasons | **Held** |
| **I882** | Pay adds to aging's snap share in March | 55% | **+3.3%** (2.7 to 3.8) against aging refit without pay; +4.8% against aging as saved; 7 of 7 seasons; above all 19 copies | **Held, ships** |
| **I1146** | On the eve, this offseason's deals add more | 65% | **+5.3%** (4.5 to 6.0) over March; 6 of 7 seasons (2018 -0.4) | **Held, ships** |
| **B** | Beats comparables and a plain line | | **+28%** (21 to 34) over the five closest players, **+53%** (47 to 58) over the line; every season 2020-2024 | **Ships** |
| **B's range** | 80% range holds 75-85% | | 86% under 5% of the cap, **57% at 5% or more** | **Failed, no range** |
| **I1145** | A star part cuts the miss on big deals | 45% | Miss on 5%+ deals **2.48 to 2.12 cap points** (cut 0.36, 0.23 to 0.50); all deals +1.1% (-4.5 to +6.5), 2022 -10% | **Held, ships, flagged small** |
| **I1140** | Career and recent snaps stay in B | 40% | +2.1% (-1.4 to +5.4); 2023 +7.3, 2024 -7.1 | **Not shown:** left out (a tie). The test couldn't see a 1.5% effect |
| **I1390** | A mover's new pay sharpens his target share | 40% | Beside player-opportunity: **+14%** (5 to 23), 162 movers. Beside the ranked projection: +0.3% on points (-3.5 to +4.7), 68 movers | **Held without the rankings; with them it can't be seen** |
| **H327** (CEO) | A slipping veteran keeps playing because the money left nobody behind him | CEO 40%, Claude 35% | Both parts clear (below) | **Proposed: held. Doesn't pay** |

**H327, part 1:** each extra cap point on a team's best-paid veteran at a position goes with 0.056 standard deviations less invested in the others (-0.083 to -0.030; shuffled -0.017 to +0.035). **Part 2:** among veterans whose share fell, one standard deviation more invested behind him goes with 1.6 points fewer snaps on his team next season (0.8 to 2.3; shuffled -0.6 to +1.2). Counting snaps with any team the effect is 0.7 points and doesn't clear the copies. Pay's link with snaps shrinks only from 4.2 to 3.8 points when the investment behind him is held, and adding it to the forecast does nothing (+0.04%, -0.18 to +0.26).

## Findings
| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F1360 | The first season after a veteran's guaranteed money is paid out, his snap share falls 4.9 points further than matched players' whose guarantees run on; he is off the team 10 points more often | 1,184 matched player-seasons, 2018-2024; -4.6 to -6.1 with deal year and share guaranteed also matched | strong that it happens; suggestive that money causes it | veterans; largest at OL (-12) and DB (-9), none at RB or LB; QB, RB, WR and TE together -0.2 (-2.7 to +2.4) |
| F1361 | Pay in March adds to aging's next-season snap share | +3.3% (2.7 to 3.8), 9,819 rows; +2.7% with last season's share, age and years also in the line; 2017 +3.1% | strong | veterans; +8.1% with a deal in force, +2.4% without |
| F1362 | This offseason's dated deals add more again by the season's eve | +5.3% (4.5 to 6.0); 2017 +5.0%; 2018 -0.4% | strong, partly "who has a contract at all" | veterans |
| F1363 | Guaranteed money left adds nothing beside pay | -0.01% March, 0.00% eve | strong | A |
| F1364 | `aging`'s snap share is 3.1 points high on veterans (33.1 against 30.0 actual) | 9,819 veteran seasons 2018-2024 | strong | veterans in `aging/next_share` |
| F1365 | A veteran's next deal is forecastable from what was known on 1 March: 73% of its spread | B, 4,563 deals 2020-2024: miss 0.46 cap points on average (comparables 0.54, line 0.86) | strong | between-season veteran deals |
| F1366 | The price range can't be made to hold: it holds 86% of small deals and 57% of big ones, 60% and 44% in 2021 (the year the cap fell) | B's 80% range | strong | B |
| F1367 | A separate correction for stars cuts their miss by 0.36 cap points | 214 deals of 5%+ | suggestive: all-deals gain is one year either way | B |
| F1368 | Career and recent snaps don't clearly add to the price beside years in the league | +2.1% (-1.4 to +5.4) | weak; too small to see | B |
| F1369 | A mover's new pay says something about his target share that depth and draft don't, and the experts' rankings seem to have it already | +14% beside player-opportunity; tie beside fantasy-projections (68 movers, can't see) | suggestive | WR, TE movers |
| F1370 | A team that pays one veteran has less behind him, and a slipping veteran with less behind him keeps more snaps | H327 both parts | suggestive; goes together, not shown to cause | veterans, 2018-2024 |
| F1371 | What is invested behind a slipping veteran adds nothing to the snap forecast | +0.04% | strong | A |
| F1372 | Pay's lift over aging repeats for a player (r 0.49) and a player's price surprise partly (r 0.31); a team's average surprise does not (r 0.01) | season to season | suggestive | no team is a consistent over- or under-payer |

## Review checks (build chat, 2026-12-28)
- **The gate is narrower than its headline.** Quarterbacks, backs, receivers and tight ends together: -0.2 points (-2.7 to +2.4). The effect comes mainly from the offensive line and defensive backs.
- **The guarantee column changed meaning, not the deals.** Against an older OverTheCap copy (about 2024), on deals of 1% of the cap or more, years and value differ on 0.2%, the guarantee on 22%, nearly all lower. The site moved from total guarantees to money guaranteed at signing (Mahomes 141 to 63, $ millions). With the older totals, skill players show -4.9 points (-8.4 to -1.2) against -2.1 (-5.0 to +0.8) on the same rows, so their answer depends on the definition.
- **Missing contract rows don't drive the eve gain.** 31 of 3,282 veterans who signed by the wire have no contract row; filling them leaves it at +5.29%. The wire flag alone adds 0.19%.
- The gate, A, the shipped B, the leak checks, H327 and I1390 reran the same.

## Calibration and ranges
- **A's range** (10-90%, from earlier seasons' misses) holds 80% in March and 81% on the eve, every season 78-84%. It is wide: 53 points of snap share. It is narrow for offensive linemen (70%).
- **A's forecasts by size** match outcomes within 3 points in every band (March: forecast 0.10, 0.29, 0.50, 0.69, 0.84 against actual 0.10, 0.26, 0.49, 0.72, 0.83).
- **B by price band** (cap points, forecast against actual): under 1: 0.49 / 0.49; 1-2: 1.43 / 1.25; 2-4: 2.86 / 2.65; 4-8: 5.9 / 5.6; 8+: 11.4 / 11.1.

## The strange-deals list (2022-2024, furthest from the fair price)
| Player | Signed | Paid (cap %) | Fair | |
|---|---|---|---|---|
| Lamar Jackson, QB, BAL | 2023-04-27 | 23.1 | 12.5 | above |
| Aaron Rodgers, QB, NYJ/GB | 2022-03-10 | 24.1 | 16.4 | above |
| Jaire Alexander, DB, GB | 2022-05-13 | 10.1 | 2.6 | above |
| Terry McLaurin, WR, WAS | 2022-06-23 | 11.1 | 5.1 | above |
| Derwin James, DB, LAC | 2022-08-12 | 9.1 | 3.5 | above |
| Odell Beckham Jr., WR, BAL | 2023-04-09 | 6.7 | 1.1 | above |
| Tee Higgins, WR, CIN | 2024-02-28 | 8.5 | 3.3 | above |
| Russell Wilson, QB, PIT | 2024-03-15 | 0.5 | 14.0 | below |
| Teddy Bridgewater, QB, MIA | 2022-03-12 | 3.1 | 14.3 | below |
| Marcus Mariota, QB, PHI | 2023-03-17 | 2.2 | 10.3 | below |
| Terrell Edmunds, DB, PIT | 2022-04-17 | 1.2 | 8.5 | below |
| Devin White, LB, PHI | 2024-03-19 | 1.6 | 8.7 | below |
| Connor Williams, OL, MIA | 2022-03-10 | 3.4 | 10.3 | below |
| Jake Browning, QB, CIN | 2024-02-28 | 0.4 | 6.6 | below |

Read the bottom half with care: Wilson's old team was still paying him, and Browning's deal was a tender, not a market price. The forecaster knows neither.

## The ladder
| Rung | Method | Against the rung below | Carried forward |
|---|---|---|---|
| 0 | Aging's saved forecast (A); five closest players (B) | | |
| 1 | A: aging plus pay, a straight line. B: a plain line | A ships. B's line loses to comparables by 53% | price isn't a straight line in last deal |
| 2 | B: trees, ten fits | +28% over comparables | career snaps tie and are dropped |
| 3 | Star correction on B | cuts the big-deal miss | flagged small |

## Where it misses
- **B:** quarterbacks (error 2.9 cap points against 0.6-1.1 elsewhere); the top 2% of deals carry 57% of all squared error; mid-season deals (377) are priced 0.15 points high with error 1.43; 2021, when the cap fell.
- **A:** offensive linemen's range is too narrow. A still can't tell an undated new deal from none (20-30% of new deals on the eve).

## The case against
1. **Teams choose when guarantees end.** A team that expects decline guarantees less and ends it sooner. The gate matches on age, pay, two seasons of snaps and value, and survives adding deal year and share guaranteed, but the team's private view isn't in any column. "Used up" is our estimate from cash paid, not the contract's terms, and the pre-trend check covers one season.
2. **A is four times the size we bet.** Aging's 3-point bias on veterans does some of it, which is why the bar is aging refit without pay. Some may be depth chart and starter status that pay stands in for. We did not retrain aging with pay inside it.
3. **The contract source is a present-day snapshot.** If OverTheCap revises old rows (shortens a cut player's deal, drops one that never counted), pay would carry hindsight, and no check of ours can see it. One probe found none: new signers never play 28% of the time, against 27% for older deals.
4. **The eve gain grows with dating coverage** and is partly knowing who has a contract at all (players with none play no snaps 80% of the time).
5. **B's large gain over the line** says the line is a weak rival (it loses to comparables), so the number to quote is the 28%.
6. **One change after a score** (below).

## Changes after a score
- **The star part's WAR rank** was among that year's signers, who aren't known until signing is over. Now among all players at the position. Big-deal miss after the correction 2.039 to 2.038 (full B) and 2.129 to 2.117 (shipped): no verdict moved. Old numbers: `results/*_cohort_rank.json`.
- **Added reads, no verdict changed:** the gate with deal year and guarantee share matched, A beside a fuller line, the H327 forecast test.
- **Before any score** (in BETS.md): A must also beat aging refit without pay.

## The vault
Closed. The code is frozen at this commit. On the CEO's word, from `pcf/` on the machine holding the data:

```powershell
$env:PYTHONPATH='src'; uv run python projects/team-capital/vault.py --the-ceo-says-open
```

It refuses a second run. `--dry` runs the same code on 2024 and reproduces the numbers above. Odds, written now: March A beats the refit line 90%, the eve beats March 85%, B beats comparables and the line 97% (each: 90% interval above zero on 2025).

## Pitfalls
- A gain against a saved forecast can be a refit in disguise. Always score the refit without the new input too.
- A planted check on the real rows, not just on random numbers, found that.
- A rank "among this year's signers" is hindsight.

## Not looked at
Rookies, re-signing chances, coaches' and front offices' habits, weekly use, aging retrained with pay, mid-season forecasts, I1144 (waits for 2025+ deals). I1080-I1089 are closed and I1141, I1142, I1081, I1082 graduated before this build.

## Could be improved
1. Date more deals (another free transaction source).
2. Give `aging` the pay column and re-walk it, so the veterans' bias is fixed at the source.
3. A price range that widens with the cap's change.

## Don't redo
Guaranteed money left beside pay (F1363); investment behind a slipping veteran as a forecast input (F1371).

## Interface card
| | |
|---|---|
| **Inputs** | `contract` (signed, terms), `cap_year`, `transaction`, `draft_pick`, `player_game`, `game`; `war` 7; `aging/next_share` 1 |
| **Outputs** | `outputs/team-capital/snap_pay/<run_id>/`: `snap_share_next_season_march` and `_eve`, mean, q10, q50, q90, veterans 2018-2024. `outputs/team-capital/fair_price/<run_id>/`: `next_deal_cap_pct`, mean only, 2020-2024 |
| **Level of detail** | player-season |
| **Cadence** | offseason_events |
| **Known at** | 1 March (March rows and prices); the first kickoff (eve rows) |
| **How to use it** | For veterans, A in place of aging's next-season snap share. B to read, and later `dynasty-values`; it prices a deal if one is signed. Not for bets |
| **Feeds** | nothing yet; candidates `fantasy-projections`, `dynasty-values`, `team-intent` |

**Live use needs:** aging's forecasts for the coming season (it reads to 2024), and this build's run for that year.

## Open questions for the CEO
1. H327 reads as held but adds nothing to the forecast. Close it that way?
2. Open the 2025 vault?
3. When a team's guaranteed money is used up, do you believe the money was protecting him, or that the team planned to move on when it wrote the deal?
