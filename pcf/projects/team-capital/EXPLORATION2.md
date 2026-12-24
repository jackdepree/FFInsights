# team-capital: second look (2026-12-23)

> Run as [`PLAN2.md`](PLAN2.md) sets out. Scripts `explore/s20` to `s27`, each with its saved `.txt`. Intervals are 90% unless said, resampling players. Fits use earlier seasons only. No 2025 result and no 2025 deal was used. New panels are in `$PCF_DATA_DIR/interim/team-capital/` (`s20_*`, `s24_b.pkl`). H290's verdict is a **proposal**; only the CEO closes it.

## In short

- **Teams overpaying corners (H290): not shown, proposed failed.** All three parts fail. Corners' raw value number does jump around more, but it is a noisy stat, and measured against what it could repeat the gap is not clear. Corners' playing time is, if anything, **steadier** than average. A dollar at corner does not buy the least.
- **Pay is a second opinion on playing time.** It improved the next-season snap forecast in 2014-2017, seasons the first look never used. About 6% less squared error beside the strongest baseline; mostly cheap deals.
- **Teams play the contract, or know more than we do.** Of two matched veterans the higher paid gets more snaps than his play that season earns. Which of the two readings is right can't be told.
- **The contract forecaster (B)** explains 72% of the next deal's size. It misses stars low by about 2.2 cap points.
- **Go for A** (pay as a second opinion). **Go for B** as a small, simple forecaster.

| Bet | Claim | Odds | Expected | Result | Verdict |
|---|---|---|---|---|---|
| H290 | Teams overpay corners because corners swing | CEO 40%, Claude 20% | | All three parts fail | **failed** (proposed) |
| I1088 | Steadier positions give more per dollar | 40% | r +0.25 (-0.25 to +0.65) | r +0.13 on value (-0.23 to +0.49); r -0.68 on snaps | **failed** |
| I1089 | The surprise in a deal helps next season, and goes stale | 45% both, 60% adds | +0.8% | +1.4% on snaps (0.0 to 2.5), nothing clear on value; stale with trees only | **unclear** |
| I1140 | Wear shows in the price | 35% | +0.4% | +3.7% (0.4 to 7.0) | **held by the rule, fragile** |
| I1141 | Pay is a second opinion in unseen seasons | 75% | +3% | +13.0% as written; +5.8% beside the strongest baseline | **held** |
| I1142 | Teams play the contract | 45% | +2 points | +7.1 points of snaps per sd of pay (5.6 to 8.7) | **held**; why can't be told |

**Against what we expected** (the used-car lot). As expected: price is mostly predictable, and the surprise says only a little. Against it: pay told us more about playing time than expected, and the stale part of the surprise is not solid.

## H290, part by part

### Part 1: are corners less steady? **Fails**

Judged on the season-to-season repeat as a share of its ceiling (how well the number agrees with itself on odd and even weeks). Players with half their side's snaps in 8 or more games, both seasons.

| Number | Corner repeat | Its ceiling | Share | Corner less others, share | Raw repeat gap |
|---|---|---|---|---|---|
| Value a snap (2016-24, 476 pairs) | 0.15 | 0.29 | 0.51 | **-0.11** (-0.45 to +0.33) | -0.15 (-0.23 to -0.07) |
| Snap share (2013-24, 636 pairs) | 0.54 | 0.87 | 0.61 | +0.10 (-0.04 to +0.20) | +0.13 (+0.05 to +0.21) |

- **The judged gap on value is not clear.** It points the CEO's way, but this data could only show a gap of about 0.63 of the ceiling with 80% power. So "not shown", not "shown equal".
- **The raw gap is real and is mostly the stat.** Corner's ceiling is 0.29: even within one season the number agrees poorly with itself.
- **Without quarterbacks:** -0.09 on value; on snap share corners are clearly steadier (+0.15, +0.05 to +0.24).
- **By position, share of ceiling on value:** LG .31, IDL .36, RT .46, RB .50, **CB .51**, LT .54, RG .54, C .54, LB .55, ED .67, S .67, QB .77, TE 1.04, WR 1.12.
- **Corners' own numbers (2018-24, against safeties and linebackers):**

| Number | Corner share of ceiling | Gap, share | Gap, raw |
|---|---|---|---|
| Targets a coverage snap | 0.60 | -0.05 (-0.30 to +0.21) | -0.12 (-0.24 to +0.01) |
| Catch rate allowed | 0.74 | +0.23 (-0.49 to +1.53) | +0.24 (+0.12 to +0.36) |
| Yards a target | 0.35 | -0.61 (-1.34 to +0.53) | -0.09 (-0.19 to +0.03) |

- **Season by season, corner less others** (share of ceiling / raw):
  - Value a snap: 16→17 -.43/-.12, 17→18 -.17/-.21, 18→19 +.16/+.06, 19→20 -.25/-.11, 20→21 -.68/-.37, then raw only (no usable ceiling): -.09, -.27, -.26.
  - Snap share: 13→14 +.15/+.19, +.11/+.10, +.22/+.16, +.06/+.05, +.06/+.08, +.38/+.31, -.03/+.15, -.09/.00, +.26/+.23, +.40/+.30, 23→24 -.05/+.06.

### Part 2: does a dollar buy less at corner? **Fails**

The rise in next season's result for each extra point of the cap, among veterans on a deal signed in an earlier year and still in force. A missed season counts as zero snaps and replacement value. Corner had to be lowest on **both** results.

| Result | Corner slope | Gap to the other 12 non-QB | Positions below corner | Smallest gap we could show |
|---|---|---|---|---|
| Snap share, 2013-24 (874 corner seasons, 432 players) | 0.065 | -0.010 (-0.019 to -0.002) | 4 (IDL, ED, RB, WR) | 0.013 |
| Value, position sd, 2018-24 (555, 324) | 0.104 | +0.003 (-0.028 to +0.036) | 7 | 0.049 |

- **On snaps corner is below average but not lowest** (lowest in 0% of resamples). On value it is average.
- **The top end (deals of 3% of the cap or more):** snaps -0.007 (-0.029 to +0.012), 7 positions below; value -0.058 (-0.143 to +0.028), 4 below.
- **Pay ranked within position:** snaps +0.015, 6 below; value +0.185, 9 below.
- **Snap gap by season:** 2013 -.038, -.030, -.005, +.020, -.021, -.003, -.012, -.003, -.009, -.022, -.018, 2024 -.003.
- **Value gap by season:** 2018 -.049, +.003, +.036, +.023, +.003, -.005, 2024 +.012.
- **Movers and stayers:** corners who changed team buy less snap share than movers elsewhere (-0.023, -0.037 to -0.009; 317 rows); stayers don't (+0.005). On value neither does.
- **Safeties apart:** slope 0.086 on snaps and 0.077 on value (above corner on snaps, below it on value).

### Part 3: is the swing the reason? **Fails**

- On the playing-time outcome corners repeat **more** than average (0.73 against 0.68), so giving them the average repeat widens the gap (-42% closed).
- On value there is no gap to close.
- A second what-if (the line of slope on repeat across the other positions) "closes" 91% on snaps, but that line runs the wrong way for the claim (steadier positions have lower slopes), so it means nothing.

## I1088: steadier positions, more per dollar. **Failed**

Rank correlation across the 13 non-QB positions between how steady the number is and what a cap point buys.

- Value a snap: **+0.13** (-0.23 to +0.49), beats 9 of 19 shuffles; +0.48 was needed.
- Snap share: **-0.68** (-0.85 to -0.47), the opposite direction, beats 0 of 19.
- No single position carries either (leave one out: value -0.10 to +0.24, snaps -0.82 to -0.59).
- With quarterbacks: +0.02 and -0.48. Pay ranked within position: -0.24 and -0.64.

## I1141: pay as a second opinion, 2014-2017. **Held**

Forecast of next season's snap share, with and without pay, for veterans on a deal in force.

**The contracts are thin and change shape:** 384 players in 2013, then 478, 579, 672, 875. Those who played fall from 83% to 54% of the pool, and the median deal from 4.1% of the cap to 1.3%.

| Baseline | R² | Pay adds | 2014 / 15 / 16 / 17 |
|---|---|---|---|
| As written, trees (**the judged fit**) | 0.32 | **+13.0%** (10.6 to 15.4) | +14.6 / +11.4 / +11.1 / +15.0 |
| As written, ridge | 0.26 | +18.2% (15.4 to 21.3) | +19.3 / +17.5 / +17.5 / +18.6 |
| + the season's pay level and pool size, trees | 0.42 | +5.8% (3.5 to 7.9) | +14.2 / +4.2 / -1.6 / +3.6 |
| + games, value, snaps by position, trees | 0.42 | +5.9% (3.8 to 8.1) | +14.6 / +3.7 / -1.0 / +3.7 |

- **Read +6%, not +13%.** Shuffled pay alone "added" +2.6% with ridge as written: the baseline didn't know the season's level. Adding it lifts trees from R² 0.32 to 0.42 and takes out more than half of pay's gain.
- **2014 carries much of it** (+14% against -2% to +4% later).
- **Mostly cheap deals:** under 1% of the cap +20.7% (15.0 to 26.4); 1 to 3% +7.0%; 3% or more +1.0% (-1.7 to +4.1).
- Among those who played the season before: +5.1% (2.9 to 7.5). Corners: +5.2% (-0.9 to +11.9).
- Counting a player's last deal even after it ran out: trees +12.1% (30.3 / 7.4 / -5.6 / 1.5).

## I1142: teams play the contract. **Held; the reason can't be told**

Pairs at one position, matched on age, last season's snaps and value, 2018-2024 (852 pairs; the higher paid earns 4.7% of the cap against 2.5%).

| | The rule's match (852) | Stricter: also the season before's snaps (610) |
|---|---|---|
| Snaps next season, points per sd of pay | **+7.1** (5.6 to 8.7) | +3.8 (1.4 to 5.9) |
| Snaps beyond his play a snap that season | +5.9 (4.3 to 7.5), 375 pairs | +3.0 (0.6 to 5.2), 261 |
| Plays better a snap, sd per sd of pay | +0.10 (0.03 to 0.17) | **+0.02** (-0.08 to +0.12) |

- **By season** (rule's match): 2018 +8.8, +9.9, +4.7, +8.0, +10.2, +5.3, 2024 +2.4.
- **Deals of 3% or more:** +7.3 (5.7 to 8.9).
- **2013-2024, matched without value** (1,974 pairs): +7.2 (6.2 to 8.2).
- **Team knowing, or the contract?** By the plan's test (more snaps **and** better play) the rule's match points to the team knowing. Under the stricter match the better play is gone, and that match could only have shown 0.155 sd. **So it can't be told.**
- **Not cause.** The design that would be: the season a player's guarantees run out. Same player, same team, the money stops binding; if his snaps fall without his play falling, the contract was doing it. Guarantee years would need to be checked in the contract data first.

## B, the price forecaster, and I1140

**B** = the first look's fullest baseline + wear + role, trees, walk-forward. Test signing years 2020-2024, 4,523 deals.

- R² **0.718**, root mean squared error 1.40 cap points, mean miss 0.76. By year: .68, .62, .70, .74, .80.
- **By the size of the real deal** (mean miss, real less forecast): under 1% of the cap -0.37; 1 to 5% -0.12; **5% or more +2.22** (404 deals).
- Role beside baseline + wear: -0.3% (-1.0 to +0.3) with trees. A tie, so **a build should drop it**.

**I1140: wear shows in the price. Held by the rule as written, and fragile.**

| Test (trees unless said) | Wear adds |
|---|---|
| **As judged** (baseline R² 0.707), by year +3.4 / +0.7 / +1.5 / +11.4 / +2.3 | **+3.7%** (0.4 to 7.0) |
| Without 2023 | +1.9% (-1.6 to +4.8) |
| Beside years in the league too | +1.6% (-1.5 to +4.8) |
| Fitted and scored on players who entered 2012 or later (4,302 deals) | +2.0% (-1.1 to +4.8) |
| Ridge (baseline R² 0.676) | +4.4% (2.8 to 6.0); +4.0% to +5.0% in the three variants above |
| Injury listings added too | +3.2% (0.1 to 6.4) |

- **It is playing time, not damage.** Career and last-three-season snaps carry it (+3.7%); games missed +0.6% (-0.9 to +2.0); a back's touches +0.3%.
- **The direction is not "more wear, lower price".** By fifth of career snaps beyond others of his age, trees move the forecast -.03, -.04, -.07, -.04, **+.04**. Ridge lowers it in every fifth, most in the most-worn (-.20). The CEO's "cumulative stress" is not what this shows; "how much a player has been used" is closer.
- Snap counts start in 2012, so career snaps are cut short for 5% of test deals.
- **Splits:** running backs +12.6% (-1.1 to +22.3), corners +9.5% (3.3 to 14.6), age 29 or more -0.8%.

## I1089: the surprise in a deal. **Unclear**

The surprise is the real deal less B's forecast. It is added beside everything B read plus last season's snaps (1,643 veteran seasons, 2021-24). The plan named no single result or fit, so both results and both fits are shown; **stand-in:** judged on the fit with the lower baseline error for each result (trees for snaps, ridge for value).

| Result, fit | All ages | 2021 / 22 / 23 / 24 | One season old | Two | Three+ | Stale (one less older) |
|---|---|---|---|---|---|---|
| Snaps, trees (judged) | **+1.4%** (0.0 to 2.5) | 1.6 / 1.6 / 3.0 / -0.6 | +2.7 | -0.4 | -0.8 | **+3.2** (0.6 to 5.9) |
| Snaps, ridge | +0.4% (-1.1 to +1.8) | -0.3 / 1.1 / 3.0 / -2.1 | +0.8 | +0.5 | -1.9 | +0.9 (-1.6 to +3.7) |
| Value, ridge (judged) | +0.3% (-0.2 to +0.9) | 0.4 / 0.8 / 0.1 / 0.2 | +0.8 | +0.1 | -0.9 | +1.0 (0.1 to 2.1) |
| Value, trees | -0.5% (-1.7 to +0.7) | -0.4 / 0.3 / -0.6 / -1.2 | +0.2 | -1.6 | -0.9 | +1.5 (-0.6 to +3.9) |

- **Adds:** only on snaps with trees, with the low end just above zero. Against a rival that also reads last season's value and age now, snaps trees rise to +1.9% (0.5 to 3.1).
- **Stale:** every fit leans that way and beats at least 18 of 19 shuffles, but the player interval spans zero in two of four.
- **Counting deals that have run out** (6,514 rows), the surprise adds more (+0.7% to +1.8%) and the staleness goes (-0.5, +0.8, -0.2, +1.4; all span zero).

## Planted checks

| Test | Planted effect found? | Nothing planted |
|---|---|---|
| H290 part 1, snap share | Yes, exactly | Near zero (±0.05) |
| H290 part 1, value a snap | Partly: raw -0.194 and -0.203 for -0.188 and -0.225; share -0.256 and -0.286 for -0.235 and -0.364 | Wide (share -0.29 to +0.17) |
| H290 part 2 | Yes, exactly, both results | Around zero |
| H290 part 3 | Gives back 0.029 of 0.033, and 0.044 of 0.051 | (not a test with a null) |
| I1088 | Rank r rises .13/.35/.71/.91 (value), -.68/-.42/.36/.87 (snaps) | Value -0.55 to +0.76; snaps -0.60 to +0.30: little power |
| I1141 | Yes for trees (+3.0 for 3.3; +11.8 for 12.0); ridge about right | Trees -0.2% as written; **ridge +2.6%** (the flaw above) |
| I1142 | Yes, exactly | Mean -0.2 points |
| I1140 | Small effects under-found by trees (+0.5% of 1.1%), large ones about found (+3.5% of 4.3%) | -0.2% to -0.3% |
| I1089, adding | Yes (+0.5% to +3.9% planted) | -0.14% to +0.02% |
| I1089, stale | Planting in one-season deals only raises it in 17 to 19 of 19 | -0.3 to +0.2 on average |

The first I1140 planted check planted on the real wear and didn't read as an added amount; `s24b` repeats it on shuffled wear. I1089's first single-copy check of staleness didn't separate the ages with trees; `s25b` repeats it on 19 copies.

## The deals furthest from B's forecast

"Value" is the rank at the position by that season's value. Snap share is of an average team's snaps, so it can pass 100%. B misses big deals low, so the "above" lists lean to stars.

**Quarterbacks dominate the full list:**

| Signed | Above B (cap %, B's) | What followed |
|---|---|---|
| 2022 | Russell Wilson (23.5 v 12.9), Aaron Rodgers (24.1 v 15.9), Bradley Chubb (10.6 v 2.6) | Wilson 30th then 21st; Rodgers 19th then didn't play; Chubb 8th then 15th of 195 |
| 2023 | Lamar Jackson (23.1 v 11.6), Jalen Hurts (22.7 v 13.5), Joe Burrow (24.5 v 17.4) | Jackson 12th then 1st; Hurts 9th then 16th; Burrow 20th then 3rd |
| 2024 | Jordan Love (21.5 v 10.5), Dak Prescott (23.5 v 16.6), Alim McNeill (9.5 v 3.5) | Love 13th; Prescott 45% of snaps; McNeill 12th of 213 |

| Signed | Below B | What followed |
|---|---|---|
| 2022 | Jimmy Garoppolo (3.4 v 14.8), Teddy Bridgewater (3.1 v 13.3), Terrell Edmunds (1.2 v 7.6) | 55% of snaps then 29%; 13% then none; 80% then 43% |
| 2023 | Edmunds again (0.9 v 8.2), Donovan Smith (1.3 v 8.5), Carson Wentz (0.6 v 7.1) | 43% then 6%; 67% then none; 6% then 3% |
| 2024 | Russell Wilson (0.5 v 9.6), Jake Browning (0.4 v 6.0), Daniel Jones (0.4 v 5.9) | 65%; none; 61% |

**Without quarterbacks:**

| Signed | Above B | Below B |
|---|---|---|
| 2022 | Chubb, Jaire Alexander (10.1 v 3.3; 81% of snaps, 226th of 238, then 40%), A.J. Brown (12.0 v 5.7; 9th then 8th) | Edmunds, Connor Williams (3.4 v 7.6; 7th of 55), Alex Mack (0.5 v 4.5; no snaps) |
| 2023 | Rashan Gary (10.7 v 5.6), Tytus Howard (8.3 v 3.4), Laremy Tunsil (11.1 v 6.2) | Edmunds, Donovan Smith, Leonard Floyd (3.1 v 8.2; 52% then 55%) |
| 2024 | McNeill, Von Miller (7.5 v 2.3; 25% of snaps), Justin Jefferson (13.7 v 9.3; 8th of 228) | Devin White (1.6 v 6.9; 16%), Jamin Davis (0.4 v 4.4; 10%), Laken Tomlinson (0.5 v 4.3; 99%, 58th of 69) |

**The pattern:** cheap deals B thought would be dear mostly lost their jobs. Across all 2022-2024 veteran deals, the fifth furthest below B fell from 58% to 38% of snaps in the signing season; the fifth furthest above went from 49% to 51%.

## The case against

- **H290 "failed" may be weak data, not a false claim.** The judged part 1 could only see a very large gap, and coverage is what free data sees worst. The claim could be true and invisible here. Part 2 is the stronger evidence against: it had the power to see a gap of 0.013 on snaps, and corner was fifth-lowest.
- **Part 2 is not cause.** Teams choose whom to pay, and a slope compares different players.
- **Snap share is partly the contract itself** (I1142). A result that "a dollar buys snaps" is partly teams playing what they paid for, at every position.
- **I1141's gain shrinks each time the baseline improves.** A better one (practice squad, injury status before the season, roster cuts) may take most of the rest. The players pay helps most are cheap ones who may not make the team.
- **I1140 is the likeliest of the "held" results to be wrong:** three reasonable variants tie with trees, one year is large, and the direction is muddled. Ridge's steadier +4% sits on a weaker baseline.
- **Many tables, few pre-named.** Movers' corner gap, running backs' wear gain and the stale result are splits; treat them as leads.

## Choices and stand-ins

- **The ceiling** is the odd/even-week correlation stepped up to a full season (2r / (1 + r)). A share can pass 1 when the ceiling is low.
- **Single-season values were rebuilt** from WAR's own readers, because WAR's saved number for linebackers and backs pools three seasons and would fake steadiness. For the other positions they match WAR's saved number (r 1.000).
- **"A deal signed in an earlier year"** means also still in force, with the variant shown where it matters.
- **Players with no snap-source id** are dropped, not counted as missing.
- **Part 3's what-ifs** are two definitions of "give corners the average repeat"; the plan named none.
- **Added beside what was written:** the season's-level baseline (I1141), the stricter match (I1142), years in the league (I1140), and the checks `s24b` and `s25b`. None changes a pass rule.

## Not reached

- Nothing in PLAN2's seven steps was left out. The guarantees-run-out design is named, not run.

## New findings and ideas (no ids; for the strategy chat)

**Findings**
- Corners' value a snap repeats poorly mostly because the number is noisy within a season (ceiling 0.29).
- Pay's extra information on playing time sits in cheap deals.
- B misses deals of 5% of the cap or more low by 2.2 points.

**Ideas**
- The guarantees-run-out design for I1142.
- B for the top end: a model for deals of 5% or more, or a target in log cap share.
- "Cheaper than B thinks" as a flag for a player about to lose his job (seen in the names; needs its own test beside pay alone).
- A coverage number with a higher ceiling before asking about corners again (more seasons pooled, or targets a snap over two years).
- Movers: do corners who change team lose more snaps than other movers? (seen after the result).

## Go or no-go

- **A, pay as a second opinion: go.** Held on unseen seasons (I1141), matches the first look's +1.3%, and I1142 says the same thing from another side. Build it small: pay beside our value and last season's snaps, with expected gains of a few percent, mostly on cheap veterans. The surprise (I1089) is an input to try beside plain pay, not the design.
- **B, the contract forecaster: go, simple.** It explains most of a deal (R² 0.72) from things known before signing. Drop role (a tie). Keep wear only if it survives the build's checks. State that it can't see star premiums.
