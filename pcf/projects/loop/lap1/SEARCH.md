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
