# Lap 1's search log (Sonnet session, 2026-12-22/23)

Order of work: lines are written **before** each try runs. "Odds" = my chance the try passes the search bar (random columns pass 20%, so anything near 20-25% is no better than luck). "Direction" = which side the information should push; a result against it is not a pass for that claim. Direction sign is checked after each run by `tries/tools.py` (correlation of the column with over minus the stat's over rate: descriptive, not a score).

## Pre-written lines, batch 1 (the CEO's six hunches and their plain twins), written before any of them ran
| # | try | claim | direction | odds (search bar) |
|---|---|---|---|---|
| 1 | e2_line_move (the scorer's plumbing example, run once to check the pipe; counts as a try; NOT blind: the open-to-close move was seen on 2024/25) | the move continues | with the move | 45% (seen) |
| 2 | t02_h291a_qb_change | H291a and I1092 (the same try: a receiver's line when his QB changes; no condition to drop) | under (backup throws less) | 25% |
| 3 | t03_h291b_best_targets_out | H291b: a QB's passing line when his best targets are out | under | 22% |
| 4 | t04_h291c_qb_quality | H291c: better QB (yards per attempt) pushes his receivers' overs | over | 22% |
| 5 | t05_h291d_qb_lift | H291d: QB lift score (teammates beat their own average) + spread of targets, earlier games only | over | 22% |
| 6 | t06_h291d2_qb_new_players | H291d second form: his record with new receivers, applied to new receivers | over | 20% |
| 7 | t07_h292a_defense_gives_up | H292a and I1093 (same try): defense's allowed by position | over when it allows more | 22% |
| 8 | t08_h292b_steer_to_weak_run_d | H292b: run-weak defense raises backs' rushing | over | 22% |
| 9 | t09_h292c_star_attention | H292c: teammates of a star vs stingy pass defense gain | over | 20% |
| 10 | t10_h292d_recent_fades | H292d: lately-high allowed fades | under | 20% |
| 11 | t11_h293a_offense_repeats | H293a: his own average above the line, against a stingy defense (line cut too far) | over | 22% |
| 12 | t12_h294_backup_quick_catcher | H294: backup QB expected, quick-catch receiver gains | over | 20% |
| 13 | t13_i1095_quick_catcher_any_qb | I1095: same profile, any QB | over | 20% |
| 14 | t14_h295_own_questionable | H295: his own Questionable tag, line too high | under | 22% |
| 15 | t15_h295_teammates_questionable | H295: teammates Questionable, line short | over | 22% |
| 16 | t16_i1096_any_teammate_absence | I1096: Out+Doubtful+Questionable together | over | 25% |
| 17 | t17_i1097_next_man_star_out | I1097: next man gains when the star is out | over | 25% |
| 18 | t18_h296_qb_decides_heir | H296: the QB's earlier no-star games say who gains | over | 20% |

Not tried: H293b (combine numbers): there is no combine table in the data (dictionary says so). H294's "star-out" reading: the CEO excluded it. I1094's first half (offense repeats more than defense) is a "real" check, not a try.

## Results

(results of tries 1-18 follow in the final table; written below once all runs are in.)

## Pre-written lines, batch 2 (my own ideas; written before running)
| # | try | claim | direction | odds (search bar) |
|---|---|---|---|---|
| 19 | t19_own_shipped_forecast_vs_line | our shipped targets/carries forecast, turned into yards or catches, against the line (2024 only data: empty on gate) | over when forecast above line | 25% |
| 20 | t20_own_history_vs_line | his 8-game average against the line | over when above | 18% |
| 21 | t21_own_hot_hand | last 3 above last 8 | over | 15% |
| 22 | t22_own_yards_vs_catches_lines | one player's catches line x his yards per catch against his yards line | over for yards if catches line implies more | 22% |
| 23 | t23_own_game_environment | implied total (pass, catches), spread (rush) | over with more points / bigger favourite for rushing | 18% |
| 24 | t24_own_snap_trend | snap share last game above his 8-game share | over | 18% |
| 25 | t25_own_volatility | sd8/line | over (longer tail above the line) | 15% |
| 26 | t26_own_defenders_out | opponent defenders out | over | 20% |
| 27 | t27_own_new_situations | rookies under, new veterans over | as stated | 15% |
| 28 | t28_own_shipped_snap_vs_share | shipped expected snap share above his 8-game | over | 18% |
| 29 | t29_own_volume_matchup | team attempts/carries + opponent allowed | over | 18% |
| 30 | t30_own_home_rest | home and rest days | over for home / rest | 12% |

## Pre-written lines, batch 3 (after seeing batch 1-2's passers; written before running)
| # | try | claim | direction | odds (search bar) |
|---|---|---|---|---|
| 31 | t31_own_team_volume_estimate | catches/yards estimate from target share x team attempts, against the line (runs on both stages, unlike t19) | over when above the line | 22% |
| 32 | t32_own_defenders_out_by_unit | second form of t26: each defensive unit apart | over | 20% |
| 33 | t33_own_qb_line_vs_receivers_lines | the QB's passing line against his receivers' summed lines: a gap says one side is off | receivers over when the QB's line is above their sum; QB under | 22% |
| 34 | t34_own_line_size | log of the line | unknown; written as "high lines go over less" (under) | 15% |

## All tries: the table (generated from the scorer's log by `tries/make_table.py`; the search stage, 2024)
"Odds" = my chance of passing the search bar (random columns: 20%). "Quarter that moves furthest" = the stat with the biggest absolute gain. "Direction seen" = sign of the column's correlation with over, descriptive (`tries/tools.py`). Tries 2-18 were one run each; nothing was re-run with a changed setting. Two forms of a claim at most: H291d (t05, t06) and H292/t26 (t26, t32).

| # | try | claim | direction written | odds | gain (90% interval) | copies beaten | quarter that moves furthest | direction seen | search bar |
|---|---|---|---|---|---|---|---|---|---|
| 1 | e2_line_move | plumbing: the line's move continues (NOT blind) | with the move | 45% | +0.052% (-0.023 to +0.154) | 19/19 | receptions +0.152% | n/a (seen before) | PASS (not blind) |
| 2 | t02_h291a_qb_change | H291a/I1092 QB change, receivers | under | 25% | -0.010% (-0.025 to +0.004) | 8/19 | rushing_yards -0.032% | none (+0.003) | no |
| 3 | t03_h291b_best_targets_out | H291b QB's line, best targets out | under | 22% | -0.008% (-0.014 to -0.002) | 6/19 | passing_yards -0.071% | ~0 (+0.010), wrong side | no |
| 4 | t04_h291c_qb_quality | H291c better QB lifts receivers | over | 22% | -0.055% (-0.103 to -0.017) | 0/19 | receiving_yards -0.084% | none (-0.000) | no |
| 5 | t05_h291d_qb_lift | H291d QB lift score + target spread | over | 22% | -0.018% (-0.046 to +0.010) | 10/19 | receiving_yards -0.047% | lift -0.005, spread -0.014: wrong side | no |
| 6 | t06_h291d2_qb_new_players | H291d QB with new receivers | over | 20% | -0.006% (-0.033 to +0.022) | 10/19 | rushing_yards -0.021% | +0.018 right side | no |
| 7 | t07_h292a_defense_gives_up | H292a/I1093 allowed to position | over | 22% | -0.016% (-0.058 to +0.027) | 6/19 | rushing_yards +0.068% | +0.009 right side | no |
| 8 | t08_h292b_steer_to_weak_run_d | H292b run-weak D, backs' rushing | over | 22% | +0.001% (-0.052 to +0.050) | 14/19 | rushing_yards +0.005% | +0.023 right side | no |
| 9 | t09_h292c_star_attention | H292c star's teammates vs stingy D | over | 20% | +0.024% (-0.034 to +0.087) | 18/19 | receptions +0.050% | +0.024 right side | PASS |
| 10 | t10_h292d_recent_fades | H292d recent surge fades | under | 20% | -0.019% (-0.053 to +0.016) | 7/19 | passing_yards -0.082% | +0.003 none | no |
| 11 | t11_h293a_offense_repeats | H293a own average > line vs stingy D | over | 22% | +0.015% (-0.007 to +0.038) | 19/19 | rushing_yards +0.031% | +0.016 right side | PASS |
| 12 | t12_h294_backup_quick_catcher | H294 backup QB x quick catcher | over | 20% | -0.013% (-0.046 to +0.020) | 1/19 | receiving_yards -0.018% | -0.003 none | no |
| 13 | t13_i1095_quick_catcher_any_qb | I1095 quick-catch profile, any QB | over | 20% | -0.003% (-0.045 to +0.038) | 16/19 | receiving_yards -0.021% | +0.024 right side | no |
| 14 | t14_h295_own_questionable | H295 own Questionable tag | under | 22% | -0.000% (-0.000 to +0.000) | 0/19 | receptions -0.000% | -0.009 right side (241 rows) | no |
| 15 | t15_h295_teammates_questionable | H295 teammates Questionable | over | 22% | +0.018% (-0.067 to +0.093) | 19/19 | rushing_yards +0.073% | -0.028 WRONG side | PASS (against written direction: not a pass) |
| 16 | t16_i1096_any_teammate_absence | I1096 any teammate absence | over | 25% | +0.016% (-0.033 to +0.068) | 19/19 | rushing_yards +0.139% | -0.023 WRONG side | PASS (against written direction: not a pass) |
| 17 | t17_i1097_next_man_star_out | I1097 next man, star out | over | 25% | -0.002% (-0.053 to +0.049) | 14/19 | receiving_yards +0.024% | -0.021 wrong side (68 rows) | no |
| 18 | t18_h296_qb_decides_heir | H296 QB's earlier no-star games | over | 20% | -0.010% (-0.087 to +0.052) | 3/19 | receiving_yards -0.023% | -0.023 wrong side (188 rows) | no |
| 19 | t19_own_shipped_forecast_vs_line | own: shipped forecast vs line (2024 only) | over | 25% | +0.088% (-0.017 to +0.200) | 19/19 | receptions +0.228% | +0.044 right side | PASS |
| 20 | t20_own_history_vs_line | own: 8-game average vs line | over | 18% | +0.007% (-0.034 to +0.056) | 17/19 | receptions +0.052% | +0.020 right side | PASS |
| 21 | t21_own_hot_hand | own: last 3 above last 8 | over | 15% | -0.012% (-0.099 to +0.070) | 12/19 | rushing_yards -0.144% | -0.016 wrong side | no |
| 22 | t22_own_yards_vs_catches_lines | own: catches line x yds/catch vs yards line | over (yards) | 22% | +0.075% (+0.019 to +0.133) | 19/19 | receiving_yards +0.102% | +0.038 right side | PASS |
| 23 | t23_own_game_environment | own: implied total / spread | over | 18% | -0.040% (-0.072 to -0.008) | 7/19 | passing_yards -0.123% | +0.012/+0.008 right side | no |
| 24 | t24_own_snap_trend | own: snap share trend | over | 18% | -0.017% (-0.092 to +0.050) | 8/19 | rushing_yards -0.076% | +0.020 right side | no |
| 25 | t25_own_volatility | own: sd8/line | over | 15% | -0.000% (-0.030 to +0.029) | 19/19 | passing_yards +0.051% | +0.013 right side | no |
| 26 | t26_own_defenders_out | own: opponent defenders out | over | 20% | +0.072% (-0.023 to +0.160) | 19/19 | passing_yards +0.198% | +0.041 right side | PASS |
| 27 | t27_own_new_situations | own: rookies under, new vets over | as stated | 15% | -0.049% (-0.112 to +0.007) | 0/19 | receptions -0.077% | rookie +0.009 wrong, new vet 0.000 | no |
| 28 | t28_own_shipped_snap_vs_share | own: shipped snap share vs 8-game | over | 18% | -0.032% (-0.069 to +0.005) | 0/19 | passing_yards -0.150% | -0.006 none | no |
| 29 | t29_own_volume_matchup | own: team + opponent volume | over | 18% | -0.016% (-0.053 to +0.015) | 9/19 | rushing_yards -0.034% | +0.002 none | no |
| 30 | t30_own_home_rest | own: home, rest | over | 12% | -0.006% (-0.079 to +0.066) | 16/19 | passing_yards -0.120% | home +0.025 right, rest -0.010 | no |
| 31 | t31_own_team_volume_estimate | own: target share x team attempts estimate | over | 22% | +0.021% (-0.060 to +0.098) | 17/19 | receptions +0.080% | +0.031 right side | PASS |
| 32 | t32_own_defenders_out_by_unit | own: defenders out by unit (2nd form of t26) | over | 20% | -0.068% (-0.174 to +0.039) | 8/19 | passing_yards +0.267% | cb +0.024, s +0.007, dl -0.003, lb +0.014 | no |
| 33 | t33_own_qb_line_vs_receivers_lines | own: QB line vs receivers' summed lines | as stated | 22% | -0.004% (-0.019 to +0.011) | 13/19 | passing_yards +0.056% | +0.013 right side | no |
| 34 | t34_own_line_size | own: size of the line | under | 15% | -0.023% (-0.042 to -0.005) | 14/19 | receiving_yards -0.039% | 0.000 none | no |

**34 scored tries** (budget 40). **10 passed the search bar** (gain above 0, more than 15 of 19 copies): 29%, against the 20% random rate (about 7 expected by luck from 34 draws, so the surplus is 3 and not distinguishable from noise). Of the 10: e2 is not blind; t15 and t16 push the wrong way against the direction I wrote (so they are not a pass for their claims, and the column pushes under where H295/I1096 said over); t09, t11, t20, t31 have gains of +0.007 to +0.024% (within the plant table's "cannot clear the gate" zone: 0.05% or less); t19, t22, t26 are the three with gains of +0.07 to +0.09%.
Counting the hunches: **none of H291-H296 or their twins passed with the written direction and a gain above 0.05%.** Passes with the right direction among them: H292c (t09, +0.024%), H293a (t11, +0.015%).

## The gate (2025 weeks 1-13): five tries, all at once, the best five blind tries by search gain
Chosen: t19 (+0.088%), t22 (+0.075), t26 (+0.072), t09 (+0.024), t31 (+0.021). Left out: e2 (+0.052, the scorer's own example, not blind: the open-to-close move was already seen on both years). Rule: gain above 0 and all 19 copies beaten.

| try | gain (90%) | copies beaten | quarter it likes vs the opponent's own quarter | quarter that moves furthest | gate |
|---|---|---|---|---|---|
| t19_own_shipped_forecast_vs_line | +0.036% (+0.003 to +0.067) | 19/19 | 53.0% vs opponent 53.0% | receiving_yards +0.058% | PASS |
| t22_own_yards_vs_catches_lines | -0.008% (-0.072 to +0.046) | 13/19 | 54.6% vs opponent 53.0% | receiving_yards -0.372% | no |
| t26_own_defenders_out | +0.023% (-0.148 to +0.197) | 18/19 | 53.5% vs opponent 53.0% | rushing_yards +0.208% | no |
| t09_h292c_star_attention | -0.060% (-0.118 to -0.015) | 1/19 | 51.7% vs opponent 53.0% | receptions -0.120% | no |
| t31_own_team_volume_estimate | -0.071% (-0.143 to -0.004) | 1/19 | 52.6% vs opponent 53.0% | receiving_yards -0.135% | no |

**One formal gate pass, and it is void.** t19 (our shipped targets/carries forecast against the line) passes the gate's rule (+0.036%, interval +0.003 to +0.067, 19/19), but the shipped columns are empty in every 2025 row (checked: 0 of 5,566 gate rows non-null; the dictionary says so). The gate's weights come from 2024 and its column is constant in 2025, so after standardising it can only act as a flat shift toward unders (2025's over rate was 46%), not as information. The win rate of its quarter is the opponent's own (53.0% vs 53.0%). The 2026 vault has no shipped columns either. So I do **not** freeze it. The other four died on 2025: t22 (the best interval on 2024, +0.019 to +0.133) fell to -0.008% with 13/19 copies; t26 (+0.023%, 18/19, interval wide); t09 and t31 lost (-0.06%, -0.07%, 1/19 copies).

## Frozen
**Nothing.** t19 is the only try that cleared the gate's rule, and it can't be exam-tested (no 2026 shipped columns) and likely isn't information. Its file, if Opus wants to see it: `tries/t19_own_shipped_forecast_vs_line.py`, sha256 prefix bb17b791351c29ce, scorer try_sha 73aca4359243. The five gate runs are used (5 of 5); 0 of 2 freezes used.

## Is it real? The football checks (not tries; `real/real_checks.py`, results in `real/real_results.json`)
Player games 2016-2024 (the scorer's history file), effect with a 90% interval from resampling game weeks, 199 shuffled copies, and a planted effect to show the check could see one. "Miss" = a receiver's yards minus his own 8-game average, as a share of that average (WR/TE/RB, average at least 15 yards, 4+ games played).

| hunch | check | effect (90% interval) | shuffled copies (sd) | planted effect seen? | answer |
|---|---|---|---|---|---|
| H291 | miss when his QB (top passer) is not the one of the team's previous game, minus other games; 3,040 changed rows | **-5.2%** (-7.9 to -2.2) | sd 1.5%, p<0.01 | a +10% plant read +4.8% (-5.2 + 10) [+2.2, +7.8]: yes | **Real**: receivers fall about 5% of their average below it when the QB changes. Direction is the one I wrote (under). The line priced it (t02 gain -0.01%, 8/19) |
| H291 (lift) | a QB's lift last season (teammates' miss) against this season's miss | r +0.007 (-0.004 to +0.018) | sd 0.0075 | plant r 0.057 seen | **Nothing seen**; a correlation of 0.05 would show |
| H292 | the defense's yards allowed to the position (last 8, standardised in season) against the receivers' miss | r **+0.027** (+0.017 to +0.037) | sd 0.0065, p<0.01 | planted r 0.077 seen | **Real but tiny**: more allowed, receivers a bit above their own average. The line doesn't carry it (t07 -0.016%, 6/19) |
| H293 / I1094 | odd-vs-even games split-half correlation across 288 team-seasons, yards per game: offense 0.57, defense 0.39 | gap **+0.17** (+0.06 to +0.27) | sd 0.085, p 0.03 | a planted offense-only team effect moved the gap to +0.25 (+0.15 to +0.36): yes | **Real**: offense repeats more than defense (I1094 expected +0.12). Whether the closing line leans too hard on defenses is the try t11 (+0.015%, no gate run) |
| H294 | backup QB x quick-catch profile (top third minus bottom third), difference in differences; 845 backup rows | +7.5% (-3.0 to +17.4) | sd 5.9%, p 0.16 | a 15% plant read +22.5% (+12.1 to +32.3): yes | **Nothing seen at this size**: a 15% effect would show; 7.5% doesn't separate from zero. The expected direction (over) is the sign |
| H295 | closing line's miss for a teammate-Questionable row minus a teammate-Out row, 2024 + 2025 w1-13, 2,613 rows (1,321 Questionable) | signed -5.5% (-11.2 to +1.4); absolute -2.4% (-7.9 to +3.5) | sd 3.3%, 2.3%; p 0.15, 0.40 | a 10% plant: absolute +7.6% (+1.9 to +13.6): seen | **Nothing seen**: the error isn't larger after a Questionable tag than after an Out. The signed gap (Questionable lines run lower than the result by 5 points less than Out lines) points the other way from "bettors slowest" and isn't clear |
| H296 | the QB's earlier quiet-star games' lift by position vs this one's, 1,145 events | r +0.038 (-0.010 to +0.085) | sd 0.028, p 0.19 | a planted r 0.14 seen | **Nothing seen**: wide, and the sign is the claim's; few events per QB |

H293b (combine numbers say more about defenders): can't be tested; the data have no combine table.

## What looked good and died
t22 (the two lines of one player disagree): the best on 2024 (+0.075%, interval +0.019 to +0.133, 19/19), gone on 2025 (-0.008%, 13/19). t26 (opposing defenders out): +0.072% on 2024, +0.023% on 2025 with an interval of -0.15 to +0.20. t19: see above. t15 and t16 (teammates Questionable, any teammate absence): pass the search bar, but the correlation with over is negative (-0.028, -0.023) where I wrote over, so they are not passes; they were not gated (the gate goes by gain: t15 +0.018% and t16 +0.016% ranked below the fifth, t31 at +0.021%).

## What the scorer couldn't see (and doubts)
- Shipped columns are empty for 2025 and (per the dictionary) QBs; the gate can't test any try built on them, and a null column there acts as a constant shift (t19). Opus should check a fake null column on the gate for the same effect before reading any shipped-column try there.
- H294 and H296 and the top-target-out column (t17, 68 rows; t18, 188 rows) have too few rows for the scorer: a sparse column hardly moves a ridge-penalised weight (t14's 241 rows give a gain of 0.000%).
- Every hunch that touches the QB depends on `qb_exp_id`, which comes from who has a passing line, known at the close but not time-stamped.
- Teammate-absence columns (t15, t16, t17) point to "under" on the data, the opposite of the football logic: when a teammate is out, the market's line already rises and then some. Worth a look by Opus, not a claim.
- The quarter win-rate is ~54% on most 2024 tries, but the opponent's own quarter is 51.5% and 53.0%: much of it is the unders-on-receptions baseline, which is why the quarter number is never read alone here.
- Not independent: the 34 tries are mostly different columns on the same 5,645 lines; the 10 passes are not 10 findings.
- Tries 19-34 were chosen after seeing 1-18's results (t31, t32, t33 especially), so they are not blind in the pre-registered sense.
