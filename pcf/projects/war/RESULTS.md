# Results: PCF WAR (`war`)

**Date:** 2026-12-14 · **Brief:** [BRIEF.md](BRIEF.md) · **MLflow experiment:** `war`, run `444ec3e9924441e6a97a2185018d9083` · **Champion:** none registered · **Seasons:** 2016-2024

## In short
**The build shows a gain above VOE, and it is small.** Summed over who plays, last season's player rates add to VOE's projection of each unit's next game (partial r +0.069, 90% +0.049 to +0.087, positive in all 8 seasons). The shipped forecast (gate WAR, rushers' hits and sacks, in-season updating) is off by 0.1600 EPA a play on average against VOE's 0.1606, and removes 0.89% more squared error (+0.39% to +1.36%). The **board** (every player's points and wins beside VOE's) is readable for quarterbacks and skill players, **not for linemen and defenders**, whose numbers are shrunk almost to zero.

**Against the frame** (the brief's "What we expect", W16):
- **Bigger than bet:** +0.069 against a bet of +0.016 (80% -0.01 to +0.05). The earlier seasons (+0.086) were larger than the test seasons (+0.048).
- **"Most for offenses"** held (+0.091 against defense's +0.053), and **the rushers added again** on defense (+0.039).
- **"Should not add at the margin beside Elo"** was half wrong: the offense-minus-defense edge adds beside Elo (+0.051, +0.011 to +0.091), and not beside the closing spread (+0.010, -0.030 to +0.048).
- **Against it:** one currency across positions was not reached (see the board).

**Scorecard:** MLflow run above, and `build/report.txt` · **Vault:** not opened · **Versions tried:** 3 full runs (the first void: a bug summed EPA where it should have averaged it; the second lacked the shipped-against-VOE comparison and the contract column in the saved units).

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | pass: +0.069 beats 100 shuffles within week and side (largest +0.033); a planted +0.1 sd effect is found at +0.135 (W37) |
| Calibration and range coverage | pass: unit-game q10-q90 holds 79.1% (every side, season and week band); next-season player ranges hold 78.7% (5,750 pairs) |
| Leakage | pass: deleting a week and everything after it changes no projection (2022, weeks 1, 5, 12: 0.0); contracts must be signed before the season; ratings use completed seasons only |
| Earlier seasons (W14) | pass: 2017-19 +0.086 (+0.049 to +0.121), test 2020-24 +0.048 (+0.027 to +0.068) |
| Football sanity (CEO review date) | **flag:** line and defense sizes on the board are not believable (below). CEO review pending |
| CEO spot-check (date): what was checked | 2026-12-14: line and defense sizes ([SPOT_CHECK.md](SPOT_CHECK.md)); the scales differ by reader and the board omits rushers' hits; I831 to size them |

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
| side | contracts (I823) | +0.040 passes | saved as a column (`Pc`), **not** summed into the shipped forecast |
| side | leverage-weighted (I809) | +0.005 fails | dropped |
| side | margin above (I829) | beside Elo yes, beside the line no | not a betting input |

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
- **The QB reader leaves out scrambles** (rates are by passer id).

## The board (2024)
`build/board_2024.csv` (1,154 players with 200+ plays) shows WAR and VOE side by side and marks 225 who differ by 40+ percentile points; `build/specialists_2024.csv` has kickers and punters. Top five by WAR: Lamar Jackson 6.68 wins (VOE 4.20), Jared Goff 6.57 (3.89), Joe Burrow 5.59 (1.43), Josh Allen 5.54 (4.13), Baker Mayfield 5.40 (1.48). Special-teams gut check passes: the best specialist (Corliss Waitman, punter, 0.69 wins) is far below the best QB, and none is credited more than their kicks could be worth.

## The case against
1. **The pass rule is an in-sample correlation.** Partial r pools all seasons; in the walk-forward, where weights come only from earlier seasons, rung 1's error gain touches zero (+0.29%, -0.05 to +0.64), and rungs 2 and 3 tie or worsen on their own. Only the full shipped sum clears zero (+0.89%).
2. **The gain is tiny.** 0.0006 EPA a play on a miss of 0.16: about 0.04 points a game for one unit. It ties beside Elo plus team efficiency and beside the closing line, so it may never change a bet.
3. **The lineup is known late.** Active players are announced about 90 minutes before kickoff, so this forecast is for that moment, not for Tuesday. (The ACT rule covers 95% of snaps actually played; with the true lineup the gate would read +0.074.)
4. **One bug changed everything once.** The first run's touch rate was wrong and read +0.042. A test now pins it; other silent errors could remain in the readers.
5. **What would settle it:** the 2025 vault, once, on the shipped columns. Not opened.

## Pitfalls
- `sum(x*1)/sum(1)` written with a literal weight summed the values instead of averaging them in polars. Test `test_touch_rate_is_a_mean` covers it.
- A rate's numerator and denominator must use the same plays (plays with on-field lists).
- A pinned expert variant (`voe/job_values`) is saved under its parent's folder; the gateway now falls back to it.

## Not looked at
Open ideas that fit and were not run: I510(a) (a lineman-absence column in VOE's sums: homed in `voe`'s and `line-play`'s builds); I738 (guaranteed money and staying on the field: night batch D11, about availability, not value). Also not looked at: scrambles in the QB reader, opponent adjustment (brief pitfall 6), the vault, player-level miss lenses.

## Could be improved
1. Size the line and defense readers so the board is comparable across positions, checked against what missed games measure (I831).
2. Put scrambles in the QB reader (I832).
3. Open the vault once on the shipped forecast.

## Don't redo
- A learned blend of readers (I827), leverage weighting (I809), a pressure plus-minus as the line's reader (I825), a draft-slot prior for weeks 1-8 (I828), in this form.

## Interface card

| | |
|---|---|
| **Inputs** | play-by-play, on-field participation (ratings, completed seasons), snap counts and weekly rosters (live shares and lineup), draft picks, contracts, `voe/job_values` v1, `elo/margin` |
| **Outputs** | `outputs/war/444ec3e9924441e6a97a2185018d9083/`: `history.parquet` (player-season rates with next-season mean, q10, q50, q90), `units.parquet` (unit-game columns uv0, std, Pv, Pg, P820, Pgu, Pc; `mean`, q10, q50, q90), `board.parquet` |
| **Level of detail** | player-season (ratings), unit-game (forecast) |
| **Interval** | weekly, 2018-2024 walk-forward history |
| **Cadence** | ratings retrospective; projections in_season |
| **Known at** | ratings: after the season's participation data; projections: when the week's actives are out |
| **How to use it** | `mean` as a unit EPA-a-play input beside Elo; not for ranking linemen or defenders; `Pc` is optional |
| **Feeds** | `team-strength`, `game-simulator`, the yardstick |

## The CEO's answers (2026-12-14)

1. **Linemen and defenders on the board: size them first** ("Can you please spot check the linemen and defenders size? ... So we should size them first"). Spot-check in [SPOT_CHECK.md](SPOT_CHECK.md): the two readers aren't on one scale. Skill players are overstated about four times, and the board leaves out the rushers' hits. I831 moves into this build to size every group.
2. **Contracts stay out of WAR's calculation, except as a prior** ("I think we can keep contracts out of the calculation of war except as a prior for skill to build expectations"). The contract column feeds the prior for a player's skill, where his own history is thin, to build expectations. It's never added to what WAR says he did.
3. **The CEO's spot-check: the line and defense sizes**, done 2026-12-14 ([SPOT_CHECK.md](SPOT_CHECK.md)).

Still open: the 2025 vault, the ladder's tie rule (the full bundle against parts that clear alone), vetoes on decision 0098, and the merge.

## Open questions for the CEO
1. **Line and defense numbers on the board:** show them flagged, hide them, or size them first?
2. **The contract column:** it adds (+0.040) but it is what teams think of a player, not what he did on the field. Should it be part of WAR's forecast?
3. **The vault:** open 2025 once now on the shipped forecast, or keep it for later?
