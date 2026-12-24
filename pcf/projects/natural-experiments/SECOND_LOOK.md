# Natural experiments: the second look

2026-12-24. The CEO: "Yes run the second look at the causes table". Why: [`REVIEW.md`](REVIEW.md). Written before the run. It tests I1195 (45%).

**Stage 1's no-go stands and is reported beside whatever this finds.** This is the third method tried on the same changes, so there is no fourth: if it fails, the table stays a lookup.

## The one change
A changed team's games after the change are compared with **a forecast**, not with its last 4 games.
- **The forecast** reads only what was known before the change: the 4 recent games, the 16 before them, the opponent's own form and home field, each against that week's league average. A plain linear fit.
- **Fit on team-games with no change of that kind and no major change**, leaving out the season being scored.
- **The effect** is what happened less the forecast, less the same number for that week's unchanged teams.
- The changes, windows, reasons and version 2's "clean" stay exactly as they are. **Version 2 clean decides**; all changes are shown beside.

## The grade (all three, for each kind)
1. **Fair for slumping teams.** This replaces "alike before", because the forecast is meant to handle a slump. Among unchanged teams whose recent form is as poor as the changed teams', the average miss must be under a quarter of the size worth seeing. A kind whose changed teams have too few such look-alikes fails.
2. **Fake dates come back empty:** stage 1's limits, random team and same team earlier.
3. **It can see the size worth seeing:** stage 1's sizes and its 80% rule, on planted effects. Intervals by team-season.

**Go:** at least three kinds of A to F pass, and at least two of the three known answers come back. A kind is counted as stage 1 counted it (A is one kind, whichever of its rows pass); **the number of rows that pass is reported beside it**. I1195 is scored on kinds.

**A smaller go, named now:** if fewer than three kinds pass but kind A does, the injury rows that passed may be used for injury questions only. Everything else stays a lookup.

## Also graded, for noise only
The CEO says an unnoticed star shows in where the ball goes (H334). For linemen and top receivers out, run checks 1 to 3 on:
- pass rate over expected (worth seeing: 1.0 point)
- average depth of target (worth seeing: 0.4 yards)

These don't count toward the go. **Report no real effect for them, and no split by kind of star.** That is H334's test, which comes later.

## Limits
- Real effects are read for the three known answers only.
- 2024 and earlier; no downloads; stay in the project folder; no push, no merge.
- Zach Wilson, week 12 of 2023, was benched, not hurt. Look for the same mistake in the other QB rows using data on disk. Fix them before grading and list them.
