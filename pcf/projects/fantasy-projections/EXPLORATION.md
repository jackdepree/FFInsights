# fantasy-projections v1: exploration

2022-2024, Saturday-run rows, half-PPR unless said, 13,257 player-games (players ECR ranked who then played). 2025 stays closed. **Range score** = the average miss of the q10, q50 and q90, in fantasy points; lower is better. A "gain" is the % of the other side's range score that we remove, with a 90% interval from resampling weeks.

**Verdict: go.** Our ECR-free projection ties the ECR bar, ECR added on top beats it by 0.6%, and both clearly beat the box-score lasso.

## 1. The noise ceiling

**Room (hindsight oracles)**: how much range score would go if the model were told the truth about one thing. Added to the test model (a lasso on the composed stat line and the experts, score 1.2422, average miss 3.97 points).

| Told | All | QB | RB | WR | TE |
|---|---|---|---|---|---|
| each player's actual share of the team's volume | 18.9% | 11.4 | 20.9 | 18.9 | 22.3 |
| actual volume (targets, carries, attempts) | 23.6% | 13.5 | 29.5 | 22.5 | 26.2 |
| actual volume and touchdowns | 57.9% | 62.0 | 62.6 | 53.1 | 57.7 |
| the team's actual fantasy points | 7.3% | 31.5 | 1.9 | 3.5 | 3.4 |

Volume is where the room is for RB, WR and TE. For QB, knowing how good the team's day is matters most. Touchdowns are most of the rest, and they're close to luck.

**Repeatability** (odd against even games of a player's season, 8+ games):

| | points | volume | points per touch | ECR bar's miss |
|---|---|---|---|---|
| QB | 0.81 | 0.78 | 0.87 | 0.25 |
| RB | 0.90 | 0.97 | 0.51 | 0.11 |
| WR | 0.87 | 0.93 | 0.40 | -0.10 |
| TE | 0.83 | 0.93 | 0.15 | -0.29 |

ECR's misses barely repeat by player (QB a little), so there is little "ECR is always wrong about this guy" to collect.

**Fit noise**: the same model on six row orders scores 1.2422 to 1.2435, a spread of **0.11%**. Read any gain under about 0.15% as noise-sized.

## 2. The bars

The ECR bar is the best of three fits of ECR to points: the lasso on rank, ecr_sd, position and rank band (the CEO's) won narrowly.

| Bar or baseline | half-PPR score | 80% coverage | PPR score |
|---|---|---|---|
| **ECR, lasso** | **1.2417** | 80.3% | **1.3769** |
| ECR, ridge | 1.2423 | 80.3% | 1.3773 |
| ECR, isotonic curve | 1.2448 | 80.0% | 1.3811 |
| box-score lasso | 1.3143 | 81.5% | 1.4562 |
| season average | 1.4029 | 81.7% | 1.5465 |
| rolling 4 games | 1.4269 | 81.7% | 1.5693 |
| last season | 1.4774 | 81.4% | 1.6367 |

## 3. The ladder

| Rung | What it is | Score | Cover | Against ECR bar | Against R0 lasso |
|---|---|---|---|---|---|
| R0 | box-score lasso | 1.3143 | 81.5% | -5.62% (-6.28 to -5.02) | |
| R0, tiered ranges | same, ranges by position and volume tier | 1.2685 | 82.0% | -1.94% (-2.53 to -1.37) | +3.48% (+3.21 to +3.77) |
| **R1** | composed stat line, team points from Elo | **1.2437** | 82.4% | -0.16% (-0.69 to +0.35) | +5.23% (+4.81 to +5.67) |
| R2 | R1 plus a walk-forward correction | 1.2441 | 82.4% | -0.19% (-0.73 to +0.30) | +5.20% (+4.78 to +5.63) |
| R3 | lasso straight on the experts' outputs | 1.2465 | 82.0% | -0.38% (-1.10 to +0.21) | +4.93% (+4.10 to +5.62) |
| **R4** | R2 plus ECR (this week and past weeks) | **1.2342** | 81.9% | **+0.60% (+0.23 to +0.96)** | +5.94% (+5.41 to +6.51) |
| R4 full | R2, experts and ECR together | 1.2386 | 81.5% | +0.26% (-1.13 to +1.17) | +5.57% |
| *R1, closing total* | *uses the closing line: not known on Saturday* | 1.2383 | 82.4% | +0.27% (-0.24 to +0.77) | +5.65% |

- **ECR-free track: matches the bar** (R1, R2 and R3 all have intervals including zero).
- **R4: beats the bar.** Gain by season: +0.65, +0.08, +1.13.
- **PPR**: R1 -0.03% (-0.54 to +0.46), R4 +0.80% (+0.41 to +1.16). **Standard** (no ECR bar built): R1 1.1242, R3 1.1242, R4 1.1147.
- R4's base (R2 or R3) was picked on the test score. The two differ by 0.2%.
- R1 against R3: +0.23% (-0.33 to +0.99), a tie. A tie goes to R1, which is simpler to explain.
- R2 adds nothing to R1 (-0.04%, -0.09 to +0.02). The stacking ladder stops at R1.
- **By position**, R1 against the bar: RB +0.8%, WR +0.6%, TE -0.4%, **QB -3.6%**. R4 closes QB to +0.1%.

Where we differ most from the bar (the top fifth of rows), R1 is closer only 48% of the time and scores 2.5% worse there. R4 is closer 51% of the time, +0.6% (-0.4 to +1.6).

## 4. Checks

- **Leak found and fixed.** The team-points anchor first had a fitted column with the same name as an actual outcome, so R1 saw real touchdowns and "beat" ECR by 4%. Fixed, with an assert. All numbers here are from after the fix.
- **Scramble check** (`07_leak_check.py`): every outcome from 2023 week 9 on was scrambled and the features rebuilt. None of 133 feature columns moved up to that week; the outcome columns did.
- **Planted effect** (W37): +3.45 points planted on 10 receivers was found as +2.63 (76%, the lasso shrinks it), gain +0.63% against a largest shuffled copy of +0.02%. With nothing planted: +0.06 and no gain. On one receiver it was found at +3.48, but with nothing planted the same player moved +0.91 and the score interval included zero both ways: **a one-player effect is too small to read** with this test.

## 5. Hunches and ideas

"Test model" is the lasso on the composed line and the experts. Every input test ran against 19 shuffled copies of the same columns. **Real?** = is the football claim true. **Pays?** = does it improve the held-out range score.

| Row | Who and odds | Result | Verdict | Real? | Pays? | In Claude's 80% range? |
|---|---|---|---|---|---|---|
| H265 VOE and WAR as inputs | CEO 40%, Claude 35% | -0.27% (-0.41 to -0.13), beats 1 of 19 copies; VOE alone -0.30%, WAR alone -0.10%; every season and QB, RB, WR negative | **failed** | not tested apart | no, slightly hurts | yes (-0.3 to +1.0, at the edge) |
| H266 the opposing defense | CEO 30%, Claude 35% | beside the test model with the closing total +0.13% (+0.04 to +0.22), beats 19 of 19 (best copy +0.12%); without the total -0.10% | **held, very small** (noise-sized) | yes | barely | yes |
| H266 side bet: beside the box-score lasso | Claude 65% | +1.31% (+1.00 to +1.64), 19 of 19; RB +2.6%, WR +1.1%, QB -0.2% | **held** | yes | yes, beside a model with no team total | |
| H267 Elo-minus-Vegas gap | CEO 20%, Claude 15% | players +0.10% (+0.03 to +0.17) beside the closing total; beside the opener -0.03%; team points -0.02% (-0.06 to +0.01); team yards +0.00% (-0.17 to +0.18) | **failed** (the one clear number is noise-sized and doesn't recur) | no | no | yes |
| H268 several grains of rates | CEO 25%, Claude 30% | beside the test model +0.35% (-0.07 to +0.94), 19 of 19; beside the box-score lasso +0.45% (+0.27 to +0.65), every season | **unclear, leaning held** | yes, beside a plain model | not clearly beside the experts | yes |
| H269 expert disagreement forecasts the size of the miss | CEO 30%, Claude 55% | points: top third of ecr_sd misses 6% more than the bottom (+1 to +11) with rank held tight (six-rank steps). With the four wide rank bands it's 63%, but that is mostly rank. Yards a touch: +3% (-2 to +8), nothing | **held for points, small; failed for yards a touch** | yes, small | no: ranges by ecr_sd third -0.7% (-1.0 to -0.4) | real: yes on the tight bands; pays: no, below |
| H269 side bet: running sum adds | Claude 30% | +0.09% (-0.11 to +0.28) | **failed** | | | |
| H270 ECR overreacts to efficiency more than volume | CEO 40%, Claude 35% | the bar's miss **leans with** last week's efficiency surprise, +0.036 points per point (+0.014 to +0.056), and not with volume, 0.000 (-0.024 to +0.023) | **failed: the opposite.** ECR slightly *under*-reacts to efficiency | no | no: correction -0.14% (-0.31 to +0.01) | pays: yes |
| H271 roles shape floor and ceiling | CEO 15%, Claude 40% | ranges by position, tier and role: -0.11% (-0.18 to -0.04) on R2, -0.46% on R4; coverage 82% | **failed** | not for ranges | no | yes on R2, no on R4 |
| I990 implied team points as the anchor | Claude 70% | closing total +0.62% (+0.17 to +1.36), 19 of 19; **opener (a Saturday line), 2023-24: +0.39% (+0.22 to +0.57)**, 19 of 19. Much of the closing gain is TE (+2.4%) | **held** | yes | yes | yes (+0.2 to +2.5) |
| I992 blend: bar + k × (ours − bar) | Claude 55% | +0.51% (+0.34 to +0.69), every season and position; k about 0.2 QB, 0.35-0.45 others. Ties R4 (-0.09%) | **held** | | yes | yes |
| I993 our edge is largest where experts disagree | Claude 60% | the opposite: R2 gains +0.7% in the calmest third and loses -2.0% in the most disputed; top minus bottom -2.7 points (-4.1 to -1.3). R4: -1.4 | **failed: the opposite** | no | | no |
| I994 ECR overreacts to last week | Claude 45% | correction on the bar -0.14% (-0.30 to +0.02); on R4 -0.25% | **failed** | no | no | yes |
| I995 composing pays most where volume just changed | Claude 50%, 2x | R2 over the lasso: changed rows +5.3%, all +5.2% (1.0x). Over the tiered lasso: +2.5% against +1.8% (1.4x). New team 1.9-2.8x on only 125 rows | **unclear** (small lean on the fairer comparison) | | | yes (1x to 4x, low end) |
| I996 ranges by role and own past spread | Claude 55% | -1.75% (-2.04 to -1.46) on R2; coverage 81% | **failed** | | no, hurts | no |
| I997 Kalman filter for volume and efficiency | Claude 30% | in place of the rolling windows +0.17% (-0.14 to +0.66), gain almost all TE; beside them -0.12% | **failed** (a tie goes to the simpler) | | no | yes |

**Other open ideas in IDEAS.md that fit this data:**
- **I8** (ECR under-projects home players): a reading, not its test. The bar's average miss in 2022-24 is +0.14 points at home and -0.35 away. Its test stays at night batch N11.
- **I6** (ECR over-projects questionable players): not run; it asks for new seasons (N11).
- **I945** (widen ranges after a wild week): not run; homed at D13. It would plug into these ranges.
- **I941** (prop-line moves and snaps): not run; needs collected prop lines.
- The rest belong to other experts' rounds or to the game layer.

## 6. Gains per season, per tested input

| Input | Beside | 2022 | 2023 | 2024 | Pooled |
|---|---|---|---|---|---|
| closing total (I990) | test model | +0.83 | +0.40 | +0.63 | +0.62 |
| opener total (I990) | test model | | +0.25 | +0.54 | +0.39 |
| VOE + WAR | test model | -0.28 | -0.29 | -0.23 | -0.27 |
| VOE | test model | -0.27 | -0.25 | -0.39 | -0.30 |
| WAR | test model | -0.13 | -0.12 | -0.06 | -0.10 |
| VOE + WAR, unit forecast 1h before kickoff | test model | -0.32 | -0.32 | -0.20 | -0.28 |
| defense | test model | -0.21 | -0.15 | +0.09 | -0.10 |
| defense | test model + closing total | +0.11 | +0.10 | +0.17 | +0.13 |
| defense | box-score lasso | +1.78 | +1.49 | +0.58 | +1.31 |
| Elo gap | test model + closing total | +0.21 | +0.01 | +0.07 | +0.10 |
| more grains | test model | +0.81 | +0.14 | +0.03 | +0.35 |
| more grains | box-score lasso | +0.41 | +0.45 | +0.51 | +0.45 |
| Kalman for rolling windows | test model | +0.61 | -0.09 | -0.04 | +0.17 |
| ECR (R4 over R2) | R2 | +0.21 | +1.20 | +1.03 | +0.80 |

Carried by one season: more grains beside the test model (2022), the Kalman swap (2022).

## 7. Against "What we expect"

**Matched:** clearly ahead of the lasso; R4 beats ECR; VOE/WAR, the Elo gap and grains each under 0.5%; 80% ranges held (82%).

**Went against:**
- **R1 ties the ECR bar** (-0.16%); the frame had it about 1.5% behind. Composing the parts does almost all the work by itself.
- **R2 closed no gap**, in ranges or otherwise. R1 had little gap left, and ranges by position and volume tier already do the job. The same tiered ranges alone lift the box-score lasso by 3.5%.
- **R4 gains 0.6%, not 1%**, and not clearly from the weeks we disagree most. There, R1 and R2 are wrong more often than the bar.
- **Disagreement is where ECR is best relative to us** (I993), the reverse of the idea. Experts who disagree may hold late information (injuries, role news) that our inputs don't see.
- **The team total is the largest useful input, but small** (+0.4 to +0.6%), and Elo's own points already carry about half of it (anchoring on Elo against no anchor: about +0.3%).

Claude's kickoff odds: R1 matches ECR (55%): yes. R1 beats ECR (12%): no. R1 beats lasso (85%): yes. R1 beats R3 (45%): tie. R2's gain is mostly ranges (65%): R2 had no gain. R2's ranges hold 75-85% (75%): yes. We're right more than half where we differ most (40%): no for R1 and R2.

## 8. The case against

- **The 0.6% is small.** It was +0.08% in 2023, its base rung was picked on the test seasons, and this exploration ran about 30 comparisons. The earlier-seasons check can't help (ECR starts 2020-21), so the 2025 vault is the real test.
- **The experts were built while looking at 2022-2024.** Their histories are walk-forward, but which experts and features exist was chosen on those seasons. Expect less on new ones.
- **We've already had one leak here.** It was caught because the result looked too good. A smaller one would not look strange; the scramble check covers player and team outcomes and snaps, not every source.
- **"Matches ECR" hides QB** (-3.6%) and a 2023 season 1% behind.
- **Only players who played are scored**, so who-plays (availability) isn't tested here. A live product has to get that right, and ECR updates until kickoff.
- **The closing-line numbers aren't a Saturday forecast.** The opener is the honest version, and it exists only from 2023.

## 9. Technical calls made (veto any)

1. R1's team points come from Elo (known Saturday). The closing line is reported flagged. The build should use the opener from 2023 (its test fits on closing lines and feeds the opener).
2. The anchor: team touchdowns and yards from implied points (fit on earlier seasons), split by each player's expected shares; yard scaling held to 0.7-1.3.
3. Every rung is a walk-forward by week from 2019, half-life 4 seasons, one lasso per position.
4. Ranges are earlier out-of-sample misses by position and volume tier.
5. Input tests add columns to a lasso on R1 plus the experts, since R1 itself has nothing to fit; copies are shuffled within week and position.
6. The WAR unit forecast is used from the previous game (the current one is stamped an hour before kickoff).
7. H269's rank control tightened to six-rank steps after the wide bands proved confounded with rank (decided after seeing the first number; both are shown).
8. H270/I994 corrections are fit on the bar's mean miss.
9. I997's drift and noise are fit on 2016-2018.
10. Data is read from the main checkout's `pcf/data` (`PCF_DATA_DIR`), read only; the cache is `pcf/data/interim/fp_explore`.

## 10. Open questions for the CEO

1. **What should v1 be judged on?** Our own projection ties ECR; adding ECR beats it by 0.6%. (a) Ship the ECR-added one as the product and keep the ECR-free one as the story of why. (b) Ship ECR-free and treat beating ECR alone as the next goal. It decides where the build's effort goes.
2. **QB is where we lose** (-3.6%). Before I look: what do you think the experts see in quarterbacks that our numbers don't?
3. **We lose most where experts disagree** (I993). What do you think they're arguing about in those weeks? Your answer picks the input we'd chase.

## 11. Go or no-go

**Go.** R1 already ties the bar, R4 and the blend beat it, ranges are calibrated, and the oracles show about 19-24% of the range score sitting in volume.

For the brief: ship R1 (the composed line) with the opener total; add ECR as a separate track (R4 or the I992 blend, which is the simpler); leave out VOE, WAR, role-based ranges, the Kalman filter and the Elo gap; look at QB first.

## Scripts (`explore/`)

`01_bars.py` (bars, ~15 min), `02_frame.py` (one row per player-game), `03_ladder.py`, `04_ceiling.py`, `05_tests.py` (planted check and input tests), `06_ecr_tests.py`, `07_leak_check.py`, `08_team_gap.py`; shared `common.py` and `engine.py`. Run from `pcf/` with `uv run python projects/fantasy-projections/explore/<script>`. Nothing went into the package: nothing here is shared yet. The walk-forward-ranges code is the piece the build should lift.

Round 2: `09_miss_map.py` (the map, I1002-I1004), `10_qb.py` (the starter fix, I1000, I1001, H272, whose trait), `11_methods.py` (I1005, H274), `12_news.py` (H273, I1006), `13_disputed_check.py` (the ecr_sd thirds), shared `round2.py`. They read round 1's cache (`data/interim/fp_explore`); run `10_qb.py` before `12_news.py`.

## 12. The CEO's answers (2026-12-21)

- **What v1 is judged on:** "I think version 1 should definitely be judged on if we can beat ECR without any input from ECR. That would be the absolute peak goal." Both tracks stay: "We should have both an ignorant and an aware model so they can show, just like you say, why we fail on some things." So the ECR-free track's bar is now **beat** ECR (it ties today), and the ECR track (R4, or the simpler I992 blend) ships beside it.
- **The verdicts:** "I don't object to any of your proposed verdicts." H265-H271 closed as proposed.
- **Next:** "I want to go deeper and deeper and deeper, start broad, go deep." A second round of exploration: **where ECR beats us, and why**, before the brief.
- **QB, in the CEO's words (a hunch once it has a confidence):** "the experts are looking at things like accuracy and decisions ... because they can actually watch the games ... the decision isn't tracked. I think we could look at it a little bit more closely with ... the FTN ... data ... first read, second read, third read for the quarterback ... which quarterbacks perform well on the first read ... and is that associated with more of the quarterback, or is that associated with wide receiver performance, or does that mean the quarterback is having easy throws or they're doing harder throws?"

## 13. Round 2: where ECR beats us (Claude, 2026-12-21)

**What the data already says** (from round 1 and the code):
- **QB is the loss** (-3.6%), and 2023, the season with the most starting-QB changes, is the weak year.
- **R1 never read qb-talent.** The QB line uses the crude forecaster's passing yards and a decayed passing-TD rate; qb-talent's in-season rating (pooled two seasons plus the opponent, +2.34% on next game, F181) was left out. A processing gap, not a data gap.
- **The QB oracle:** knowing the team's actual points removes 31.5% of the QB's range score (2-4% for the others). A QB's day is his team's day, and our QB touchdowns aren't tied to team points.
- **The disputed weeks are where ECR wins** (I993: -2.0% in the most disputed third). Experts disagree most when there is news: a status change, a teammate out, a first start.
- **ECR's misses barely repeat by player** (0.11 to 0.25 split-half, -0.29 TE): ECR isn't always right about the same players; it's right in certain *weeks*.
- **qb-talent already read FTN:** the first-read rate is the QB's (repeats 0.33, follows a mover 138%) but added about 0% beside his EPA (qb-talent's exploration). Efficiency **by read** (how well he does on the first read against later ones) was never tested.

**Ideas, each with odds before any test** (target: the gap between R1 and the ECR bar, half-PPR range score, 2022-2024; home: this second round):

| Id | Where and why | Odds | Middle (80% range) |
|---|---|---|---|
| I1000 | **QB: plug in qb-talent's in-season rating** for passing efficiency (processing) | 55% it closes a third or more of QB's 3.6% gap | closes 1.2 points of the 3.6 (0.2 to 2.5) |
| I1001 | **QB touchdowns from team points:** his passing TDs as the implied team TDs times his team's passing-TD share, in place of his own decayed rate | 50% | +1.0% on QB (-0.3% to +2.5%) |
| I1002 | **The QB gap by stat:** split the gap into passing yards, passing TDs, interceptions, rushing yards and rushing TDs. The largest part is passing TDs (45%), rushing (35%), passing yards (15%), interceptions (5%) | a map, not a bet | |
| I1003 | **News weeks:** ECR's edge sits in weeks with a status change for the player or a same-position teammate (questionable, out, a first start, back from injured reserve). Over half of ECR's edge in the disputed third is in news weeks | 60% | half to two thirds of the edge (35% to 85%) |
| I1004 | **Early season and new faces:** ECR's edge is largest in weeks 1-4 and for rookies and movers (offseason reports, camp, depth charts) | 55% | weeks 1-4 carry twice their share of the gap (1x to 3.5x) |
| I1005 | *Exploratory:* **a shallow tree on R1's inputs** (depth 3, boosted, walk-forward) finds the interactions the lasso can't, with no ECR | 30% | +0.3% (-0.4% to +1.0%) |

**The method: a miss map.** Every row's gap (R1's miss minus the bar's), summed by lens: position, stat part, week of season, news status (the player's and his position group's injury report), rookie or mover, the game's total, the player's tier, and the disputed third. Cells ranked by total points lost, so the deep dive goes where the points are. It reuses `miss-lenses`' fixed lenses.

**The CEO's round-2 hunches (2026-12-21; rows in `HUNCHES.md`):**
- **H272**, the CEO 30%, Claude 20%: charted decisions and accuracy (reads, accuracy, separation, contested catches) show more for a QB.
- **H273**, the CEO 15%, Claude 20% (10% with the interval clear): around a long injury return or departure, roles and performance forecast the position group better than ECR. Plain twin: I1006.
- **H274**, the CEO 10%, Claude 50% (10% that it clearly wins): a very simple neural net ties or beats the linear regression.

**How the model is fit** (asked by the CEO, 2026-12-21): one table, one row per player-game, every column known by the Saturday run; target half-PPR points. Each week is forecast by a lasso per position trained on all earlier weeks (recency-weighted, half-life 4 seasons). R1 isn't fit: it's arithmetic on the experts' forecasts. R3 is "everything in the table, one regression". A lasso is additive: each column gets its own slope, so a combination effect needs its own column or a tree (I1005). Hunch tests add one group of columns at a time, against the same table without them and 19 shuffled copies, so each hunch gets its own verdict; the shipped model takes every column that passed.

**Next:** a Sonnet session runs round 2 (the miss map, I1000-I1006, H272, H273, H274) and adds sections 14 on to this file.

## 14. Round 2: the miss map (2026-12-21)

**Lost** = R1's range score minus the ECR bar's, summed over rows (positive: the bar is better there). R1 loses 25.7 points in all over 13,257 rows (0.16%), so the total is a small difference between large pieces: QB +90.6, TE +9.8, RB -36.5, WR -38.1. By season: 2022 -26.5, 2023 +57.2, 2024 -5.0.

**Top 10 cells** (position × lens, at least 50 rows; cells overlap, so they don't add up):

| # | Cell | Rows | Points lost | % of the bar's score there | Per row, 90% |
|---|---|---|---|---|---|
| 1 | QB, weeks 5+ | 1,137 | 70.4 | 3.4% | 0.02 to 0.11 |
| 2 | QB, no news | 1,106 | 66.2 | 3.3% | 0.03 to 0.09 |
| 3 | QB, veteran on the same team | 955 | 42.6 | 2.4% | 0.00 to 0.08 |
| 4 | QB, ECR 13-24 | 496 | 42.0 | 4.7% | 0.03 to 0.14 |
| 5 | QB, ecr_sd bottom third | 456 | 37.9 | 4.4% | 0.02 to 0.14 |
| 6 | QB, game total 41-44.5 | 518 | 35.4 | 3.9% | 0.01 to 0.13 |
| 7 | QB, ecr_sd middle third | 454 | 32.2 | 4.0% | 0.02 to 0.12 |
| 8 | QB, a regular teammate newly out | 157 | 29.7 | 10.5% | 0.07 to 0.31 |
| 9 | QB, moved teams | 259 | 26.1 | 5.6% | 0.01 to 0.19 |
| 10 | QB, any news | 257 | 24.4 | 4.9% | -0.02 to 0.21 |

All ten are quarterbacks: the QB loss is spread over every kind of week, not one kind. Outside QB the largest are WR ECR 25-36 (21.5), WR ECR 1-12 (19.0), RB with a regular newly out (17.3, 7.9% of the bar's score), RB with a teammate on the report (15.0) and RB weeks 1-4 (14.9).

**Over all positions, the split that matters is rank.** On players ECR ranks in the top 36, R1 loses 170 points (1.8%): QB 3.3%, WR 1.8%, RB 1.0%, TE 0.9%. On players ranked 37+ it gains 144 (2.0%): RB 3.2%, WR 2.0%, TE 0.7%. **ECR is better on the players you start; we're better on the deep bench.** The other large pooled cell is a week with a regular newly out at the player's position (+54, 3.4%).

**R1's parts against the bar (I1002).** The bar has no stat line, so this splits the part of its disagreement with R1 that turns out right, in squared error (not range score: on RB and WR the two disagree, with the bar ahead on squared error and R1 ahead on range score).

| | passing TDs | passing yards | rushing yards | rushing TDs | receiving yards | catches | interceptions |
|---|---|---|---|---|---|---|---|
| QB | 46% | 42% | 7% | 11% | | | -4% |
| RB | | | 52% | 31% (all TDs) | 15% | 3% | |
| WR | | | 1% | 26% (all TDs) | 62% | 12% | |
| TE | | | 4% | 24% (all TDs) | 54% | 17% | |

### 14a. Two faults in round 1, found by the map

**1. R1 starved the starting QB of passing touchdowns.** Round 1's anchor split a team's implied passing TDs by each rostered QB's conditional rate, backups included, so the ranked starter got about 61% of them: 0.91 predicted against 1.28 actual, and R1's QB mean sat 2.5 points low. The fix (`round2.fixed_r1`: the expected starter gets the team's implied passing TDs times his forecast snap share; all Saturday-known) cuts that miss to 1.1 points and the squared error from 63.3 to 57.8 (bar 54.6). **It barely moves the range score**: QB +0.12% (-0.54 to +0.78), gap to the bar -3.62% to -3.50%, because ranges built from earlier misses had already absorbed the average shortfall. It does help a fitted model on top: a lasso on the fixed line is -2.96% on QB against -3.55% on the old one. The build takes the fix.

**2. "We lose most where experts disagree" (I993) is not true.** Round 1 cut ecr_sd into thirds with a count that included rows with no ecr_sd, mostly players ranked 37+. So its "most disputed third" held **no one ranked 37+**, and its calmest third was 79% of them: it was measuring rank. With the thirds cut correctly (`13_disputed_check.py`):

| R1, R2, R4 against the bar | calm third | middle | disputed |
|---|---|---|---|
| R1 | +0.34% (-0.44 to +1.10) | -0.66% | **-0.17% (-1.15 to +0.71)** |
| R2 | +0.31% | -0.70% | **-0.21% (-1.26 to +0.71)** |
| R4 | +0.71% | +0.38% | **+0.73% (-0.02 to +1.46)** |

No third differs from another. Proposed: **I993 becomes unclear or failed with no "opposite"**, and section 10's third question to the CEO falls away. Round 1's H269 verdict used the tighter six-rank control and stands; its "ranges by ecr_sd third" test used these thirds and should be re-run before anyone leans on it.


## 15. Round 2: the tests

All gains are the share of the other side's range score removed (positive: better), 2022-2024, half-PPR, with 90% intervals from resampling weeks. "19/19" means the real column beat all 19 shuffled copies.

### Verdicts (proposed; `HUNCHES.md` and `IDEAS.md` not edited)

| Row | Claim | Result | Verdict | Real? | Pays? | In Claude's 80% range? |
|---|---|---|---|---|---|---|
| **H274** (CEO 10%, Claude 50%) | A very simple neural net ties or beats the lasso | **+0.59% over the lasso (+0.10 to +1.37)** | **held** (it beats it) | yes | yes | no, above it (+0.5) |
| **H273** (CEO 15%, Claude 20%) | In return and departure weeks we forecast the group better than ECR | -0.59% against the bar (-2.10 to +0.90) | **failed** | no: in departure weeks ECR is clearly better | vacated-live does, +0.9% in departure weeks | yes |
| **H272** (CEO 30%, Claude 20%) | Charted reads, accuracy and separation add for a QB | -0.17% (-0.62 to +0.22), 0/19 | **failed** | some are traits (below) | no | yes |
| I1000 (55%) | qb-talent's rating closes a third of QB's gap | +0.15% on QB (-0.27 to +0.58); closes about 4% of the gap | **failed** | the rating is (F181) | no | no, below it |
| I1001 (50%) | QB passing TDs from team points | +0.28% (-0.38 to +0.90); the team share itself 1/19 | **failed** | no | only through the starter fix (14a) | yes |
| I1003 (60%) | Over half of ECR's edge in the disputed third is news weeks | no edge there to split | **unclear** | - | - | can't be scored |
| I1004 (55%) | ECR's edge is weeks 1-4, rookies, movers | weeks 1-4: 7.9x their share, interval includes zero | **unclear** | - | - | no, above 3.5x |
| I1005 (30%) | A shallow tree finds interactions | +0.14% over R1 (-0.18 to +0.49) | **failed** | - | no (tie; simpler wins) | yes |
| I1006 (35%) | Roles and vacated-live pay in every week | +0.00% (-0.15 to +0.18) as a bundle | **failed** as a bundle | vacated-live: yes, small | vacated-live alone +0.16% (+0.02 to +0.31), 19/19 | yes |

### 15a. QB (`10_qb.py`)

Gains on QB rows. "Fixed" is the line with 14a's starter fix.

| Test | Against | Gain (90%) | 2022 / 2023 / 2024 | Shuffled |
|---|---|---|---|---|
| I1001: team-share TDs | R1 | +0.28% (-0.38 to +0.90) | +0.29 / +0.30 / +0.24 | |
| I1001: team share alone | fixed R1 | +0.16% (-0.31 to +0.63) | +0.59 / -0.03 / -0.09 | 1/19, largest +0.81 |
| I1000: rating beside R1 | lasso on R1 | +0.15% (-0.27 to +0.58) | +0.57 / +0.32 / -0.51 | 19/19, largest +0.14 |
| I1000: rating beside fixed | lasso on fixed | -0.11% (-0.60 to +0.42) | | 3/19 |
| H272: all charted columns | R1 + rating | -0.17% (-0.62 to +0.22) | -0.15 / +0.44 / -0.89 | 0/19, largest +0.24 |
| H272: by-read efficiency | R1 + rating | -0.14% | 0.00 / +0.68 / -1.22 | |
| H272: accuracy rates | R1 + rating | +0.01% | | 5/19 |
| H272: receivers' separation | R1 + rating | +0.05% | | 5/19 |

- **Planted checks:** +1 point per standard deviation was found for the rating (+1.44%, 19/19), first-read EPA (+1.04%, 19/19) and separation (+1.54%, 19/19); +0.5 for the rating gave +0.67% (19/19). So these nulls rule out effects of about 0.5-1% or more, not smaller ones.
- **Charting is only from 2022:** 53% of QB rows in 2022 have a charted history, 85% in 2023, 92% in 2024. H272 has less data than the other tests.
- **The gap to the bar** with the rating beside R1: -3.55% to -3.40%.

**Whose trait is it** (the CEO's question; 125 QB-seasons, 46 who stayed, only 10 who moved, 28 team-seasons with a new main QB; correlations):

| Column | Split-half | QB stays | QB moves | Team changes QB | With depth of throw | With separation |
|---|---|---|---|---|---|---|
| First-read EPA | 0.34 | 0.41 | -0.08 | -0.16 | 0.00 | 0.17 |
| Later-read EPA | 0.05 | 0.10 | 0.66 | 0.08 | 0.05 | 0.11 |
| First-read share | 0.52 | 0.40 | 0.62 | 0.50 | 0.22 | -0.23 |
| Catchable rate | 0.45 | 0.31 | 0.49 | 0.17 | -0.34 | 0.01 |
| Interception-worthy rate | 0.20 | 0.23 | 0.17 | 0.40 | 0.31 | -0.13 |
| Contested rate | 0.25 | -0.02 | -0.40 | -0.01 | -0.13 | -0.25 |
| Receiver separation | 0.45 | 0.36 | -0.25 | 0.23 | -0.12 | 1.00 |

- **How often he throws to his first read and how catchable he is look partly like the QB's:** both follow him to a new team. Catchable rate also goes with shorter throws, so part of it is easy throws.
- **First-read efficiency doesn't follow a mover** (10 movers: weak evidence either way). Later-read efficiency barely repeats within a season.
- **Separation belongs to the receivers or the scheme,** not the QB.
- None of this moved the fantasy forecast. A trait that's real and doesn't pay here may matter for another target.

### 15b. I1003 and I1004 (the miss map, `09_miss_map.py`)

- **I1003:** with the thirds cut correctly (14a), ECR's edge in the disputed third is +1.2 points in all: noise. The claim's premise is gone, so its share has no meaning. What the data does show: news weeks are 26% of all rows and 56% of the whole gap (45% with the lasso), but per row the news-minus-no-news difference has an interval that includes zero.
- **I1004:** weeks 1-4 are 16% of rows and 129% of the (very small) net gap; per row +0.015 against -0.001, 90% difference -0.0005 to +0.032. Lean yes, not clear. For QB, weeks 1-4 are only 1.3x and movers 1.5x. Movers overall 4.4x, interval includes zero. Rookies: R1 is **better** than ECR on rookies overall, though not at QB (2.2x).

### 15c. The tree and the net (`11_methods.py`), no ECR

Same columns and rows as R3's lasso.

| | Score | vs R3 lasso | vs R1 | vs ECR bar | QB / RB / WR / TE vs bar |
|---|---|---|---|---|---|
| R3 lasso | 1.2465 | | | | |
| Tree (I1005) | 1.2419 | +0.37% (-0.16 to +1.16) | +0.14% | -0.02% (-0.50 to +0.44) | -1.6 / +0.5 / +0.5 / -0.9 |
| **Net (H274)** | **1.2391** | **+0.59% (+0.10 to +1.37)** | +0.37% (+0.08 to +0.67) | +0.21% (-0.30 to +0.67) | -1.0 / +1.2 / +0.3 / -0.5 |

- **Net by season against the lasso:** +1.53 / -0.12 / +0.30. Each single seed also beat the lasso (1.2393 to 1.2416).
- **Net against the tree:** +0.23% (+0.03 to +0.41).
- **Planted check:** with a ±2-point interaction planted, which a lasso can't see, the tree beat the lasso by 6.8% and the net by 5.7%.
- **The net is the best ECR-free model so far, and still a tie with the bar.** Its QB gap is -1.0% (-2.9 to +0.8), against R1's -3.6%.

### 15d. Return and departure weeks (`12_news.py`)

A **return** week: a regular (40%+ of snaps) plays after 3+ team games out. A **departure** week: a regular who played the last game doesn't play. Columns: last season's role table and vacated-live.

| Rows | Share of all | Columns add (lasso on R1) | R1 vs bar | R1 + columns vs bar |
|---|---|---|---|---|
| All (I1006) | 100% | +0.00% (-0.15 to +0.18) | -0.16% | -0.19% (-0.67 to +0.26) |
| Return or departure (H273) | 13% | +0.70% (+0.28 to +1.14), 19/19 | -1.32% | -0.59% (-2.10 to +0.90) |
| Return | 5% | +0.18% (-0.30 to +0.66) | +2.43% (-0.53 to +5.60) | +2.76% (-0.06 to +5.87) |
| Departure | 9% | +0.86% (+0.34 to +1.44), 19/19 | **-3.39% (-4.90 to -1.95)** | -2.45% (-4.05 to -0.89) |
| Neither | 87% | -0.11% | +0.03% | -0.13% |

- **The CEO's guess flips between the two.** Around returns we're already ahead of ECR (on R1 alone, all three seasons; the interval just includes zero). Around departures ECR is clearly ahead: it knows who takes over better than our numbers do.
- **Vacated-live is the part that works:** RB in departure weeks goes from -7.9% to -3.8%, TE from -0.1% to +2.7%. It has no QB rows. The role table adds nothing (-0.08% on all rows).
- **Seasons** (columns, return or departure): +0.04 / +0.92 / +1.19.
- **Planted checks:** +1 point per standard deviation of vacated snap-share change: +7.76% on return and departure rows, +3.23% on all rows, against largest shuffled +0.14% and +0.01%. The all-rows null is a real null down to far below that size.
- Vacated-live is on only 84-88% of RB, WR and TE rows; the role table on 76-79%.

## 16. The round-2 picture

**Where the points are lost** (R1 against ECR):
1. **Quarterbacks,** in every kind of week (3.6%).
2. **Players you'd start** (ECR top 36): 1.8%, every position. We make it back on ranks 37+.
3. **Departure weeks:** 3.4%, with RB at 7.9% and QB at 10.5%.

**Missing data or missing processing?**

| Loss | What round 2 says | Confidence |
|---|---|---|
| QB | **Partly processing.** A real fault was found (14a), and the net cuts the QB gap from 3.6% to about 1.0% with no new data. More QB information (the talent rating, charting, team TD share) added nothing | medium-low: the QB intervals are wide |
| Departure weeks | **Both.** Vacated-live, which we already had, recovers about a quarter of the gap. The rest is who takes over: possibly practice reports and coach talk we don't have | medium for the first, low for the second |
| Return weeks | No loss to explain | |
| Early season | Unclear whether it's a loss | |

**Not tested: the pieces together.** The fix, the net, vacated-live and the QB rating were each measured against their own base. Their gains won't simply add.

## 17. What went against the plan

- **The QB plan failed.** The three QB ideas aimed at information (rating, team TDs, charting) added almost nothing. The fault that was real (the starter's share of passing TDs) was in our own arithmetic, was not on the plan, and barely moves the score.
- **Round 1's "disputed weeks" result was an artefact** (14a), and I1003 was built on it.
- **The net beat the lasso.** Claude expected a tie at best (middle -0.3%), leaning on VOE's failed net (F47). On a table of expert forecasts it worked.
- **R1, pure arithmetic, is still within 0.4% of the best model.**

## 18. The case against

- **H274's win leans on 2022 and TE.** 2023 is negative, 2024 small. TE's interval includes zero. It is one of about a dozen comparisons on the same three seasons, and the tree's and net's settings were tried once. Against the bar it's still a tie.
- **The miss map is description.** Its cells overlap, were not set in advance as tests, and R1's total gap (25.7 points) is so small that shares of it swing wildly.
- **The starter fix was chosen after seeing the miss.** It was the second of two tries (below), on the same seasons it's scored on.
- **Departure weeks are flagged at inactives.** A Saturday user doesn't know every departure yet, so the gain available live is likely smaller than the score on those rows suggests. The columns themselves are Saturday-safe.
- **The nulls are only as sharp as their planted checks:** QB effects under about 0.5% could be hiding.

## 19. Technical calls made (veto any)

1. **Lost = R1's miss minus the bar's,** summed over rows. Cells under 50 rows aren't ranked.
2. **Regular = 40%+ of snaps** over his last four games; long absence = 3+ team games.
3. **News and departure flags** use who actually played. They choose rows and are never model inputs.
4. **The starter fix, second try.** The first split the team's TDs across all QBs by snap share times chance of playing (+0.37%, mean miss 2.46 to 2.13). The one kept gives the expected starter the team's implied TDs times his snap share (mean miss to 1.10; QB +0.12% range score). The expected starter is Saturday-known.
5. **The QB rating** is `next_game_epa_per_dropback_rung2`, taken from the latest earlier row where a QB has none this week (710 of 8,111).
6. **FTN lagged two weeks** (known 14 days after a game).
7. **The tree:** depth 3, rate 0.03, minimum child weight 20, rounds by early stopping on the training window's latest weeks. **The net:** one hidden layer of 8 or 16 units chosen per season, weight decay 0.05, early stopping, five seeds averaged.
8. **The corrected ecr_sd thirds** replace round 1's.
9. **Round 1's cached tables were copied** from its worktree, not rebuilt.

## 20. Open questions for the CEO

1. **Should the net ship?** It beat the lasso, but it's harder to explain and the win leans on one season. *Options:* (a) ship the net beside the lasso and judge them on the next build's harness; (b) keep the lasso; (c) R1 alone, the simplest, within 0.4%. Claude leans (a).
2. **Departure weeks: go after who takes over?** This is where ECR is most clearly ahead. *Options:* (a) a better vacated-opportunity input (depth charts, who took the work last time), free and testable; (b) news text, which free history mostly doesn't cover; (c) leave it to the ECR track. Claude leans (a).
3. **Your read on QBs, before Claude's:** with charting and the talent rating both adding nothing, what do you think ECR sees in a quarterback's week that we don't?

## 21. Recommendation for the brief

- **Fix the starter's passing TDs** (14a): a bug, whatever its score.
- **Ladder for the ECR-free model:** R1, lasso, small net. Include vacated-live. Drop the role table, the charted QB columns and the QB rating from the points model.
- **Judge it on the bar overall, with three cuts reported every run:** QB, ECR top 36, departure weeks.
- **Correct I993** and re-run H269's ranges-by-disagreement test before using it.
- **Two ideas from this round** (not yet in `IDEAS.md`), both for the brief's build:
  - **I1010** (Claude 45%; middle +0.3%, 80% -0.2% to +0.8%): the net on the fixed line plus vacated-live beats R1 with the interval clear.
  - **I1011** (Claude 25%; middle +0.2% on QB, 80% -0.3% to +0.9%): the QB's missing receivers and linemen (their vacated targets and snaps) add to his projection.

## 22. The CEO's answers to round 2 (2026-12-21)

- **The net ships beside the lasso** (1a), both judged on the build's harness. **Departure weeks: a better who-takes-over input** (2a; I1012).
- **H272-H274 closed as proposed** (no objection).
- **Ready to build:** "given that we're tying ECR, that's great. I think we can ship it. It's ready to build, and we can always come back for version 2 and version 3." The brief is next.
- **Why the net worked** (the CEO's reading): it learns the interactions among a few condensed inputs; the experts condense the data. Recorded as H275, confidence pending. (Round 2's net: one hidden layer of 8 or 16 units on 18 expert columns.)
- **What ECR sees at QB** (the CEO): the footage: separation, decisions, the defense, the pressure, and whether the run game is working, which takes pressure off the QB. Recorded as H276, confidence pending.
