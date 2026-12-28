# Results: PCF WAR (`war`)

**Date:** 2026-12-14 · **Brief:** [BRIEF.md](BRIEF.md) · **MLflow experiment:** `war`, run `a8774897749247efa568f2b4e8a69108` · **Champion:** none registered · **Seasons:** 2016-2024

## In short
**The build shows a gain above VOE, and it is small.** Summed over who plays, last season's player rates add to VOE's projection of each unit's next game (partial r +0.069, 90% +0.049 to +0.087, positive in all 8 seasons). The shipped forecast (gate WAR, rushers' hits and sacks, in-season updating) is off by 0.1600 EPA a play on average against VOE's 0.1606, and removes 0.89% more squared error (+0.39% to +1.36%). The **board** now puts every position on one scale (I831): each player has a **forward value** (what his rating is worth in next games) and a **season value** (credit as it happened), beside VOE's. Defenders are readable; the offensive line is mostly its team's.

**Against the frame** (the brief's "What we expect", W16):
- **Bigger than bet:** +0.069 against a bet of +0.016 (80% -0.01 to +0.05). The earlier seasons (+0.086) were larger than the test seasons (+0.048).
- **"Most for offenses"** held (+0.091 against defense's +0.053), and **the rushers added again** on defense (+0.039).
- **"Should not add at the margin beside Elo"** was half wrong: the offense-minus-defense edge adds beside Elo (+0.051, +0.011 to +0.091), and not beside the closing spread (+0.010, -0.030 to +0.048).
- **Against it:** one currency across positions was reached only for the forward value, and there receivers nearly vanish (see the board).

**Scorecard:** MLflow run above, and `build/report.txt` · **Vault:** not opened · **Versions tried:** 5 full runs (the first void: a bug summed EPA where it should have averaged it; the second lacked the shipped-against-VOE comparison and the contract column in the saved units; the third is the first round; the fourth and fifth are the sizing and the contract prior, the fifth only adding the prior's split by group).

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | pass: +0.069 beats 100 shuffles within week and side (largest +0.033); a planted +0.1 sd effect is found at +0.135 (W37) |
| Calibration and range coverage | pass: unit-game q10-q90 holds 79.1% (every side, season and week band); next-season player ranges hold 78.7% (5,750 pairs, the group-mean prior) |
| Leakage | pass: deleting a week and everything after it changes no projection (2022, weeks 1, 5, 12: 0.0); contracts must be signed before the season; ratings use completed seasons only |
| Earlier seasons (W14) | pass: 2017-19 +0.086 (+0.049 to +0.121), test 2020-24 +0.048 (+0.027 to +0.068) |
| Football sanity (CEO review date) | **flag:** offensive linemen are sorted by team (Baltimore holds four of the top five); receivers' forward value is near zero. Defenders now read like football. CEO review of the sized board pending |
| CEO spot-check (date): what was checked | 2026-12-14: line and defense sizes ([SPOT_CHECK.md](SPOT_CHECK.md)); the scales differ by reader and the board omitted rushers' hits; I831 sized them |

## Hunch verdicts
No new verdicts: H226-H254 closed at the exploration and the brief. What the build adds to them:

| # | Hunch | Verdict (unchanged) | What the build saw |
|---|---|---|---|
| H228 | Bottom-up beats top-down | failed for the next-season design | at the **weekly** gate a bottom-up sum does add, beside VOE and the unit's own rate (+0.069) |
| H237 | Defenders gain the most over VOE | as closed | the gate's gain is larger on offense (+0.091) than defense (+0.053), before the rushers' +0.039 |

## Terms
- **Gate WAR:** WAR's player rates read one way per position group (QB: EPA a dropback; RB, WR, TE: EPA a touch above the group's 25th percentile; OL, DL: one season's plus-minus; LB, DB: three seasons' plus-minus), summed over a unit's expected lineup.
- **WAR (wins above replacement), PCF's:** points above the group's replacement rate over a player's plays, divided by the points a win costs (35.9, fit on team-seasons before 2024).
- **Stabilization point (K):** the plays at which half of a player's rate is expected to hold. **Stabilization grade:** plays / (plays + K).
- **Points a play:** EPA a play, signed so that higher is better for the player on either side of the ball.

## Findings
| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F729 | Last season's per-group player rates, summed over who plays, add to VOE's projection of a unit's next game | partial r +0.069 (+0.049 to +0.087), beyond the unit's last value, season to date and VOE; every season 2017-2024 positive (2018 largest, +0.133) | strong in-sample; suggestive out of sample (walk-forward squared error +0.29%, -0.05 to +0.64) | offense +0.091, defense +0.053; weeks 5-18 +0.071, weeks 1-4 +0.029 (tie) |
| F730 | The rushers' hits and sacks a pass snap add to a defense's next game | partial r +0.039 (+0.016 to +0.064) beside gate WAR; 6 of 8 seasons positive | suggestive: alone it ties out of sample (-0.03%) | DL and LB, defense |
| F731 | The shipped WAR forecast beats VOE's alone, by a little | squared error +0.89% lower (+0.39 to +1.36); mean miss 0.1606 to 0.1600 EPA a play, 2018-2024 walk-forward | strong that it is above zero; the size is tiny | unit-games |
| F732 | Updating player rates in season by stabilization adds after week 4 | partial r +0.057 (+0.031 to +0.078); alone it does not lower walk-forward error (-0.27%, -1.49 to +0.61); together with the other columns the sum does | suggestive | weeks 5 on |
| F733 | How fast a player's rate settles differs by position | K in plays (split-half r): QB 244 (0.45), OL 326 (0.50), TE 171 (0.21), RB 316 (0.20), WR 416 (0.11), DL 798 (0.21), LB 1,040 (0.19), DB 1,127 (0.20); rushers' hits 159 (0.48) | suggestive (one estimate a season) | ratings |
| F734 | A learned blend per group does not beat one fixed reader per group | +0.002 (-0.013 to +0.029), 2018-2024 | strong | all groups |
| F735 | A pressure plus-minus carries better than an EPA plus-minus for defensive linemen, not offensive linemen, and adds nothing to the weekly forecast | carry r: DL +0.298 against +0.158 (difference +0.072 to +0.209); OL +0.245 against +0.311; gate +0.014 (-0.002 to +0.030) | strong for the carry; no gain | OL, DL |
| F736 | A player's contract carries talent that last season's production misses | partial r +0.040 (+0.023 to +0.057) beyond the shipped columns, all 8 seasons positive; ties on walk-forward error (+0.01%, -0.25 to +0.26) | suggestive | unit-games; contracts signed before the season |
| F737 | A draft-slot prior for players with no history does not help early in a season | weeks 1-8 +0.009 (-0.018 to +0.041); test seasons +0.072, earlier -0.026. All weeks +0.022 (+0.001 to +0.046), not the rule written | weak | rookies and first-timers |
| F738 | Weighting plays by leverage does not improve WAR's forecast | +0.005 (-0.015 to +0.024) | strong | all |
| F739 | Snap counts give the same weekly gain as post-season participation data | +0.069 both (difference 0.000; projections correlate 0.9999) | strong | shares; means WAR can run live |
| F740 | WAR's offense-against-defense edge is real beside Elo and already inside the closing line | margin partial r +0.051 (+0.011 to +0.091) beside Elo; +0.010 (-0.030 to +0.048) beside Elo and the spread, 2,111 games | strong | game margin |
| F741 | On the team-yards yardstick, gate WAR with the rushers is worth about as much as VOE's projection, and more beside the crude forecaster | squared error removed beside crude: gate WAR + rushers +1.01% (+0.21 to +1.85), VOE +0.70% (+0.27 to +1.13), both +1.29% (+0.35 to +2.24); all tie beside Elo and efficiency | suggestive | team yards gained and allowed |
| F742 | WAR's readers are not on one scale: a unit of a skill player's rating is worth a fraction of a unit of a lineman's or defender's in the next game | next-game multipliers fit through 2024, shrunk toward 1: QB 0.26, RB 0.34, WR 0.08, TE 0.61, OL 1.32, DL 0.96, LB 1.23, DB 0.82, rushers' hits 0.68 | strong for skill against line and defense; early seasons unstable (QB 0.01 through 2017) | board sizing |
| F743 | Sized values predict what a unit loses when a regular misses a game about 1 to 1, where the unsized ones run at 0.4; part of that is the team's form around absences | 4,250 absences 2018-2024: slope +0.40 to +0.94 (nearer 1 by +0.54, +0.03 to +0.62); with fake dates taken off, 0.21 to 0.54 (+0.33, -0.21 to +0.67) | suggestive (fails net of the placebo) | regulars' missed games |
| F744 | Pass rushers' value on the board is in hits and sacks, not the plus-minus: with them, linemen and linebackers on defense agree with VOE | 2023 board against VOE: DL r +0.36 to +0.89, LB +0.40 to +0.82 | strong | DL, LB |
| F745 | The offensive line's one-season plus-minus is mostly the team's | 73% of the spread of linemen's values lies between teams (teams shuffled: 95th percentile 20%; DL 14%) | strong | OL |
| F746 | A player's contract is no better than his group's mean as the prior his thin history is shrunk toward | next season's rate, thin histories 2020-2024: squared error -4.6% (-8.4 to -1.1) against the group mean, -0.7% (-2.7 to +1.3) against a fitted shift with no contract | strong for this design (the pooled error is dominated by QBs and skill players) | next-season rates and ranges |

## The ladder
Each row is the partial r its column adds to the unit's last value, season to date, and the rungs below (rung 4 is the blend's own walk-forward forecast).

| Rung | Method | Result vs the rungs below | Takeaway carried forward |
|---|---|---|---|
| 0 | VOE's projection | +0.045 (+0.028 to +0.070), walk-forward error +0.22% | the base to beat |
| 1 | gate WAR | **+0.069 passes** | ships |
| 2 | + rushers' hits and sacks (I820) | **+0.039 passes** | ships |
| 3 | + in-season updating (I826) | **+0.057 passes** (weeks 5 on) | ships; see the case against |
| 4 | learned blend (I827) | +0.002 fails | fixed readers |
| 5 | + pressure plus-minus (I825) | +0.014 fails | EPA plus-minus stays for the line |
| side | draft-slot prior (I828) | weeks 1-8 +0.009 fails | not shipped |
| side | contracts (I823) | +0.040 passes | **out of WAR** (the CEO): not saved with the forecast, only tried as a skill prior |
| side | leverage-weighted (I809) | +0.005 fails | dropped |
| side | margin above (I829) | beside Elo yes, beside the line no | not a betting input |
| board | one scale for every position (I831) | missed-games slope +0.40 to +0.94: passes as written, fails net of the placebo | sizes the board only; the shipped forecast is unchanged |
| board | contract as the prior for a thin history | -4.6% against the group mean: fails | the group mean stays |

No rung reversed on the earlier seasons. Claude's bets, written before the runs (`BUILD_BETS.md`): rungs 1, 2 and 3 passed above their 80% ranges (odds 75%, 60%, 45%); I823 passed at 15% odds; I830 held (80%); the rest failed, as the odds leaned.

## Where it misses
The standard lenses (list 2026-11-15) are for player-games and were not run on these unit-game rows. A few plain splits instead, average miss (actual minus projected, EPA a play, 90% by week), 7,420 unit-games 2018-2024:

| Split | Group | Rows | Average miss | 90% interval | Idea |
|---|---|---|---|---|---|
| side | defense | 3,710 | -0.011 | -0.018 to -0.005 | - (defenses projected a bit too good) |
| side and level | defense, top fifth of projections | 742 | -0.022 | -0.036 to -0.008 | - (the best defenses fall back further) |
| season | 2018 | 1,024 | -0.021 | -0.022 to -0.020 | - (scoring jumped; fits use earlier seasons) |

Other misses:
- **Linemen and defenders on the board.** The one-season plus-minus is shrunk hard, so wins by group spread (standard deviation) from 2.03 for QBs to 0.12 (OL), 0.09 (DB), 0.07 (LB) and 0.04 (DL). Maxx Crosby reads -0.03 wins (VOE +0.48), Brian Burns -0.10, Josh Hines-Allen -0.08. Good enough to add to a team forecast, not to rank these players.
- **Players with a handful of plays** can show extreme rates (-2.7 EPA a play on one or two plays); 46 of 15,916 player-season rows are beyond 0.5. Their weight in any sum is negligible.
- **The QB reader leaves out scrambles** (rates are by passer id). *[Since 2026-12-25 the board's season value counts his runs, decision 0114; the forecast still doesn't.]*

## The board (2024)
`build/board_2024.csv` (1,154 players with 200+ plays) shows, side by side: **forward value** (`war_forward`, the sized wins: what his rating is worth in next games), **season value** (`war_season`, credit as it happened), the old number (`war_before`) and VOE's. 157 players differ from VOE by 40+ percentile points in season value (225 before). `build/multipliers.csv` has each season's multipliers; `build/specialists_2024.csv` kickers and punters.

**How it's sized (I831).** Each group's rating is multiplied by what a unit of it moved the unit's next-game EPA a play, fit on unit-games through that season and shrunk toward 1 where the interval is wide. DL and LB add their hits and sacks at their own multiplier, in **both** columns. The shipped weekly forecast doesn't read any of it.

| Spread of wins (sd), 2024 | QB | RB | TE | LB | DL | OL | DB | WR |
|---|---|---|---|---|---|---|---|---|
| Before | 2.03 | 0.61 | 0.36 | 0.07 | 0.04 | 0.12 | 0.09 | 0.51 |
| Season value | 2.03 | 0.61 | 0.36 | 0.21 | 0.20 | 0.12 | 0.09 | 0.51 |
| Forward value | 0.52 | 0.21 | 0.22 | 0.22 | 0.20 | 0.16 | 0.07 | 0.04 |
| VOE | 1.50 | 0.45 | 0.36 | 0.15 | 0.14 | - | 0.12 | 0.58 |

**Top defenders, forward value (wins; VOE beside):**
- **DL:** Zach Allen 1.21 (0.55), Trey Hendrickson 0.87 (0.88), Myles Garrett 0.81 (0.64), Nick Bosa 0.73 (0.44), Greg Rousseau 0.71 (0.46).
- **LB:** T.J. Watt 1.14 (0.65), Nik Bonitto 0.88 (0.64), Jonathan Greenard 0.86 (0.53), Jonathon Cooper 0.78 (0.33), Will McDonald 0.77 (0.46).
- **DB:** P.J. Locke 0.30 (-0.22), Kyle Hamilton 0.29 (0.14), Stephon Gilmore 0.23 (0.03), C.J. Gardner-Johnson 0.22 (0.30). The weakest group: it often disagrees with VOE.
- Maxx Crosby reads 0.45 (VOE 0.48; before -0.03), Brian Burns 0.46 (0.60; before -0.10).

**Quarterbacks and skill players, forward value:** Lamar Jackson 1.72 wins (season value 6.68, VOE 4.20), Jared Goff 1.69, Joe Burrow 1.44, Josh Allen 1.43. Ja'Marr Chase reads 0.11 (season value 1.37, VOE 1.96): receivers' EPA a target barely repeats.

**The line is flagged** (`note` column): 73% of the spread of linemen's values lies between teams, against 20% at most with teams shuffled. Faalele, Stanley and Linderbaum (all Baltimore) lead at 0.54, Mekari (Baltimore) is fourth.

**[Fixed on the 2024 board since 2026-12-15, decision 0100: split 50/50; the saved history still has the old value]** **Season value double-counts a pass:** the quarterback and the receiver each get the whole play's EPA. It isn't split between them.

**The spot-check's three extra checks** (its odds): the 2023 board's DL and LB agree with VOE at r 0.89 and 0.82 (held, 70%); no group but the line spreads more than twice VOE's (held, 55%); the weekly forecast is unchanged (held, 95%).

Special-teams gut check passes: the best specialist (Corliss Waitman, punter, 0.69 wins) is below the best QB's 1.72, and none is credited more than their kicks could be worth.

## The contract prior
The CEO: contracts stay out of WAR except as a prior for skill. Next season's expected rate shrinks this season's toward a prior; the test was a contract-percentile prior (fit on earlier seasons) against the group mean, for players with thin history (grade under 0.5), forecast seasons 2020-2024, 4,435 player-seasons.
- **It loses:** squared error 4.6% higher than the group mean (90% 1.1% to 8.4% higher). Against a fitted shift with no contract it's a tie (0.7% higher, -2.7 to +1.3 lower), so most of the loss is the shift: fit on everyone, starters included, it overshoots backups.
- **By group (after the fact):** every group within 1.4% of the group mean except QB (-18%, 82 rows), which carries the pooled number because QB rates are far more spread out.
- **So next season's rates and ranges keep the group-mean prior**, and no contract number is saved with WAR. Claude's 70% that it would beat the mean, and 55% that it would beat the shift, both failed.

## The case against
1. **The pass rule is an in-sample correlation.** Partial r pools all seasons; in the walk-forward, where weights come only from earlier seasons, rung 1's error gain touches zero (+0.29%, -0.05 to +0.64), and rungs 2 and 3 tie or worsen on their own. Only the full shipped sum clears zero (+0.89%).
2. **The gain is tiny.** 0.0006 EPA a play on a miss of 0.16: about 0.04 points a game for one unit. It ties beside Elo plus team efficiency and beside the closing line, so it may never change a bet.
3. **The lineup is known late.** Active players are announced about 90 minutes before kickoff, so this forecast is for that moment, not for Tuesday. (The ACT rule covers 95% of snaps actually played; with the true lineup the gate would read +0.074.)
4. **One bug changed everything once.** The first run's touch rate was wrong and read +0.042. A test now pins it; other silent errors could remain in the readers.
5. **The sizing is fit to what it's checked against in spirit.** Multipliers come from next-game team EPA, and the missed-games test is also team EPA. Its raw pass shrinks to a tie once the fake dates are taken off (the game before an absence already looks bad). DL's multiplier has an se of 0.79, so its size is mostly the pull toward 1. QB's and TE's were near zero in the first season fit.
6. **The forward value says receivers are worth almost nothing.** That is what repeats in EPA a target, not what a team would lose without Chase.
7. **What would settle it:** the 2025 vault, once, on the shipped columns. Not opened.

## Pitfalls
- `sum(x*1)/sum(1)` written with a literal weight summed the values instead of averaging them in polars. Test `test_touch_rate_is_a_mean` covers it.
- A rate's numerator and denominator must use the same plays (plays with on-field lists).
- A pinned expert variant (`voe/job_values`) is saved under its parent's folder; the gateway now falls back to it.

## Not looked at
Open ideas that fit and were not run: I510(a) (a lineman-absence column in VOE's sums: homed in `voe`'s and `line-play`'s builds); I738 (guaranteed money and staying on the field: night batch D11, about availability, not value). Also not looked at: scrambles in the QB reader, opponent adjustment (brief pitfall 6), the vault, player-level miss lenses.

## Could be improved
1. A line reader that takes the team out (the flag above), and a fair split of a pass between passer and receiver for the season value.
2. Put scrambles in the QB reader (I832).
3. A contract prior fit on thin histories only, scored in each group's own units (I833).
4. Open the vault once on the shipped forecast.

## Don't redo
- A learned blend of readers (I827), leverage weighting (I809), a pressure plus-minus as the line's reader (I825), a draft-slot prior for weeks 1-8 (I828), a contract prior fit on all players and pooled across groups, in this form.

## Interface card

| | |
|---|---|
| **Inputs** | play-by-play, on-field participation (ratings, completed seasons), snap counts and weekly rosters (live shares and lineup), draft picks, contracts, `voe/job_values` v1, `elo/margin` |
| **Outputs** | `outputs/war/a8774897749247efa568f2b4e8a69108/`: `history.parquet` (player-season rates, season and forward points, multiplier, next-season mean, q10, q50, q90), `units.parquet` (unit-game columns uv0, std, Pv, Pg, P820, Pgu; `mean`, q10, q50, q90), `board.parquet`, `multipliers.parquet` |
| **Level of detail** | player-season (ratings), unit-game (forecast) |
| **Interval** | weekly, 2018-2024 walk-forward history |
| **Cadence** | ratings retrospective; projections in_season |
| **Known at** | ratings: after the season's participation data; projections: when the week's actives are out |
| **How to use it** | `mean` as a unit EPA-a-play input beside Elo; rank players by `war_forward` for what's ahead and `war_season` for what happened; don't rank linemen; no contract number is in it |
| **Feeds** | `team-strength`, `game-simulator`, the yardstick |

## The CEO's answers (2026-12-14)

1. **Linemen and defenders on the board: size them first** ("Can you please spot check the linemen and defenders size? ... So we should size them first"). Spot-check in [SPOT_CHECK.md](SPOT_CHECK.md): the two readers aren't on one scale. Skill players are overstated about four times, and the board leaves out the rushers' hits. I831 moves into this build to size every group.
2. **Contracts stay out of WAR's calculation, except as a prior** ("I think we can keep contracts out of the calculation of war except as a prior for skill to build expectations"). The contract column feeds the prior for a player's skill, where his own history is thin, to build expectations. It's never added to what WAR says he did.
3. **The CEO's spot-check: the line and defense sizes**, done 2026-12-14 ([SPOT_CHECK.md](SPOT_CHECK.md)).

Since then: I831 ran (the board above), and the contract prior lost to the group mean, so no contract enters WAR in any form. Still open: the 2025 vault, the ladder's tie rule (the full bundle against parts that clear alone), vetoes on decision 0098, and the merge.

## The CEO's answers (2026-12-15)

The CEO, 2026-12-15: "I think we should keep offensive linemen in the board for now. I think we should split pass value between receivers and quarterbacks. Keep the 2025 vault closed. We can ship the full bundle as built. No vetoes from me. Merge war now"

1. **The offensive line stays on the board, flagged** (73% of its spread is between teams; a reader that removes the team is future work).
2. **Passes are split between the passer and the receiver in the season value.** Not in this merge: it follows on its own branch, and changes the season value only (the forward value, the multipliers and the gated bundle don't read it).
3. **The 2025 vault stays closed.**
4. **The full bundle ships as built** (the tie rule: gate WAR alone ties VOE; the bundle clears).
5. **No vetoes** on decision 0098 or the second round's calls (hits in the season value, passes kept whole until the split).
6. **Merged** 2026-12-15.


## Third round: passes split between passer and receiver (2026-12-15, decision 0100)
The CEO: "I think we should split pass value between receivers and quarterbacks". Bets first: BUILD_BETS.md (third round). Season value only; the forward value, the multipliers and the gated bundle are unchanged (nothing found that says the split should feed them: a receiver's split rating is a pure rescale, so the multiplier would refit to the same thing).

**The split.** A targeted dropback's EPA is shared 50/50 between the passer and the targeted receiver; sacks and throwaways stay the passer's, rushes the runner's. **50/50 wins, by the tie rule:** share by repeat (a = 0.62 to the passer: passers repeat at r 0.45, receivers at 0.27, earlier seasons only) repeats a little better (QB r 0.264 against 0.246, gain +0.017, 90% -0.006 to +0.030; WR +0.003; TE +0.010), but every interval holds zero. Its season value stays beside the board as `war_split_repeat`.

**Who moved (2024 season value, wins).**
| | before | after (50/50) | spread (sd) before / after |
|---|---|---|---|
| QB | mean +1.93, total +89 | mean +1.08, total +50 | 2.03 / 1.20 |
| WR | mean +0.18, total +25 | mean +0.09, total +12 | 0.51 / 0.26 |
| TE | mean +0.12, total +9.5 | mean +0.06, total +4.8 | 0.36 / 0.18 |
| RB | +0.46 | unchanged | 0.61 / 0.61 |

Receivers' values fall by exactly half (their order is unchanged, rank r 1.000: a halved rate and a halved replacement). Quarterbacks fall by about 44%, not 50%, because sacks and throwaways stay whole (rank r with the old order 0.968).
- **Top QBs, before to after:** Jackson 6.67 to 3.81, Goff 6.57 to 3.66, Burrow 5.59 to 2.79, Allen 5.54 to 3.41, Mayfield 5.40 to 3.16, Mahomes 4.33 to 2.67, Purdy 4.09 to 2.42. Allen passes Burrow (Burrow's credit was more pass than sack).
- **Top WRs, before to after:** St. Brown 2.06 to 1.03, McLaurin 1.48 to 0.74, Chase 1.37 to 0.69, McConkey 1.31 to 0.65, A.J. Brown 1.29 to 0.65, Smith 1.22 to 0.61. **TEs:** Kittle 1.51 to 0.76, Jonnu Smith 1.22 to 0.61, Andrews 1.12 to 0.56.
- **Biggest movers inside the QBs (board rank):** Dalton, Richardson, Cooper Rush, Winston rise (their losses halve); Caleb Williams (-155 places), Drake Maye (-106), Minshew fall, since their sacks stay whole while their passes halve.

**Football sanity check.** QBs still hold the top: 8 of the top 10 by season value (before: 10 of 10); Henry (2.56) and Barkley (2.46) now sit above Purdy and Tua, because backs aren't split (a defensible result: a back's rushing credit is all his own, but a run's credit also owes the line). The top QB (3.81) is still more than three times the top receiver (1.03). No lineman, kicker or defender moved. Receivers are now worth less than before beside backs, and the board's receivers (St. Brown 1.03) still sit below VOE's wins for them (3.00). (VOE's column was not re-checked for how it credits a pass; the gap to it is not a result of this round.)

**Against my bets:** QB falls (98%) held at 44%, inside the 30% to 55% range; receivers fell by 50%, inside 25% to 55%; QBs still at the top (90%) held; QB sd above 1.0 held at 1.20 (range 0.8 to 1.6, middle 1.2); at least 4 QBs in the top 10 held (8); the share differing from 0.5 by more than 0.1 held (0.62); the repeat share beating 50/50 with an interval above zero (25%) did not.

**Vetoable calls:** 50/50 shipped over the repeat share (tie rule); sacks stay the passer's whole; a pass is split only when a receiver is targeted; the saved history keeps the old whole credit (new `split` step rebuilds the board, no new run). The yaml is unchanged.

## The quarterback's seat and VOE version 3 (2026-12-26)

**Switched in as WAR version 5** (the CEO, 2026-12-26), decision 0118: [`QB_SEAT.md`](QB_SEAT.md). The seat passes (1.18% less squared error on the offense); VOE 3 is a correction that changes the board's VOE column for defenders; on qb-talent's next-season number the test can't see it.

**What changed on the 2024 board** (`build/board_2024_v3.csv`): season value, forward value and ranks are unchanged for all 1,154 players. VOE's column moved for 584 defenders, and the disagreement flags went from 157 to 160 (21 changed).

**The case against:** the seat does worse on 2018-19 (-1.33% of squared error, 90% -2.07 to -0.66), mostly 2018, when the fit had one season to learn it from. Over 2018-2024 it is level (+0.02%); the whole gain is 2020 on.

## A defense's weekly forecast knows the opponent (version 6, 2026-12-26)

Full report: [`opponent/REPORT.md`](opponent/REPORT.md). Decision 0130.

- **Defenses only.** 2018 unchanged, 2019 a tie (-0.10%), 2020 +11.94%, 2021-2024 **+9.60%** (+7.56 to +11.63). No interval below zero.
- **Offenses keep version 5.** Built first on both sides, the step removed -0.12% (-1.41 to +1.13) over 2021-2024: a tie goes to the simpler model (the CEO: "Yes war version 6 should be changed").
- **A game margin built from both sides ties version 5's** (+0.27%, -1.08 to +1.59, 2021-2024).
- **Player values, board and grades are unchanged.** `own*` columns keep each unit without the opponent.
- **The case against:** the better defense forecast doesn't move the margin, and the two sides' rules were chosen on the test seasons.

## VOE leaves the weekly forecast (version 8, 2026-12-28, not switched in)

Decision 0150. Rules and odds: [`V8_RULES.md`](V8_RULES.md). Run `87e1a3b2d8f4459b8435c795aff3d400`. **Version 7 stays in use.**

**Error against version 7** (share of version 7's squared error removed; negative is worse; teams resampled, 90%):

| Seasons | Offense | Defense |
|---|---|---|
| 2018 | +2.58% (-1.34 to +7.45) | +0.25% (-0.24 to +0.73) |
| 2019 | -0.08% (-0.18 to +0.03) | **-3.20% (-5.05 to -1.44)** |
| 2020 | -0.21% (-0.33 to -0.10) | -0.26% (-1.56 to +1.02) |
| 2021 | -0.08% (-0.22 to +0.05) | -1.93% (-2.86 to -1.05) |
| 2022 | +0.21% (-0.00 to +0.48) | -0.10% (-0.31 to +0.11) |
| 2023 | +0.01% (-0.12 to +0.14) | -0.05% (-0.21 to +0.11) |
| 2024 | +0.35% (+0.04 to +0.74) | +0.16% (-0.06 to +0.39) |
| **2020-24 (test)** | +0.05% (-0.03 to +0.14) | **-0.48% (-0.81 to -0.17)** |
| 2020-24 without 2021 | +0.09% (-0.01 to +0.19) | -0.06% (-0.40 to +0.26) |
| 2018-19 (before) | +1.18% (-0.67 to +3.62) | **-1.47% (-2.42 to -0.56)** |
| 2018-24 | +0.39% (-0.17 to +1.09) | -0.79% (-1.16 to -0.43) |

- **The test seasons cost what was expected,** to 0.01 point of the research script.
- **2018-19 was not measured before and reverses on defense.** 2019 carries it.
- **The other gains are unchanged in kind:** the shipped columns still remove 1.35% (0.91 to 1.79) of squared error beside last value and season to date; rungs 1-3 and the quarterback's seat pass, rungs 4-5 fail, as before.
- **Leakage checks pass:** 100 shuffles (none beats the real column), planted effect found, deleting the future changes nothing, ranges cover 79-80%.
- **Scrambling every VOE value** changes only `voe_points`; the forecast moves at most 1.2e-15 and season and forward values 1.1e-13 (float rounding; the rule said exactly 0).
- **Player values are version 7's.** Every history column except `voe_points`, `model`, `model_version` and `run_id` matches.
- **A separate rebuild** ([`v8_rebuild.py`](v8_rebuild.py), its own code) matches the forecast to 1.5e-15 on all 7,420 unit-games.

**Why it may cost more early (not tested by trying alternatives).** The opponent step learns its weight on the opposing offense from earlier seasons' forecasts. Without VOE that weight sits further from where it settles: 2019 -0.81 to -1.29 (512 training rows), 2020 -0.51 to -1.01, 2021 -0.55 to -0.86, then -0.58, -0.55, -0.54 against version 7's -0.47, -0.46, -0.47 (all seasons: -0.50 and -0.58). The step's own gain in 2019 goes from -0.10% to -3.33%. 2019 and 2021 fit this; 2020 loses little despite a weight as far off.

**The board** (`build/board_2024_v5.csv`, 1,157 rows):
- Season value, forward value and ranks are unchanged.
- **VOE's column changes for 285 players** (receivers, backs, quarterbacks): it was about 1.5 times too large. Largest moves in wins: Allen 4.13 to 2.20, Goff 3.89 to 2.14, Lamar Jackson 4.20 to 2.48, St. Brown 3.00 to 1.63, Tagovailoa 2.46 to 1.26.
- **Flags: 155 to 157** (12 change). Fixing the timing adds 5 and removes 3; the play counts add 2 and remove 2.
  - Added: Wirfs, Graham Barton, Jerome Ford, Ricard, C.J. Ham, Tyler Smith, Conklin.
  - Removed: Caliendo, Keenan Allen, Olave, Kupp, Ifedi.

**The two board fixes without version 8.** `run.VOE_IN_FORECAST` is True, so `python -m pcf.experts.war.run` gives version 7's forecast with the corrected column and flags. Checked with [`setting_check.py`](setting_check.py): against version 7's saved run, only `voe_points` moves (and the board's `voe_war`); forecast, season values and history match to 4e-13. The saved board's flag columns are gone (the pass split writes them to the CSV). With the setting off it matches version 8's run to 4e-13. A few side-rung figures in `build/report.txt` move by about 0.01 to 0.1 of a point between runs.

**The case against switching it in:** the defense forecast is worse on the test seasons (mostly 2021) and clearly worse on 2018-19, and nothing replaces what VOE added. What it buys is two models that don't read each other, which no forecast score measures.

**Unverified:** why VOE helps 2021 so much; whether the thin-season explanation holds (I1640); the 2025 vault (closed). The play tables WAR reads differ from today's download (F1637).

## Holding the opponent step back on few seasons (I1640, 2026-12-28): fails

Rules and odds, committed first: [`I1640_RULES.md`](I1640_RULES.md). Code [`i1640.py`](i1640.py), separate rebuild [`i1640_rebuild.py`](i1640_rebuild.py). One formula: the step's opponent part counts S / (S + K), S the earlier seasons, K chosen on earlier seasons (2019: K = 1, fixed). **2019 and 2021 suggested the fix,** so anything they carry is weaker proof than usual. Nothing is changed in the package.

**Defense** (share of squared error removed, teams resampled, 90%; negative is worse):

| Seasons | v8 held against v7 (decision) | v8 held against v8 | v7 held against v7 |
|---|---|---|---|
| 2018 | +0.25% (-0.24 to +0.73) | no change | no change |
| 2019 | -0.28% (-0.86 to +0.34) | +2.83% (+0.61 to +5.07) | -1.05% (-2.43 to +0.43) |
| 2020 | **-2.13% (-3.44 to -0.97)** | -1.87% (-3.16 to -0.76) | -0.00% |
| 2021 | -1.66% (-2.54 to -0.81) | +0.26% (-0.41 to +0.99) | -0.00% |
| 2022 | +0.23% (-0.35 to +0.82) | +0.33% (-0.17 to +0.85) | -0.00% |
| 2023 | -0.48% (-0.88 to -0.08) | -0.43% (-0.90 to +0.02) | -0.00% |
| 2024 | -0.32% (-0.70 to +0.05) | -0.48% (-0.81 to -0.18) | +0.00% |
| 2018-19 | -0.02% (-0.40 to +0.39) | +1.44% (+0.31 to +2.58) | -0.52% (-1.22 to +0.21) |
| **2020-24** | **-0.91% (-1.28 to -0.56)** | -0.44% (-0.70 to -0.18) | -0.00% |
| 2019-24 | -0.80% (-1.10 to -0.50) | +0.19% (-0.24 to +0.61) | -0.20% (-0.46 to +0.08) |

- **It fails.** 2018-19 is no longer clearly worse than version 7, but 2020-24 goes from -0.48% to -0.91%.
- **Against version 8 the test can't see it:** a planted +0.3% was found in 22% of worlds on 2019-24 (10% on 2018-19, 50% on 2020-24; nothing planted: 5-7%). The middle is +0.19%.
- **Why 2020 is worse:** its K was chosen on 2019 alone, where holding back pays, and 2020 wanted the full weight. Later seasons still chose K = 0.5.
- **The gain isn't general:** on version 7 the same formula chooses K = 0 from 2020 (no change) and loses in the middle in 2019.
- **Offense** is version 8's, untouched by this (not clearly worse than version 7 in 2018-19 or 2020-24).
- **Rebuild:** the forecasts match to 2e-15; the intervals match to 0.04 of a point (its own resampling).
- **Claude's odds:** passes 15%: failed. Beats version 8 on 2019-24, 35%: not shown (size inside the range). 2018-19 no longer clearly worse, 45%: held. 2020-24 no longer clearly worse, 20%: failed (size outside the range). Plant found 60%+, 35%: it wasn't. Version 7 gains as much, 25%: it didn't.
