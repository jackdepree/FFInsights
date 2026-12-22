# haiku-5: another way to express the target

Direction: rank, share, square roots and logs, changes, per-snap rates, counts instead of averages. Every try forecasts a share or count, then turns it back into targets or carries with the shipped team forecast (`team_targets_fc`, `team_carries_fc`) or his forecast snaps.

Order note: the football line for each try was written after its file and score, in this file. Each try was scored once, with `--stage haiku --by haiku-5`, and none was changed after scoring.

## 1. haiku-5_rank_share (targets only)
Idea: map each player's rank among his team's played skill players in each game (1 = most targets) to the share of team targets that rank got that season, average his last 8 games through that table, times the team's forecast.
Football: a team's target pie is set by who is first, second and third in the pecking order, and the ranks are steadier than the raw counts.
Result: targets +0.20%, carries n/a (targets only), both +0.15% (90%: +0.06 to +0.23), copies beaten 19/19, low bar PASS.
Suggests: rank beats the shipped forecast on targets, and it adds to the shipped form, not just rescales it.

## 2. haiku-5_carry_rank (carries only)
Idea: the same as 1, for carries, with the carry-rank table capped at 4.
Football: the lead back, the change-of-pace back and the goal-line back have set roles; rank says who has the job, not how many carries he gets.
Result: carries +0.33% (-0.20 to +0.85), both +0.16% (-0.15 to +0.47), copies 19/19 on both, low bar PASS.
Suggests: a carry-rank forecast is positive on RBs (+0.34% carries) and negative on WRs (-0.46%), so it pays where a back holds the job and hurts where carries are noise.

## 3. haiku-5_sqrt_share (targets and carries)
Idea: average the square root of each game's share of team targets and carries over the last 8, square back, times the team's forecast.
Football: one big game should count less than a steady role, and square roots damp the big games. Different from the shipped form and from examples/e5 (which is sqrt of per-snap rate).
Result: targets +0.31% (-), carries +0.29%, both +0.35% (+0.06 to +0.67), copies 19/19, PASS.
Suggests: the damped-spike form gains on both targets and carries; WRs carry most of it on carries (+2.75%).

## 4. haiku-5_log_share (targets and carries)
Idea: average the log of (share + 0.02) over the last 8, exp back, minus the floor, times the team's forecast.
Football: shares are multiplicative (a role times a rate), so a log average is the natural centre, and it pulls a zero-share game less hard than the sqrt does.
Result: targets +0.32%, carries +0.29%, both +0.36% (+0.05 to +0.67), copies 19/19, PASS.
Suggests: almost the same as the sqrt try (correlated forms, same ordering). Not a second independent find; the two forms agree.

## 5. haiku-5_change_damped (targets and carries)
Idea: his mean share over the last 8, moved half-way toward his most recent game's share (a damped change).
Football: a role change in the last game (a back starts getting targets, a WR's usage drops) is partly real and partly one game of noise; half of it is the sensible bet.
Result: targets +0.15%, carries +0.44%, both +0.43% (-0.10 to +0.96), copies 19/19, PASS. The interval includes 0.
Suggests: the changed-form signal is noisy and wide; the carries part carries the gain (2019 RB +1.20%, 2020 WR +1.49%), and the interval says it could be luck.

## 6. haiku-5_per_snap (targets and carries)
Idea: his last-8 targets and carries per offensive snap, times his forecast snaps (`snap_hat`, else `snap_r8`) times his team's usual number of plays.
Football: usage per snap is the stable part of a receiver's chance (the play count and the snap share are the variables that move).
Result: targets +0.10% (+0.04 to +0.15), carries -0.02%, both +0.10% (-0.13 to +0.32), copies 19/19, PASS. Interval includes 0 on both.
Suggests: per-snap usage barely adds to the shipped form on its own. The targets part is positive (RBs +0.15%), the carries part is not. It is close to e5 (sqrt, not linear) and weaker.

## 7. haiku-5_median_count (targets and carries)
Idea: the median of his last-8 played games' targets and carries (counts, not averages), used as the forecast.
Football: a target or carry count is integer and skewed; one 14-target game should not set next week's expectation. The median ignores it.
Result: targets +0.25% (+0.09 to +0.43), carries +0.39% (+0.08 to +0.69), both +0.35% (+0.08 to +0.62), copies 19/19, PASS.
Suggests: counts as a centre beat means on both targets and carries, and it is the simplest form of the eight. It is a count forecast with no team term (the scorer's team term does the scaling).

## 8. haiku-5_hurdle_role (targets and carries)
Idea: a two-part count: the fraction of his last 8 played games in which he had a role (15%+ of team targets or carries), times his mean share in those role games, times the team's forecast.
Football: a back or receiver is either in the plan or not; the chance of a role and the size of it are separate numbers, and a mean of both mixes them.
Result: targets +0.23% (+0.21 to +0.57 in 2019), carries +0.20%, both +0.26% (+0.05 to +0.44), copies 19/19, PASS.
Suggests: the role-and-size split gains on both, and it passes its interval, so it is a real candidate for a build to test against the median.

## Summary

| Try | Targets | Carries | Both (90% interval) | Copies (both) | Low bar |
|---|---|---|---|---|---|
| rank_share | +0.20 | n/a | +0.15 (+0.06 to +0.23) | 19/19 | PASS |
| carry_rank | n/a | +0.33 | +0.16 (-0.15 to +0.47) | 19/19 | PASS |
| sqrt_share | +0.31 | +0.29 | +0.35 (+0.06 to +0.67) | 19/19 | PASS |
| log_share | +0.32 | +0.29 | +0.36 (+0.05 to +0.67) | 19/19 | PASS |
| change_damped | +0.15 | +0.44 | +0.43 (-0.10 to +0.96) | 19/19 | PASS |
| per_snap | +0.10 | -0.02 | +0.10 (-0.13 to +0.32) | 19/19 | PASS |
| median_count | +0.25 | +0.39 | +0.35 (+0.08 to +0.62) | 19/19 | PASS |
| hurdle_role | +0.23 | +0.20 | +0.26 (+0.05 to +0.44) | 19/19 | PASS |

Gains are percent of the shipped forecast's squared error removed, 2019-2020, 11,078 games played. None of these builds on `haiku-4_pie_active` or on `e4_pie`; none uses the sonnet or final stage.

Caveat: 8 of 8 pass the low bar and 19 of 19 copies are beaten on every try, even the weakest (per_snap). The low bar and the copies test look too easy for usage-share forecasts, so the count of passes says little on its own. Five of eight have an interval wholly above 0 on both.
