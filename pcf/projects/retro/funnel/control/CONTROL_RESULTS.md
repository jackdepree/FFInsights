# The single session's results

**The answer in plain words.** Two things hold, both from the same idea: *a team's carries and targets are shared out among the players on its list, and the shipped forecast hands them out one player at a time.* (1) **Carries:** when the backs on this week's list claim less of the team's carries than a team's list usually does, the leftover goes to the backs, and the shipped forecast misses it. (2) **Targets:** the first and second player in a position room, ranked by last-8 share times his chance of playing, get more targets than a straight line through shares says. Both were found on 2019-2020 and held on 2021-2022. I froze two finalists. Carries are where the money is (+3% of the squared error); targets are small (+0.4 to +0.8%).

I used **67 scored runs** (56 different files; 32 on 2019-2020, 35 on 2021-2022, 2 failed on my own bugs) of the 94 allowed, and **about 6.4 million tokens** of the 52 million (`python control/tokens.py`). I stopped because the remaining ideas were variations, not new ones. I did not look for the other side's results, and I did not see any by accident.

## The finalists (frozen in this folder)

| File | What it does | Columns |
|---|---|---|
| [`final_1_carries_slack.py`](final_1_carries_slack.py) | **Simplest.** Carries only, backs only. One column: (typical total of listed players' carry shares − this week's total of listed players' shares × chance active) × his shipped carries. | 1 |
| [`final_2_rank_and_slack.py`](final_2_rank_and_slack.py) | Final 1, plus the carries rank of the backs (lead and second back) and the targets rank in the position room (first and second by share × chance active). | 5 |

Gains are the percent of the shipped forecast's squared error removed (+ is better), on games played. **98% intervals resample weeks and players together** (`ci.py`; 1000 draws; the scorer's own 90% week-only intervals are in the logs and are narrower). Full tables, all seasons and positions: [`ci_final_1_carries_slack_haiku.txt`](ci_final_1_carries_slack_haiku.txt), [`..._sonnet.txt`](ci_final_1_carries_slack_sonnet.txt), [`ci_final_2_rank_and_slack_haiku.txt`](ci_final_2_rank_and_slack_haiku.txt), [`..._sonnet.txt`](ci_final_2_rank_and_slack_sonnet.txt).

### Final 1 (carries slack), both targets together ("opportunities")

| Seasons | Carries | Both | RB, both | 2019/2021 | 2020/2022 |
|---|---|---|---|---|---|
| 2019-2020 | +2.24% (-0.28 to +4.43) | **+1.37%** (+0.02 to +2.58) | +2.14% (+0.04 to +4.03) | +1.14% (-0.73 to +2.99) | +1.57% (-0.81 to +3.53) |
| 2021-2022 | +3.14% (+0.46 to +5.85) | **+1.84%** (+0.27 to +3.48) | +2.81% (+0.41 to +5.28) | +2.18% (-0.30 to +4.55) | +1.44% (-0.40 to +3.50) |

Targets: 0 by construction. WRs and TEs: 0 (the column is zero for them).

### Final 2 (rank and slack), both targets together

| Seasons | Targets | Carries | Both | RB, both | WR, both | TE, both |
|---|---|---|---|---|---|---|
| 2019-2020 | +0.42% (-0.34 to +1.16) | +3.14% (0.00 to +6.14) | **+2.37%** (+0.47 to +4.08) | +3.49% (+0.59 to +6.21) | +0.31% (-0.50 to +1.08) | +0.65% (-1.46 to +2.43) |
| 2021-2022 | +0.82% (+0.22 to +1.46) | +3.65% (+0.28 to +7.15) | **+2.54%** (+0.38 to +4.85) | +3.48% (+0.11 to +7.13) | +0.69% (-0.12 to +1.57) | +0.98% (-0.69 to +2.78) |

By season (both): 2019 +2.22 (-0.31 to +4.62), 2020 +2.50 (-0.52 to +5.17), 2021 +2.80 (-0.57 to +6.09), 2022 +2.24 (-0.04 to +4.98). **Single seasons' intervals touch zero once players are resampled; only the pooled pairs clear it.** Gains are positive in all four seasons and all three positions, none of them a one-season gain.

Both finalists beat all 19 shuffled copies on both pairs of seasons (the scorer's check that the gain is about the right player).

## What it adds beyond the pie (`examples/e4_pie.py`, not credited to me)

Scored on the same seasons: the pie gives carries +1.42%, both +0.85% on 2021-2022 (+0.72% / +0.34% on 2019-2020). The slack alone gives carries +3.14% / both +1.84%, so **about +1.7 points of carries and +1.0 of both beyond the pie**. Pie and slack together (t09) are no better than slack alone (carries +3.01%), so the slack contains what the pie finds. The pie's own target column does nothing (+0.01%).

## Why each works, and the test that shows it

**Carries slack.**
- *The football:* carries are conserved: if the listed backs' usual shares don't add up to a team's usual total, someone must take the rest. The shipped forecast sizes each back on his own last-8 and doesn't see the gap.
- *Test 1, it isn't about injured teammates.* The "listed back likely to be out" part alone (t26) gives +0.07% (nothing). The part that carries it is the **total of listed players' shares** falling short (t25: +2.29% carries; with the chance-active weighting, +3.14%).
- *Test 2, it isn't a start-of-season roster effect.* Weeks 1-4 only: +0.42%; week 5 on: +1.87% (t27), so it persists through the season.
- *Test 3, it isn't the quarterback's runs.* A past-derived "share of team carries taken by nobody listed" (t28) gives +0.07%.
- *Test 4, it isn't thin samples.* Players with a full 8 games of history alone: +1.82% (t30); players with thin histories alone: -0.05% (t31).
- *Test 5, who carries it.* Spread over the room: lead back only +1.12%, other backs only +2.66% (t32/t33). Teams A-L +1.83%, M-Z +1.30%: both halves of the teams (t34/t35).
- *Obvious input beside it:* the pie (above). **What I don't know:** the exact football mechanism. The gain is all in the unconditional total of the list's shares, which is not what my own story ("a teammate is out") predicts. I'd treat it as a real, replicated calibration gap in the shipped forecast, not an explained trait.
- *Simplest version:* final 1, one column. A signed split (t38) is worse (+2.60%); carries-only without the active weighting is worse (+2.29%).

**Room rank (targets, and carries).**
- *The football:* the top two players in a position room hold roles the straight-line share forecast under-weights; ranking by share × chance active means a player is first when the better player is likely out.
- *Obvious input beside it:* his share squared (t45) gives +0.18%; rank alone +0.74% (t43), rank plus share squared +0.76% (t47). So rank is **not** just convexity. Rank by the shipped forecast is worse (+0.42%, t48); by share × p_snap +0.89% (t52); by share × p_active +0.82% (t50); adding third place +1.00% (t51, an overlapping interval, so I kept the simpler two-place version).
- Targets gain is positive in RB, WR and TE in both seasons on 2021-2022, but each cell's 98% interval includes zero. Carries rank adds about +0.5 points of carries to the slack (t53, +3.65% vs +3.14%).

## What else worked a little (not frozen)

- **Style of play compressed (t36/t37, dir 2):** his last 12 games' depth, yards per target, yards per carry and red-zone/goal-line shares, four principal components for targets: +0.56% (2019-20) and +0.44% (2021-22) on targets, WR and RB; TE weak. It is not the per-snap rate (t40 with the rate: +0.55%). Single stats alone are ~0; the yards-after-the-catch gap alone (t15) is +0.32%. I did not freeze it: the rank is simpler and bigger.
- Trees on the misses fed the slack and style stats (t41): +0.45% targets, +2.61% carries on 2019-2020. Worse than the linear slack, and its style training features are end-of-fit-date values, so I don't trust it.

## Everything tried

Directions: memory (t05, t17, t18, t44), compression (t08, t36, t37, t39, t40), lookalikes (t07), the team as a pie (t06, t09, t11, t22-t27, t30-t35, t38, t42, t43, t47-t54), another way to express the target (t02, t10, t12-t16, t19, t45), different models (t04, t41), the opponent and the game (t01, t20, t21), the room as a network (t06, t26, t29, t42). A "gain" below counts targets / carries / both from the scorer's own score of that run on the stage shown (a try can appear twice, once per stage). Numbers are not tuned to the scored seasons: the slack's 60-week window and the 0.75 / 0.9 prior constants (t06, t09) were set before scoring, and t11/t23 learn the typical total from earlier weeks.

| Try | Stage | Status | Targets | Carries | Both | Idea |
|---|---|---|---|---|---|---|
| t04_poisson | haiku | failed | - | - | - | Count model: a Poisson (log-link) regression for targets and carries, since counts are skewed a |
| t03_report | haiku |  | +0.09 | +0.00 | +0.04 | Injury report: a player listed questionable or limited in practice who plays still carries a sm |
| t02_rate | haiku |  | +0.10 | -0.13 | +0.08 | Per-snap rate: his last 12 games' targets and carries per snap, times forecast snaps (his share |
| t01_script | haiku |  | +0.07 | -0.02 | +0.02 | Game script: teams' recent point margins say who leads; leaders run more and trailers throw mor |
| t04_poisson | haiku |  | -0.48 | -2.56 | -1.35 | Count model: a Poisson (log-link) regression for targets and carries, since counts are skewed a |
| t05_snaptrend | haiku |  | +0.01 | -0.10 | -0.04 | Memory of role: snap share in his last game vs his last 8; coaches move snaps before they move  |
| t06_vacancy | haiku |  | +0.09 | +1.52 | +0.93 | The room's slack: share the team's skill players usually take that nobody on this week's list w |
| t08_pca | haiku |  | +0.40 | +0.21 | +0.41 | Compression: a player's last-12-game style (depth, yards per target, red-zone and goal-line sha |
| t07_knn | haiku |  | -0.03 | -0.11 | -0.07 | Lookalikes: the 60 past player-weeks most like this one (role, snaps, age, position) and how fa |
| t11_vac_pos | haiku |  | +0.16 | +1.77 | +1.20 | Slack by position room: how far this week's available shares fall from what that position's roo |
| t10_style | haiku |  | +0.51 | -0.02 | +0.23 | Style raw: depth (air yards per target), yards per target, red-zone and goal-line shares over h |
| t09_vac_pie | haiku |  | -0.07 | +1.75 | +0.95 | The pie and the room's slack together: rescale to the team's total, and absorb the slack. |
| e4_pie | haiku |  | -0.07 | +0.72 | +0.34 | The team as a pie: the shipped forecasts rescaled so a team's shares add to its forecast total. |
| t12_depth | haiku |  | -0.03 | +0.00 | -0.01 | Depth: air yards per target over his last 12 games; deep roles may earn fewer targets. |
| t14_rz | haiku |  | +0.02 | +0.00 | +0.01 | Red-zone targets as a share of team targets, last 12 games: the offense's trust near the goal l |
| t17_returning | haiku |  | -0.08 | -0.16 | -0.13 | Returning from absence: games he missed among the team's last 3 (rostered but did not play) ram |
| t13_ypt | haiku |  | +0.08 | +0.00 | +0.03 | Efficiency earns targets: yards per target over his last 12 games. |
| t16_trio | haiku |  | +0.35 | +0.00 | +0.20 | Depth, yards per target and red-zone share together (the style trio), targets only, each in raw |
| t15_yac | haiku |  | +0.26 | +0.00 | +0.14 | Yards after the catch minus air yards per target (rec yards less air yards, per target): the ro |
| t18_rookie | haiku |  | +0.03 | +0.19 | +0.19 | Draft capital: for players with few games, a higher pick earns a bigger role than the (empty) h |
| t19_age | haiku |  | +0.02 | -0.08 | -0.03 | Aging: backs past 27 lose carries and receivers past 31 lose targets faster than their last-8 a |
| t20_teamrecent | haiku |  | +0.02 | -0.04 | -0.00 | Team tempo drift: the team's last two games' passes and runs against its last-8 mean; coordinat |
| t21_oppcarries | haiku |  | -0.05 | +0.04 | -0.01 | Opponent run and pass defense, adjusted for the offenses it faced: carries/targets allowed per  |
| t09_vac_pie | sonnet |  | -0.06 | +3.01 | +1.73 | The pie and the room's slack together: rescale to the team's total, and absorb the slack. |
| t11_vac_pos | sonnet |  | +0.10 | +2.61 | +1.64 | Slack by position room: how far this week's available shares fall from what that position's roo |
| t15_yac | sonnet |  | +0.32 | +0.00 | +0.19 | Yards after the catch minus air yards per target (rec yards less air yards, per target): the ro |
| t08_pca | sonnet |  | +0.52 | +0.17 | +0.43 | Compression: a player's last-12-game style (depth, yards per target, red-zone and goal-line sha |
| t24_slack_c | sonnet |  | +0.00 | +2.61 | +1.47 | The simplest slack: carries only, backs only, one column (typical room total minus the availabl |
| e4_pie | sonnet |  | +0.01 | +1.42 | +0.85 | The team as a pie: the shipped forecasts rescaled so a team's shares add to its forecast total. |
| t23_slack_ship | sonnet |  | +0.00 | +3.14 | +1.84 | Slack absorbed in proportion to his shipped carries (which already weigh snaps and injuries), n |
| t22_slack_parts | sonnet |  | +0.00 | +2.80 | +1.63 | Two parts of the carries slack: shares of backs who left the roster (no longer listed) vs share |
| t26_out | sonnet |  | +0.00 | +0.07 | +0.05 | Only listed backs likely to be out (their last-8 share times chance of not playing), absorbed p |
| t25_left | sonnet |  | +0.00 | +2.29 | +1.26 | Only the shares of backs who left the roster list (traded, cut, retired): their carries are re- |
| t27_late | sonnet |  | +0.00 | +1.87 | +1.13 | The left-roster slack, week five on only: is it roster turnover or something that persists all  |
| t27_early | sonnet |  | +0.00 | +0.42 | +0.15 | The left-roster slack, first four weeks only: is it roster turnover or something that persists  |
| t29_slack_t | haiku |  | +0.23 | +0.00 | +0.23 | Targets slack: typical total of listed players' target shares minus this week's; absorbed pro r |
| t28_unclaimed | sonnet |  | +0.00 | +0.07 | +0.02 | Carries nobody listed takes: the team's last 8 games' share of carries not taken by its RB/WR/T |
| t31_thin | sonnet |  | +0.00 | -0.05 | -0.03 | Left-roster slack counting only thin-history players (under 8 games): rookies and returners. |
| t30_full | sonnet |  | +0.00 | +1.82 | +0.99 | Left-roster slack counting only established players (8 games of history): not diluted by thin s |
| t32_lead | sonnet |  | +0.00 | +1.12 | +0.62 | The slack (pro rata by shipped carries) for each team's lead back only. |
| t33_others | sonnet |  | +0.00 | +2.66 | +1.66 | The slack (pro rata by shipped carries) for the team's other backs only. |
| t34_teamsA | sonnet |  | +0.00 | +1.83 | +1.00 | The slack for teams whose abbreviation sorts before M only (about half the teams): is it spread |
| t35_teamsB | sonnet |  | +0.00 | +1.30 | +0.82 | The slack for teams whose abbreviation sorts from M on only (the other half). |
| t36_pca_t | haiku |  | +0.40 | +0.00 | +0.26 | Compression, targets only: last-12-game style squeezed to 4 principal components, used for targ |
| t37_pca_style | haiku |  | +0.56 | +0.00 | +0.50 | Compression of style only (no per-snap rates): depth, yards per target, yards per carry, red-zo |
| t36_pca_t | sonnet |  | +0.52 | +0.00 | +0.26 | Compression, targets only: last-12-game style squeezed to 4 principal components, used for targ |
| t37_pca_style | sonnet |  | +0.44 | +0.00 | +0.33 | Compression of style only (no per-snap rates): depth, yards per target, yards per carry, red-zo |
| t38_slack_asym | sonnet |  | +0.00 | +2.60 | +1.46 | The carries slack split by sign: unclaimed carries (positive slack) and over-claimed room (nega |
| t39_pca2 | sonnet |  | +0.37 | +0.00 | +0.17 | Compression of style only (no per-snap rates): depth, yards per target, yards per carry, red-zo |
| t40_pca_rate | sonnet |  | +0.55 | +0.00 | +0.32 | Style components plus the per-snap target rate as a seventh variable: depth, yards per target,  |
| t41_trees | haiku |  | +0.45 | +2.61 | +1.75 | Trees on the shipped forecast's misses, fed the slack and the style stats (depth, yards per tar |
| t42_slack_t | haiku | failed | - | - | - | Targets slack, same recipe as carries: listed players' typical target-share total minus this we |
| t43_rank | haiku |  | +0.26 | +0.00 | +0.42 | Rank on the team: his rank among teammates (same position) by last-8 target share; the top of a |
| t44_hist | haiku |  | -0.09 | +0.02 | -0.03 | Reliability of history: a player with a full 8 games of history deserves more weight on his own |
| t42_slack_t | haiku |  | +0.28 | +0.00 | +0.28 | Targets slack, same recipe as carries: listed players' typical target-share total minus this we |
| t43_rank | sonnet |  | +0.74 | +0.00 | +0.36 | Rank on the team: his rank among teammates (same position) by last-8 target share; the top of a |
| t45_sq | sonnet |  | +0.18 | +0.00 | +0.10 | The obvious input beside rank: his last-8 target share squared (convexity: the top targets earn |
| t46_rank3 | sonnet |  | +0.50 | +0.00 | +0.21 | Rank among all the team's pass catchers (RB, WR, TE together), top 1, 2, 3 indicators. |
| t47_rank_sq | sonnet |  | +0.76 | +0.00 | +0.38 | Rank in his position room together with the square of his share: does rank add beyond convexity |
| t50_rank_act | sonnet |  | +0.82 | +0.00 | +0.49 | Rank by last-8 share times his chance of being active: who is first among those likely to play. |
| t49_rank_c | sonnet |  | +0.00 | +1.00 | +0.62 | Carries rank among backs: lead back and second back by last-8 carry share, times the team's for |
| t48_rank_ship | sonnet |  | +0.42 | +0.00 | +0.24 | Rank by the shipped forecast (which already weighs injuries and snaps) instead of last-8 share. |
| t52_rank_snap | sonnet |  | +0.89 | +0.00 | +0.60 | Rank by last-8 share times his chance of a snap (p_snap) rather than of being active. |
| t51_rank3act | sonnet |  | +1.00 | +0.00 | +0.56 | Room rank 1, 2 and 3 by last-8 share times chance of playing (adds the third man to t50). |
| t53_carries_both | sonnet |  | +0.00 | +3.65 | +2.16 | Carries two ways: the room's unclaimed slack and the lead/second back's rank, together. |
| t54_all | haiku |  | +0.42 | +3.14 | +2.37 | All three together: targets rank in the room (top two by share x chance active), the carries sl |
| t54_all | sonnet |  | +0.82 | +3.65 | +2.54 | All three together: targets rank in the room (top two by share x chance active), the carries sl |
(`control_ref` row: the pie example, scored once on 2021-2022 to put the slack beside it. Failed rows are my own bugs: t04 returned no columns in the first weeks; t42 had a column name typo; both were fixed and rerun.)

## My reads of 2021-2022

35 scores. Used for: (a) checking five haiku survivors, (b) the deeper why-tests above, and (c) **choosing among variants** (t23 over t11/t24, t50 over t43/t51/t52, adding rank to slack). Choice (c) means the 2021-2022 gains are somewhat optimistic for finalists; the chosen variants differ by a few tenths of a point from their neighbours, the ordering among them is within noise, and I did not tune any constant on them. The honest number to carry forward is closer to the 2019-2020 pair (carries about +2.2-3.1%, both +1.4 to +2.4%).

## Tokens

About 6.4 million at the last check (`python control/tokens.py`), out of 52 million. 67 scored runs out of 94.

## The case against

1. **The mechanism is unexplained.** The slack gain is in "the listed players' shares fall below the usual total", not in the injured-teammate story. If it is a quirk of how the shipped forecast's team total and shares are built (a calibration gap), a rebuilt forecast could remove it, and it would not travel.
2. **Intervals are wide once players are resampled.** Every single season's interval includes zero for both finalists; only pooled pairs clear it, and for final 1 the 2019-2020 carries interval does too (−0.28 to +4.43) while the both-targets one barely clears (+0.02).
3. **Selection.** I looked at the 2021-2022 score 35 times and chose variants after seeing it. Two finalists from about 56 files is a small, but not zero, multiple-testing problem; the scorer's own fakes proof says pure noise essentially never passes the strict bar, but flexible tries weren't in that proof.
4. **The slack and the pie overlap**, so if a later build already scales to team totals (the pie), part of this gain may be taken already; I measured +1.7 points of carries beyond the pie alone, not beyond a better pie.
5. **Given-they-play only, and squared error only.** Nothing here says anything about who plays or about the 80% ranges.
6. **Targets gains are small** (+0.4 to +0.8%) and not clearly above zero in any single position cell.
7. **The scorer's 90% interval resamples weeks only.** The `ci.py` script (my own, in this folder, built from the scorer's functions, not a change to them) adds players; it uses a Poisson-weight bootstrap, an approximation to a true two-way resample.

## Files

`tries/` all 56 try files; `NOTES.md` the one line before each score; `out_*`, `s_*`, `s2_*`, `f_*`: raw score printouts; `ci.py` and `ci_*.txt`; `tokens.py` (given).
