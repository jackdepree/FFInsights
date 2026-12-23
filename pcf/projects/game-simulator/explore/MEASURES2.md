# Round two: yardstick, fixes and rules (written before any new run)

Plan: `PLAN2.md` (branch `pcf/loop`, 3124117d). The measures, events, seasons, drawing and tilt of [`MEASURES.md`](MEASURES.md) still hold unless changed here. Seen before writing: round one's results and the review's table (B 25 and A 21 clear misses on 2019-2024). No round-two run has been made.

## Yardstick
- **Luck unit** of a measure in a window: the real games of the window, pooled, are redrawn with replacement (same number of games) 2,000 times, seed 0; the unit is the sd of the measure over the redraws. A unit of zero is replaced by 0.0005.
- **Miss** of a measure: |sim - real| / unit, both pooled over the window's seasons. **Clear miss:** above 3. **Average miss:** the mean over the measures (of a check, or all 40).
- 200 games per matchup for every reported number and every keep decision, seed 0. The final configuration is also run at seeds 1-4 and the spread of its clear misses reported.

## Planted mistakes
Turnovers 20% too common; leading sides use 15% less clock in the last ten minutes; a day of ±0.05 points-value a play per side per game. Same as round one. A check **catches** its mistake if some measure of that check sits more than 3 luck units from the **clean** simulator. Scores and Comebacks must catch the day, Drives and Big plays the turnovers, Late game the clock. A check **passes** with no clear miss and a catch.

## Keep rule
A fix is kept if, on 2012-2018, against the configuration kept so far:
1. it lowers the total clear misses, or leaves them equal and lowers the average miss over 40 by at least 0.10; **and**
2. no check gets worse: more clear misses in it, or its average miss up by more than 0.25.

Otherwise it is left out. Fixes are tried in order, each on top of the kept ones. Where a fix has a setting, every listed value is run, the one with the fewest clear misses (then the lowest average miss) is taken, and that one faces the keep rule.

## Fix 1: late plays by the exact clock
- **Window:** first half 2:00 and less; second half and overtime 5:00 and less. Scrimmage plays only (kickoffs and conversions unchanged). States outside the window draw as before.
- A late state draws only from pool plays in the same window of the same half. Seconds-left bins: 0-10, 11-20, 21-30, 31-45, 46-60, 61-90, 91-120, 121-180, 181-240, 241-300.
- **Cell:** down, distance (1-2, 3-6, 7-10, 11+), yards to goal (1-2, 3-10, 11-20, 21-35, 36-45, 46-60, 61-80, 81-90, 91-99), offense's margin (-17 or worse, -16 to -9, -8 to -4, -3, -2 to -1, 0, 1 to 2, 3, 4 to 8, 9 to 16, 17+), seconds bin, offense's timeouts (0-3), defense's timeouts (0-3), and **can kneel it out** (ahead, second half, and seconds left <= 40 x (4 - down) - 40 x the defense's timeouts).
- **Widening**, one step at a time: distance to <=6 or 7+; yards to goal to 1-10, 11-35, 36-60, 61-99; timeouts to none or some; seconds to 0-30, 31-60, 61-120, 121-180, 181-300; margin to -9 or worse, -8 to -4, -3 to -1, 0, 1 to 3, 4 to 8, 9+; distance dropped; defense's timeouts dropped; yards to goal to 1-35, 36-99; margin to -9 or worse, -8 to -1, 0, 1 to 8, 9+; offense's timeouts dropped; seconds to 0-30, 31-120, 121-300; yards to goal dropped. Down, the margin's sign, the seconds (coarsely) and the kneel flag are never dropped. If even the last cell is empty, the state draws as before.
- **A drawn play that ended its half** ends this half too (within the window).
- Kneels and spikes are whatever real teams did in the cell; no rule forces them.
- **Setting:** plays needed in a late cell, 10 or 25.

## Fix 2: recent seasons count more
A pool play from `y` seasons before the season's last pool season is drawn with weight `h^y`, everywhere a play is drawn. Cell sizes for widening still count plays. **Setting:** h = 0.8, 0.6 or 0.4 (h = 1 is no fix).

## Fix 3: a softer team tilt
The tilt is `lambda x m / k`. For each season, `lambda` is set so the simulated margins' sd matches the real margin sd of the **six seasons before**: with V0 and V1 the simulated variance of the season's matchups at lambda 0 and 1 (100,000 games each, from the season's own pool), `lambda = sqrt((target - V0) / (V1 - V0))`, clipped to [0, 1]. No free setting. `k` and `lambda` are re-measured whenever the configuration changes. The cost is reported beside it: how many points of simulated margin a point of Elo's gap now buys (1 is right).

## Fix 4: offense and defense apart
- For each team before each game: offense rating = sum of w x (its game's mean points-value a run, pass or penalty, minus the league's mean of the season before) / (sum of w + 8), over its games finished before that week, this season at w = 1 and last season at w = 0.4. Defense rating the same on what it allowed.
- A side's expected surplus is `u = its offense rating + the other side's defense rating`.
- **Setting:** form `shared` (both sides' snaps get `g x (u_home + u_away) / 2 / kappa` added to the Elo tilt, so totals move and the margin's expectation doesn't) or `split` (each side's snaps get `g x (u_side - (u_home + u_away) / 2) / kappa` added as well as the shared part, so the two units also move the margin), with g = 0.5 or 1. `kappa` is points-value a snap per unit of tilt.

## The give-back
- Per game: the home side's first-half margin and each side's second-half points, each minus a straight line on Elo's gap (fit over the window, real and simulated apart). The side whose first-half residual is positive is the **leader**, by `a` points.
- **Give-back** = slope through the origin of the second-half margin residual, leader's way, on `a`. It splits exactly into the **leader's scoring** (slope of its own points residual) and **scoring allowed** (minus the slope of the other side's).
- **Calls and how well they work,** for each offense's second-half runs, passes and penalties, in points-value: calls = the number of runs and of passes and penalties, each at the window's average second-half value of its kind, minus its line on the gap; how well = the rest of the plays' points-value. The points not in these plays (kicks, returns, field position) are reported as the remainder.
- **The give-back to explain** is real minus the fake games of the kept configuration, part by part. 95% intervals resample real games (2,000 times). A part's share is its real-minus-fake over the total's.
- **Planted give-back:** in the fake games, after halftime, the leader's offense gets a tilt of `-4 x 0.12 x a / k` (a give-back of 0.12 a point, all in its scoring, by how well plays work). The split must put it in leader's scoring at about 0.12 and leave scoring allowed near zero. Run once more with the other side's offense tilted up instead.
- **Fix 5** is tried only if, on 2012-2018, the interval of real minus fake (give-back) is below zero. It tilts the offense the split blames (the leader's down, or the other side's up, by shares) by `4 x (real - fake give-back) x a / k` after halftime, and faces the keep rule.

## Pasted ideas
For each idea aimed at a check that still has a clear miss: measure the effect on real 2012-2018 games and the same number in the kept simulator. Only if the two differ by more than 3 luck units is it tried as a fix (a finer cell for that situation), by the keep rule.

## Second look
2019-2024 is run after the code is committed, with the configuration kept on 2012-2018, beside round one's A and B. It is a second look, not a fresh test.
