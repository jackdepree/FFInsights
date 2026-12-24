# Measures, yardstick, cells and pass rules (written before any result)

Committed before any simulated or real measure was computed. The plan is [`../PLAN.md`](../PLAN.md); the bets' odds are there and are not changed here.

## Games and data
- Regular-season games only, 2012-2024, with their real matchups, home side and neutral sites. 2025 is never loaded.
- Season `s` draws only from seasons `s-6` to `s-1` (2012 draws 2006-2011).
- Plays come from the `play` table's `pbp` part, read through the gateway. Elo's gap is the pinned margin history (`21082e26`) for 2016-2024. That history starts at 2016, so 2012-2015 are the same Elo margin expert refit on earlier seasons only, checked against the pinned run on 2016-2024.

## One table for real and simulated games
Real and simulated games are turned into the same play-by-play table (game, half, clock, offense, down, to go, yards to the goal, score, kind of play, yards, turnover, no-huddle, seconds used, points, points-value) and **one function** computes every measure from it.

- **Kinds of play:** run, pass, field goal, punt, penalty (no play), kneel, spike, kickoff, extra point, two-point try.
- **Seconds used:** this snap's clock minus the next snap's (or minus the end of the half).
- **Points-value of a play (`epa` here):** our own table, not nflverse's: the average next score in the half from the offense's side (touchdown 7, field goal 3, safety 2), by down, distance bin and 5-yard field bin, from 2006-2011. A kickoff state is worth 0 and a conversion state 1. So in every game the plays' points-values add up exactly to the margin.
- **A drive:** one side's consecutive snaps (runs, passes, penalties, kneels, spikes, punts, field goals) in one half, until it scores, loses the ball or the half ends.

## The five checks and their measures
| Check | Measures (exact form) |
|---|---|
| **Scores** (6) | mean total points; sd of total points; mean margin size; share of games decided by exactly 3; by exactly 7; by 17 or more |
| **Comebacks** (10) | among games where a side trailed by at least k (k = 3, 7, 10, 14, 17) at the half, the share that side won (a tie is not a win); the same entering the fourth quarter |
| **Drives** (10) | share of drives ending in: touchdown, field goal, missed field goal, punt, turnover, downs, end of half; runs+passes (with kneels and spikes) per drive; minutes per drive; drives per game (both sides) |
| **Big plays and turnovers** (8) | a big play is a run or pass of 20+ yards; a turnover is an interception or lost fumble on any play. For each, per side per game: mean; variance divided by mean (bunching); share of side-games with none; share with 6+ big plays, or 3+ turnovers |
| **Late game** (6) | last ten minutes of the fourth quarter, for the side ahead and the side behind (at the snap): run share (runs and kneels over runs, passes, kneels and spikes); no-huddle share of runs and passes; mean seconds used by a run or pass |

## The yardstick
- For each measure `m`: `sigma_m` = the root mean square of the differences between every pair of real seasons.
- Distance of two seasons on a check = the root mean square over its measures of `(a_m - b_m) / sigma_m`.
- **Threshold** = the 95th percentile of that distance over all real season pairs.
- **The simulator's distance** = the distance between the simulated 2019-2024 (all six seasons' games together) and the real 2019-2024 together. This is the plan's wording. Also reported, not deciding: the mean of the six season-by-season distances, and every measure's own `z = (sim - real) / sigma_m` (|z| above 2 is called out).
- Final look: pairs of 2012-2024 (78). Build look (2012-2018): pairs of 2012-2018 only (21), so no 2019-2024 number is seen before the code is committed.

## Planted checks
Three known mistakes in version B. A check **sees** a mistake if planted B sits further than the threshold from clean B (clean B standing in for reality). Planted B's distance from real is reported too.

| Mistake | Which checks must see it |
|---|---|
| Every side gets a good or bad day, +0.05 or -0.05 points-value a play (coin flip, per side per game) | Scores, Comebacks |
| Turnovers 20% too common (a drawn play is swapped for a turnover play from the same cell at 0.2 x that cell's turnover share) | Drives, Big plays and turnovers |
| Leading sides use 15% less clock in the last ten minutes (added here: the plan's two mistakes don't touch the late game) | Late game |

**Pass rule for a check:** the simulator's distance is at or under the threshold **and** the check sees its mistake. A check that is blind to its mistake passes no one; it is reported as "blind", with its distance.

## How a play is drawn (version A)
The offense's situation at the snap picks a **cell**; one real play is drawn evenly from the pool's plays in it. A cell needs **25** plays. If it has fewer, the situation is widened by the fixed order below until it has 25 (or the last level is reached).

**Fine bins**
- distance: 1, 2, 3, 4-6, 7-9, 10, 11-15, 16+
- yards to the goal: 1-2, 3-5, 6-10, 11-20, 21-30, 31-40, 41-50, 51-60, 61-70, 71-80, 81-90, 91-95, 96-99
- offense's score margin: -17 or worse, -16 to -12, -11 to -9, -8, -7 to -4, -3, -2 to -1, 0, 1 to 2, 3, 4 to 7, 8, 9 to 11, 12 to 16, 17+
- time: first quarter; second quarter above 5:00; 5:00-2:00; 2:00-1:00; 1:00-0:30; under 0:30; third quarter; fourth 15:00-10:00; 10:00-5:00; 5:00-2:00; 2:00-1:00; 1:00-0:30; under 0:30
- timeouts: whether each side has one left, only in the last 5:00 of a half
- overtime is looked up as the fourth quarter at the same time left

**Widening order, downs 1-3** (each step adds to the one before)
1. field coarser: 1-2, 3-5, 6-10, 11-20, 21-40, 41-60, 61-80, 81-99
2. distance coarser: 1-2, 3-6, 7-10, 11+
3. score coarser: -9 or worse, -8 to -4, -3 to -1, 0, 1 to 3, 4 to 8, 9+
4. timeouts dropped
5. time coarser: first half before 2:00; first half last 2:00; third quarter; fourth above 5:00; 5:00-2:00; last 2:00
6. score: behind by 9+, behind, tied, ahead, ahead by 9+
7. field: 1-10, 11-20, 21-50, 51-90, 91-99
8. score dropped
9. time: only "last 2:00 of a half" or not
10. field dropped

**Fourth down** (distance and field spot matter most, so they widen last): 1 timeouts dropped; 2 score coarser; 3 time coarser; 4 score to five bins; 5 distance coarser; 6 field coarser; 7 time to "last 5:00 of the fourth" or not; 8 field 1-10, 11-20, 21-50, 51-90, 91-99; 9 score dropped; 10 time dropped.

**Kickoffs** are drawn by the receiving side's score margin and time (and whether it follows a safety), widened by time, then margin. **After a touchdown** the choice (kick or go for two) is drawn by the scorer's exact margin and time (Q1-Q3; fourth above 5:00; last 5:00), widened by time, then margin.

**What a drawn play brings:** its yards (with penalties), turnover, punt or kick, return and defensive scores, timeouts called, no-huddle and clock used; down, distance and field spot then follow from the simulated situation. A touchdown stays a touchdown. Inside the 20 a gain is scaled by the distance left.

**Rules by season:** kickoffs are drawn only from pool seasons with the same kickoff yard line, and a touchback goes to the simulated season's spot (20 to 2015, 25 for 2016-2023, 30 in 2024). The extra point is drawn at the simulated season's distance (from the 2 to 2014, a 33-yard kick from 2015). Overtime is sudden death after the first possession's field goal is answered (15 minutes to 2016, 10 from 2017; ties stand). Three timeouts a half, two in overtime. The two-minute warning stops the clock.

## Version B: the tilt
- For each game, the expected gap `m` is Elo's home margin. A home side's tilt is `t = m / k`, the away side's `-t`, clipped to [-1, 1].
- When a side with tilt `t` snaps the ball: draw a play; with chance `|t|`, draw a second from the **same cell and the same kind of play**; keep the one with the higher points-value if `t > 0`, the lower if `t < 0`. So the run-pass mix and fourth-down choices don't move, only how well the play comes out. Kickoffs and conversions aren't tilted.
- `k` is points of margin per unit of tilt, measured by simulation from each season's own pool (no real result of that season).

## Noise and number of games
- Real noise: `sigma_m` above.
- Seed wobble: the same simulation with 5 seeds. Games per matchup is chosen so each check's distance moves by less than 5% of its threshold (one sd) and each measure by less than 0.1 `sigma_m`.

## H324
Real games 2012-2024 (reported for 2019-2024 too), against version B as the null.

**Real?** For each play (runs, passes, penalties), take its points-value minus a straight-line fit on the expected gap (toward the offense), the offense's margin at the snap (7 bins) and the quarter; real and B are each fit on their own plays. Number each side's drives in order. A side's edge in its odd drives = its mean residual in them minus the other side's in its odd drives; the same for even. Statistic: the mean over games of (odd edge x even edge), real minus B. **A day is there** if the 95% interval (resampling games) is above 0. The implied day, per side per play, is `sqrt(excess / 2)`. It must recover a planted day of 0.05 (in B). Reported for all games (deciding) and for 17+ games. Also: whether a side's edge carries to its next game (if it does, it is "all season", not "that day").

**Whose doing?** Games with a final margin of 17+. Winner's margin = expected gap toward the winner (Elo) + five biggest plays (the winner's best five by points-value, less the loser's best five; any play, turnovers included) + the steady edge (the rest). **Held** if the steady edge is more than half of the average real margin **and** larger than in B's blowouts, with the 95% interval of the difference above 0. The winner-only version (not netting the loser's five) is reported beside it.

**Does it pay?** B plus a day, per side per game, normal with the sd measured on 2012-2018 (not on 2019-2024). It pays if the blowout share, mean margin size and the two bunching ratios sit closer to real (root mean square of their `z`) on 2019-2024 than B's.
