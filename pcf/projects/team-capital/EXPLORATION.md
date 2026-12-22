# team-capital: exploration (2026-12-22)

> Scripts and outputs in [`explore/`](explore/) (`s01` to `s10`, each with its `.txt`). Pass rules are from `HUNCHES.md` and `IDEAS.md`, applied as written; where one could not be, the nearest version is a labelled stand-in. Fits use earlier seasons only. 2025 was not touched (no 2025 result, no 2025 deal forecast). Saved panels are in `$PCF_DATA_DIR/interim/team-capital/`, not in git. Hunch verdicts below are **proposals**; only the CEO closes hunches.

## Read this first: the strategy chat's review (2026-12-22)

Checks in [`explore/s11_review.py`](explore/s11_review.py). Where this section and the text below disagree, this section stands.

1. **"The role sets the price" (I1080) doesn't hold.** It was tested beside our own value number, position, age and WAR's plays. That number nearly loses receivers, and the baseline never saw how much he played by position. Role added beside a fuller baseline:

   | Baseline | Its R² (trees) | Role adds, trees | Role adds, ridge |
   |---|---|---|---|
   | Our value and plays (as tested) | 0.595 | +6.1% (3.9 to 8.2) | +8.7% (6.9 to 10.8) |
   | + draft slot, last deal | 0.662 | +3.5% (1.9 to 5.1) | +4.8% (3.3 to 6.2) |
   | + snaps by position, two seasons of value | 0.694 | **+0.1% (-0.9 to +1.3)** | +3.2% (2.3 to 4.0) |
   | + box score | **0.707** | **-0.1% (-0.8 to +0.7)** | +1.8% (1.3 to 2.4) |

   Ridge keeps a little because it can't bend; the trees already have it. The shuffled copies couldn't catch this: they break the role's link to playing time as well.
2. **The "ceiling" of 70% isn't one.** Snaps and box scores alone reach 0.707 without hindsight.
3. **Teams pay for what repeats (I1081) holds, and they're about right to.** Pay weighs the repeating part 2.0 times the surprise; next season's value supports 1.6 (1.41 to 1.82).
4. **H289's plain twin has something small and steady.** On all veterans, pay adds +1.9% (0.7 to 3.1) to our value's forecast of next season, +1.3% (0.3 to 2.2) with last season's snaps in, and +1.0% (0.1 to 1.9) among those who played. All four seasons are positive each time. It isn't larger where we disagree most (+1.4%, -1.8 to +4.4), which was the hunch. Seen after the result, so it needs its own test.
5. **"Pay below our value, +10.9%"** is one of about a dozen splits, chosen after seeing them. A lead only.
6. **Go, for a smaller expert.** The case for a price forecaster rested on I1080. What's left that helps the field is item 4: pay as a second opinion on a veteran, beside our value.
7. **The CEO's direction, given after this review (2026-12-22): both halves,** pay as a second opinion and a contract forecaster, in one expert. See "The direction" in [`KICKOFF.md`](KICKOFF.md).

## Verdict: go

There is real signal, but not the signal H288 predicted. **The pros' money does not line up with our values player by player (rank r +0.02 without quarterbacks); it lines up with how many players each position has.** What the money does know is *what a player is used for*: role, and the part of last season's value that repeats. Those two ideas held with room to spare, and they feed the forecast of the next deal. They would be the first features for the expert.

1. **H288 passes its number and fails as a test.** Position money shares against value shares: rank r **+0.75** without QBs (90% +0.61 to +0.80), above the 0.7 bar. But W37's planted check showed the test can't tell "money follows value" from "money follows headcount": values shuffled across players inside each season still give **+0.88**. The nearest version that removes headcount (per veteran, not per position group) gives **+0.02** (-0.14 to +0.26). Roles inside positions are not beyond shuffled labels. **Proposed: failed as worded.**
2. **H289 is unclear.** Pay adds **+2.1%** of squared error in the widest fifth of disagreement (90% -2.1 to +6.0): ten times the expected +0.2%, but the interval spans zero, and pay adds just as much outside the widest fifth (+1.9%, +0.9 to +3.0). Pay adds a little everywhere (the F736 pattern), not specifically where we disagree.
3. **Held:** I1080 (role sets price), I1081 (repeating value is paid twice as much). **Held small:** I1082 (winner's curse), I1087 (clusters). **Failed:** I1084, I1085, I1086; I1083 is unclear and probably failed.

**Go**, because a rule of "go unless literally zero signal" is met many times over, and because the expert's job is a forecast of the next deal and of how teams spend. The CEO should know the frame changed: this is not "money is our value, so we have a check". It is "money prices roles and repeatable skill, ignores a lot of what WAR sees (pass rush, linebacker), and pays for slots".

## The noise ceiling (computed before any hunch)

- **Shares across the 14 positions:** split-half rank r is 0.94 for money and 0.97 for value, so the most any money-against-value rank correlation can show is about **0.95**. Year to year the money shares repeat at r 0.97, value shares at 0.80 to 0.84.
- **A veteran's next deal** (cap share, test 2020-2024, 4,523 deals, mean 1.69 cap points, sd 2.58; the top 5% of deals hold 31% of the money): position alone explains **6%**; the obvious input (position, age, last season's value, plays) **39%** with ridge and **60%** with trees (RMSE 1.67 cap points); adding draft slot and the previous deal's cap share **51%** / **66%** (RMSE 1.53). A hindsight oracle (knows the signing-season value, playing time and team) reaches only **70%**, so +0.03 over the strong baseline. Knowing the deal's own length and guarantees reaches 93%, which is nearly the answer. Seeds and row order move R² by 0.002.
- **Last season's deal against the player's previous deal:** r 0.54. Last season's value against the signing-season's: r 0.51.
- **H289's target** (next season's value): last season's value alone gives r 0.59; ours alone R² 0.38; an oracle that knows who plays 0.42. The widest-fifth gain moves by sd 0.86 points just from refitting trees (mean 2.8), so differences under about 2 points there are fit noise.

In plain terms: a veteran's next price is mostly predictable from the obvious things, and **the room left for our measures to add is small**: a few percent of squared error, not tens.

## Raw data audit (`s01`)

54,343 contract rows from OverTheCap (`historical_contracts`); 4,165 exact repeats dropped, leaving 50,178. 14 positions; 3,553 rows (6.5%) have no `gsis_id`; 1,989 kickers, punters and long snappers have no WAR group. Deals by kind: veteran 25,622; practice squad 14,202; undrafted rookie 5,553; drafted rookie 4,801. Veteran deals signed per year 2017-2024 run about 1,650 to 2,080. The median veteran deal is 1 year and 0.4% of the cap; the largest is 24.5%. 2,249 of 12,662 veteran player-years carry two or more deals (a player's cut and re-sign, or a separate franchise tag). About 70% of veteran-deal players join WAR. Rows for 2025 and 2026 exist and are barred.

Ten real rows (player, position, team, year signed, years, value $M, APY $M, guaranteed $M, cap %, type):

| Player | Pos | Team | Year | Yrs | Value | APY | Guar. | Cap % | Type |
|---|---|---|---|---|---|---|---|---|---|
| Patrick Mahomes | QB | KC | 2017 | 4 | 16.4 | 4.1 | 16.4 | 2.5 | rookie |
| Patrick Mahomes | QB | KC | 2020 | 10 | 450.0 | 45.0 | 63.1 | 22.7 | extension |
| Aaron Donald | IDL | LA | 2018 | 6 | 135.0 | 22.5 | 50.0 | 12.7 | extension |
| Aaron Donald | IDL | LA | 2022 | 3 | 95.0 | 31.7 | 46.5 | 15.2 | other |
| Christian McCaffrey | RB | SF | 2020 | 4 | 64.1 | 16.0 | 30.1 | 8.1 | extension |
| Tyreek Hill | WR | MIA | 2022 | 4 | 120.0 | 30.0 | 52.5 | 14.4 | extension |
| Justin Jefferson | WR | MIN | 2024 | 4 | 140.0 | 35.0 | 88.7 | 13.7 | extension |
| Trent Williams | LT | SF | 2021 | 6 | 138.1 | 23.0 | 40.1 | 12.6 | UFA |
| Saquon Barkley | RB | NYG | 2023 | 1 | 10.1 | 10.1 | 10.1 | 4.5 | franchise |
| Travis Kelce | TE | KC | 2020 | 4 | 57.3 | 14.3 | 21.0 | 7.2 | extension |

Checks the rows pass: Mahomes' 2020 deal is 22.7% of the cap (the file's largest deal is 24.5%); two players called Lamar Jackson (a QB and a CB) are told apart only by `gsis_id` (so rows with no id are left out of player tests); a franchise-tag one-year deal and an extension both appear as "veteran". Rookie deals (type "Drafted") are kept out of every veteran-money number and reported apart.

**Choices to state:** money = signed APY of the player's most recent veteran deal in force, for players who played that season (alternatives: all alive deals; the cap table's actual cap number, "what it became"). Value = the positive part of WAR's sized `forward_points` (F742), divided by 35.9 for wins, assigned to the 14 positions through each player's contract position. WAR covers 2017-2024. `LAR` is mapped to `LA`; multi-team rows ("NYJ/GB") are left out of mover and team tests.

## The hunches

| Hunch | CEO | Claude | Result | Proposed verdict |
|---|---|---|---|---|
| **H288** money by position and role tracks our value | 30% | 35% | Rule as written: rank r **+0.75** without QB (+0.61 to +0.80), seasons +.76 +.51 +.69 +.75 +.72 +.65 +.65 +.38; **roles inside positions not beyond shuffled labels** (+0.93 vs +0.92). Planted check: nothing planted still gives **+0.88**. Per veteran: **+0.02** (-0.14 to +0.26); with QB +0.22 (+0.07 to +0.41) | **failed** as worded. Real?: money follows headcount, not value per player. Pays?: n/a |
| **H289** where pay and value disagree, we're missing something | 55% | 45% | Widest fifth, ridge **+2.11%** (-2.08 to +5.99; seasons +6.1, -4.2, +4.0, +3.4); trees +3.90% (-1.93 to +9.19); the other four fifths +1.88% (+0.86 to +2.97) | **unclear**, not meeting the rule (interval spans zero). Real?: a small piece of pay's information is not in our value. Pays?: it is as large outside the disagreement |

### H288 in detail (`s03`, `s03b`)

- **By the rule's design** (shares across 14 positions, 2017-2024, veteran money of players who played): without QB **+0.75** (90% +0.61 to +0.80), mean of the eight seasons +0.64, the last season +0.38. With QB +0.78. Variants: net value +0.72, unsized +0.62, all alive deals +0.73, cap table +0.77. Rookie-deal money share against value: +0.79 without QB. The number clears 0.7.
- **The planted check on this very test (W37):** planted mixes recover their known values (1.0 found 1.00; 0.7 found 0.90 against 0.90 known; 0.4 found 0.56 against 0.56; 0.0 found 0.12 against 0.12), so the code is right. But with **nothing planted** (values shuffled across players within a season, which keeps each position's headcount), the correlation is **+0.88** (95th pct +0.93). A position with more players holds more of both money and value. The observed +0.75 is *below* what headcount alone gives. Permuting the 13 positions' value shares gives mean 0.00 (95th pct +0.47), so the pass rule's "beyond shuffled copies" is satisfied only if the shuffle is of positions; it is not if the shuffle keeps headcount. **This test cannot say whether money follows value.**
- **Nearest version, labelled a stand-in** (per veteran: mean pay and mean value of one player at each position, so headcount drops out; planted checks pass, 1.0 found 0.97, 0.7 found 0.84 against 0.87, 0.4 found 0.44 against 0.47, nothing planted +0.01 with 95th pct +0.49): without QB **+0.02** (-0.14 to +0.26), seasons +.36 +.50 +.05 -.27 -.20 +.04 -.05 -.18.
- **Per veteran** (pay in $M, value in WAR): QB 13.2 and 0.28; left tackle 7.6 and 0.06; edge 5.8 and **0.25**; right tackle 5.1 and 0.04; wide receiver 5.05 and **0.04** (value rank 12); interior line 4.4 and 0.12; cornerback 3.9 and **0.04** (rank 14); tight end 3.6 and 0.10; linebacker 3.35 and 0.09; running back 2.8 and 0.07.
- **Share of money against share of value** (%): QB 12.6 / 12.0; WR **12.5 / 5.4**; ED 11.7 / **27.2**; IDL 11.4 / 14.0; CB **9.3 / 4.5**; LB 7.1 / 10.1; S 7.0 / 3.9; LT 6.0 / 2.2; TE 5.0 / 6.3; RB 4.1 / 7.2; RT 4.0 / 1.7; C, RG, LG 3.2 / 2.0, 3.1 / 1.6, 3.0 / 1.8.
- **Roles:** on shares, observed +0.93 against shuffled +0.92 (95th pct +1.00), not beyond. Per veteran +0.88 against shuffled 95th pct +0.82, but with only four position groups of two to four roles it is a weak check (the planted version gives +0.80 with its copy's 95th pct at +0.86). Inside a position the money does see roles: pass rushers earn **$12.2M against $4.0M** for run defenders on the line; the outside-receiver role about $6.8M.
- **Rookie deals** are left out of the money and reported apart as required: their share of money against value is +0.79 without QB, mostly the draft's slot prices times roster counts.

### H289 in detail (`s06`)

Rows: 3,018 player-seasons 2019-2024 with a deal signed before the season (an earlier signing year: **a stand-in**, same-year signings were not dated by the transactions log); test 2021-2024; widest fifth = 606 rows, 375 scored.
- Pay added beside our value, widest fifth: ridge **+2.11%** (-2.08 to +5.99); trees +3.90% (-1.93 to +9.19). By season (ridge) +6.1, -4.2, +4.0, +3.4.
- All rows +1.92% (+0.73 to +3.09), by season +2.6, +2.2, +1.9, +0.9. **The other four fifths +1.88% (+0.86 to +2.97)**: pay adds as much where we agree.
- Pay above our value: -0.31% (-4.82 to +4.25). Pay **below** our value: **+10.87% (+2.59 to +20.01)**: the pros know something the numbers don't about players they pay *less* than we value. We did not look into who they are.
- By position (ridge, widest fifth): QB +21 (n 12), RB +12, DL **+9.5 (+0.6 to +15.9)**, TE +5.7, WR +4.6, OL +0.3, DB -10.5, LB -14.5. Without QB +1.57% (-2.43 to +5.87). Only players who played in the season: +1.26% (-2.84 to +5.07).
- **Planted checks:** shuffled pay gives -0.12% on average (range -0.77 to +0.23); a planted +0.1 is found as 8.2% against about 5.6% expected, +0.2 as 16.7% against about 16.2%; a planted effect on shuffled pay is lost.

## The ideas (kickoff order), each beside the obvious input

Gains are in % of squared error removed, held-out signing years 2020-2024, player-clustered 90% intervals; "ridge" and "trees" are two fits (trees are stronger, so a gain that survives both is more believable).

| Idea | Claude | Expected | Found | Verdict |
|---|---|---|---|---|
| **I1080** role sets price | 65% | +3% (0.5 to 7) | ridge **+8.7%** (+6.9 to +10.8); trees +6.1% (+3.9 to +8.2). Beside the strong base (draft slot, previous deal) ridge +4.8% (+3.4 to +6.3), trees +3.5% (+1.9 to +5.1) | **held**. Real: yes. Pays: yes, every year but one |
| **I1081** teams pay for what repeats | 55% | ratio 1.5 (0.8 to 3) | ratio **2.0** (90% 1.85 to 2.26); every season 0.9 to 1.1 against 0.45 to 0.55 per unit | **held** |
| **I1087** clusters (exploratory) | 35% | +0.7% (-0.7 to +2.5) | ridge **+3.65%** (+2.60 to +4.98), trees +1.07% (+0.22 to +1.96); beside the strong base ridge +2.0%, trees +0.3% (-0.25 to +0.82) | **held by the letter, small**. Real: weak |
| **I1082** winner's curse | 55% | -0.10 sd (-0.25 to +0.05) | **-0.062 sd** (-0.094 to -0.024) | **held, small** |
| **I1083** all the capital | 50% | +0.10 r (-0.10 to +0.30) | **+0.038** (+0.012 to +0.075) | **unclear, probably failed** |
| **I1084** money in the room | 35% | +0.7% (-0.7 to +2.5) | offense **-3.92%** (-7.36 to -0.61); defense -0.90% (-5.65 to +3.89) | **failed** |
| **I1085** front office type | 45% | r +0.10 (-0.03 to +0.25) | **-0.042** (-0.086 to -0.000) | **failed** |
| **I1086** money arrives late | 30% | slope 0.2 (-0.2 to +0.7) | forward **-0.31**, backward +0.30 at one year | **failed** (sign reversed) |

### I1080: the role sets the price (`s07_i1080`)
Role added beside position, age, last season's production and plays. Ridge **+8.72%**, by year 2020 +8.0, 2021 +5.9, 2022 +12.7, 2023 +4.8, 2024 +11.2. Trees +6.06% (+3.89 to +8.18), with 2020 at -1.0. The real gain beats **19 of 19** shuffled-role ridge copies (their mean -0.32, best -0.02) and 6 of 6 tree copies. **Planted +1.0 on pass rushers: lift +1.04**, and the shuffled data gives -0.44%. Only for players who have roles (79% of deals): ridge +19.3%, trees +11.4%. The biggest effects are in cap points of mean miss: pass-rusher edge **+0.42**, outside wide receiver **+0.56**, outside tight end +0.36, slot safety +0.52, slot receiver **-0.58**. This is the largest thing this exploration found: **jobs, not positions, are priced**. Quarterbacks and linemen have no role labels, so the gain is likely higher once they do.

### I1081: teams pay for what repeats (`s07_i1081`)
Last season's value is split into A (what the seasons before last predict of it; fit through the season before last, so nothing from last season leaks) and U (the surprise). Pay relative to the position-year mean, one sd of value: **A +1.03, U +0.51**, difference +0.525 (+0.440 to +0.619), ratio **2.04** (1.85 to 2.26). Without QB 2.05. By season: A 1.05, 1.10, 0.99, 0.92, 1.14; U 0.54, 0.45, 0.55, 0.49, 0.50. In cap points without QB A +1.72, U +0.88. Every group agrees (receivers 0.88 gap, linemen 0.30). Adding A beside last season's value improves the forecast of the deal by **+4.64%** (ridge, +2.97 to +6.08) and +6.20% (trees, +3.22 to +9.04). **Planted:** equal pay for A and U gives ratio 0.99; a planted 1.5x gives 1.49; 3x gives 3.01.
Caveat: A is partly "this player had a long record", so the finding is also "teams pay for a track record". Whether our values should do that is a design call, not a result.

### I1087: clusters (`s07`, `s07b`)
Clusters are fit once per step on earlier deals (K=10, k-means on the six role coordinates, age, value, plays) and label every row with that fit; the first version refit each year and mislabelled train against test (a spurious -2.5%; the planted check caught it). Real gain beside position, age, value, plays and the **named roles**: ridge **+3.65%** (+2.60 to +4.98, years 0.3 to 6.0), beats **19 of 19** shuffled copies (mean -0.28, best -0.04); trees +1.07% (+0.22 to +1.96), beats 5 of 5. But beside the named roles **plus the six raw coordinates** the gain is ridge **+1.67%** and trees **-0.27%** (-0.82 to +0.24): trees get the same information without clusters. More clusters give more gain (K=6 +1.87%, K=14 +7.98%), a sign of flexibility. The clusters mostly split by position, plus one "stars" cluster (edge, safety and interior line, pay 4.9, value z +1.87). **Planted check passed on the second try** (`s07b`): the first plant went on a cluster that was mostly one position, which the baseline's position dummies already carried (lift +0.03). Planted on a cluster that cuts across positions (92 members in 2024), the lift for members was +1.04 for a planted +1.0 and +1.56 for +2.0 against 0.86 and 1.71 expected from the position-aware baseline (real members' lift +0.53 at zero planted, so the planted increments are +0.51 and +1.03, about 60% of expected: **it under-recovers**); shuffled labels give -0.1 to -0.2%. **Verdict: small and mostly nonlinearity in the role coordinates, not a new market structure.**

### I1082: winner's curse (`s07_i1082`)
4,929 veteran deals 2018-2023 (2,678 movers, 2,251 re-signed). A mover plays **-0.062 sd of value** worse in the next season than a re-signed player of the same pay, age, last-season value and plays (90% -0.094 to -0.024); without QB -0.061 (-0.097 to -0.031); only those who played in the signing season -0.074. On deals of 1% of the cap or more -0.069 (-0.149 to +0.012); **3% or more -0.030 (-0.183 to +0.145)**: the stars' curse is not seen. By signing year -0.16, +0.01, -0.24, -0.05, +0.10, -0.09: two years near zero or positive. Raw gap (no controls) -0.227 against -0.062; matched on position and pay quintile -0.096. Shuffled mover labels inside position-year give mean +0.003, 5th to 95th pct -0.029 to +0.033; the planted extra -0.10 and -0.25 are found at -0.162 and -0.312 (exactly the real plus the planted). **Real?** Yes, small. **Pays?** As a feature, only a hint: a couple of percent of a sd.

### I1083: all the capital (`s08`)
Without QB, rank correlation with value: cash only +0.62, cash plus picks +0.66, picks alone +0.70; difference **+0.038** (90% +0.012 to +0.075). By season +0.01, +0.04, **+0.18**, +0.01, +0.01, +0.01, +0.02, +0.04: 2019 carries most of it. With QB +0.043. Only 37% of draft picks match a contract position. Pick prices from the isotonic rookie-deal curve in cap points: pick 1 6.5, 10 2.7, 32 1.4, 64 0.64, 100 0.53, 200 0.43. **The headcount trap again:** a "value" that is only the number of players gives cash +0.85 and cash plus picks +0.89 (a gain of +0.04), and the permuted-picks null has mean -0.037 and 95th pct +0.071, so +0.038 is not outside it. Planted: a value built from cash+picks gives +0.007 and from cash only -0.007, so the test would see it. Under the H288 problem, the result can't be told from headcount.

### I1084: money in the room (`s09`)
192 team-seasons per side, test 2021-2024. Offense: obvious input (last season plus WAR's week-1 projection) R² 0.130; cap shares added **-3.92%** (-7.36 to -0.61); per unit (QB, RB, receivers, line) -0.9, -1.9, -0.5, -0.1, with the real beating only 52 of 100 shuffled copies. Defense: R² -0.032 for the obvious input; shares added -0.90% (-5.65 to +3.89); per unit rush -1.06, linebackers +0.71, secondary -0.05 (the real beats 97 of 100 shuffled but is still negative). Planted: defense recovered (+0.02 gives +11.5% against about 9.1 expected); offense under-recovered (+0.02 gives about +2 against ~5 expected, interval wide). **The second outcome (margin beside Elo) was not reached.**

### I1085: front office type (`s08`)
New deals only. Lag-1 r **-0.042** (n 2,304; teams resampled -0.086 to -0.000); shuffled teams mean +0.004, 95th pct +0.043. Lag 2 -0.025. After taking out the team's existing stock in the group: +0.037 (shuffled 95th pct +0.041). By group QB -.09, RB -.03, WR -.09, TE -.11, OL -.08, DL 0.00, LB +.03, DB +.01. Planted checks recover (a team type of sd 0.03 found as +0.071; 0.06 as +0.299, as the formula says); with teams shuffled +0.006. **A team that signed a lot at a position avoids doing it the next year.** Real as a pattern; it is the opposite of the idea.

### I1086: money arrives late (`s08`)
2017-2024 only (value is from WAR), so this is **a stand-in for "2011 on"**. Forward slopes (change in value share against the later change in new-deal share) are negative; backward positive. One year: forward -0.310 (r -0.44, n 84, 90% -0.429 to -0.131), backward +0.295 (r +0.40). Two years -0.083 / +0.097. Three years -0.171 / +0.094 (without QB -0.116). **Money moves with value in the same year and then gives it back**: a position that gets more important gets more money this year, then fewer. A planted +0.2 was recovered as +0.27; the shuffled null has mean -0.012 and 95th pct +0.166.

## Are the new measures consistent? (`s10`)

The shared tool splits a measure by game weeks; ours are per player-season or team-season with no weekly version, so **only the season-to-season half was run**, with its same 90% interval.
- **Per-veteran gap between pay rank and value rank:** r **+0.42** (+0.41 to +0.44), n 5,177 → trait. But caution: pay itself repeats at r **+0.89** because one contract lasts years, so most of this is the same deal counted twice. Our value alone repeats at +0.57.
- **A team's share of veteran money by unit** repeats at: QB +0.65, RB +0.50, WR +0.51, TE +0.46, OL +0.53, DL +0.56, LB +0.56, DB +0.73 (all trait; same caution: contracts persist).
- **The share of money signed this season** (I1086's measure): r +0.20 (+0.10 to +0.31) → a weak trait.
- **Role premium, A/U split, I1087 clusters:** not run (the role premium and A/U have no per-team or weekly version; the clusters are labels, not numbers). Listed as not reached.

## The case against

1. **The headline correlation is headcount.** H288's +0.75 and I1083's gain would both have been found if money knew nothing about value. We found out only because the planted check was run on the null as well as on the effect (W37). Every later share-based test here reads against that.
2. **Our value (WAR) and the market disagree about whole positions**, and we don't yet know which is wrong. WAR gives edge 27% of value against 12% of money, and receivers 5% against 12.5%. Per veteran, a receiver is paid $5.05M for 0.04 WAR; an edge $5.8M for 0.25. That could mean the market overpays receivers (and pays for slots, scarcity and the passing game), or WAR undervalues receivers. H289's "pay adds more where we disagree" was not seen, so the data can't tell us.
3. **The two held ideas are both about pay and nothing else**: role and track record forecast *what teams pay*. That is useful to the expert (pricing) but not proof of better player values. I1080 and I1081 need to be re-tested beside every feature the team-capital model will use.
4. **Small samples:** 84 position-years for I1086, 192 team-seasons for I1084, 12 quarterbacks in H289's widest fifth. Quarterback-heavy results swing a position-level number.
5. **Stand-ins:** same-year signings were not dated (I used the earlier-year rule), 2011-2016 not used for I1086, the margin-beside-Elo outcome not run, no role labels for QB and OL (21% of deals).
6. **The 2025 vault is untouched.** Nothing here was fit on or tested against it.

## What we expect (the frame: the home appraiser's second opinion)

**Matched:**
- **Quarterbacks on top.** Per-veteran pay is $13.2M against $7.6M for the next position, and their share of money (12.6%) matches their share of value (12.0%).
- **Tackle, edge and receiver over guard, safety and back**, in pay: LT 7.6, ED 5.8, RT 5.1, WR 5.05 against RB 2.8 and LB 3.35 per veteran.

**Went against it:**
- **We expected the two to disagree most on receivers and linemen.** They disagree most on **receivers and cornerbacks** (money 12.5% and 9.3% of the total against 5.4% and 4.5% of value) and on **edge** (11.7% money, 27.2% value), where WAR sees more than the market pays. Linemen are small on both. The disagreement is in the pass game, not the line.
- **We expected money to know a little about players with few games.** We saw **no** evidence here: the H289 result is no larger for those who played little, and "only players who played" removes some of the effect (+1.26% against +2.11%), so the gain is not from the low-workload players. Not tested directly as written; the nearest is "pay below our value", where pay adds +10.9%: the market knows more about players it pays less than we do, but those are not the low-playing-time ones specifically.
- **We expected money to follow value.** It follows **headcount** (shares) and, per veteran, nothing at all (+0.02). What it does follow is **role** and **track record**.
- **Money arrives with value or on the same year, not after it** (I1086); the market is not slow, it overreacts and gives some back.
- **The market is not a second opinion on what happens on the field.** Pay added to our value helps the forecast of next season's value by +1.9% *everywhere*, so it knows a little about next season, not specifically where we are blind (F736 again).

## Proposed hunch verdicts (for the CEO; nothing written into `HUNCHES.md`)

- **H288: failed as worded.** The number passes (+0.75 ≥ 0.7 without QB), the roles half does not, and the planted check says the test cannot tell money-follows-value from headcount. Per veteran +0.02. The football read: money tracks how many people play a position, not how much each is worth to us.
- **H289: unclear.** +2.1% (-2.1 to +6.0) in the widest fifth against an expected +0.2%, with pay adding just as much outside it. The CEO's hunch that "the pros aren't all making mistakes" is half right: pay carries a little real information, evenly spread.

## New ideas and findings (no ids; the strategy chat numbers them)

**Ideas**
- Position money follows **headcount**, so any test of "money tracks value" at the position level needs a headcount-preserving null (this is a **method** worth adding to the playbook, with W37).
- A **role-aware pricing model**: per-veteran deal forecast with role, repeatable-part A and the draft slot; go for QB and OL role labels first.
- **Underpaid players** (pay below our value) are where pay adds most (+10.9%): a screen for "what the market sees that we don't" there, rather than in the widest fifth.
- Money **moves with value in the same year and then reverts**: a test of whether the market overreacts.
- **Teams avoid repeating** their last year's position spending (r -0.04): a team-level "balance" prior.
- **A track record premium:** pay for A against U is 2:1; a test of whether a one-season fluke is paid like a three-season record at the team level.
- **Gain from role is largest for slot receivers and pass rushers**: test whether roles give the same gain for forecasting *next season's* value, not just price.

**Findings (for the CEO's table once settled)**
- Position money share and value share correlate +0.75 without QBs, **but** shuffled values give +0.88, and per veteran +0.02.
- Pass rushers earn $12.2M against $4.0M for run defenders on the line.
- A veteran's next deal is 6% predictable from position alone, 60% with the obvious input, 70% with hindsight.
- A mover plays 0.06 sd worse than a re-signed player of the same pay.
- The market pays 2x as much for the part of last season's value that earlier seasons predicted.

## Not reached, and why

- **I1084's second outcome** (margin beside Elo; history is in `outputs/elo/margin/*/history.parquet`): time box.
- **Same-year signings dated by the transactions log** (used earlier-year signings only: a stand-in for H289).
- **I1086 for 2011-2016:** WAR starts in 2017; a free source for earlier value would be needed.
- **Consistency by game-week** for the new measures (not defined for them), and **I1087 clusters, role premium and A/U split** (not run).
- **Role labels for QB and OL** (no roles exist for them), so H288's role half and I1080 are tested on 79% of deals.
- **I1083's picks** are matched to a position for only 37% of picks; a free draft-position source would fix this.
- **A forecast of the deal beyond the obvious inputs** (the next step for the brief); none of this touches the 2025 vault.

## Go

**Go**, with the brief built around what held: **a forecast of a veteran's next deal and of where teams spend**, with role (I1080) and the repeatable part of value (I1081) as the first features, beside the strong baseline (R² 0.66 with trees; the hindsight oracle caps at 0.70, so the room is a few percent). Drop I1084, I1085, I1086 and treat I1083 as headcount. Keep H289's "pay below our value" as the first place to look for what the market knows that we don't.
