# Night batch N18 (H193, receiver style travels): odds and pass rules, written before any run (2026-12-08)

Nothing below was run first. Looked at before writing: H193's row, D8's report and code, `pcf/validation/owners.py`, and the column names of play-by-play, FTN's charting, rosters and players.

A player claim, so no margin or total outcome (W32).

## The measures

Regular season, targets are pass attempts with a named receiver (two-point tries out).

| Measure | Definition per player-season | Seasons |
|---|---|---|
| Depth of target (aDOT) | air yards a target, over targets with air yards | 2006-2024 |
| Yards-after-catch share | yards after the catch ÷ receiving yards, on his catches (sums, not a mean of plays) | 2006-2024 |
| Touchdown rate | receiving touchdowns a target | 2006-2024 |
| Contested catch rate | catches ÷ targets FTN charts as contested | 2022-2024 (two season pairs) |

## Who counts (set before looking)

- **Receivers:** wide receivers, the CEO's word. All of WR, TE and RB together (each season's position average taken out) is reported beside, and doesn't score the bet.
- **Floor:** 30+ targets in both seasons. Contested catch rate also needs 5+ contested targets in both.
- **Team:** the one he drew the most targets for that season (ties alphabetical). **Mover:** that team differs the next season. **Stayer:** it doesn't.
- **Repeat:** the r from one season to the next, each season's average taken out. **Kept:** movers' r ÷ stayers' r (`pcf.validation.owners`, as D8 and N17 used).
- **Intervals:** 90%, resampling players. Per season pair saved beside the pooled result.

## Pass rule (the same for each measure)

**Travels** (this scores the bets; H193's row): the stayers repeat it (r 0.2+), movers keep at least half of that, **and** the movers' own r has a 90% interval above 0.

- **"As much as a stayer"** (reported beside it): travels, and kept is 80%+.
- **Ties go to the simpler side:** an interval that includes 0 reads "not shown to travel".
- **Contested catch rate:** under 30 movers, the report calls it too few to say, whatever the rule reads.
- **All four:** H193 holds as worded only if all four travel.

## Odds and sizes

Odds are the ones in H193's row. Sizes are the share kept (middle, 80%).

| Measure | Odds it travels | Kept (middle, 80%) |
|---|---|---|
| Depth of target | 90% | 80% (55% to 100%) |
| Yards-after-catch share | 75% | 75% (45% to 100%) |
| Touchdown rate | 30% | 55% (0% to 120%) |
| Contested catch rate | 25% | 50% (−60% to 150%) |
| All four (H193 as worded) | 35% | |

**A flaw in H193's numbers:** "all four" can't be likelier than its weakest part (contested, 25%). Both are copied and scored as written; I'd put all four at about 12% today. The CEO's confidence is 80%.

## Beside it: does it pay? (H193's row asks)

For wide receivers who moved, forecast next season's targets a game and receiving yards a game, walk-forward over the seasons before, test 2019-2024.

- **Base:** last season's same figure and VOE's receiver value (EPA a target, the shipped form).
- **Added:** whichever of the four measures travel, among depth, yards-after-catch share and touchdown rate.
- **Pass:** a 90% interval above 0 (players resampled).
- **Odds:** 10% on either outcome. **Size:** +0% of squared error (80% −4% to +4%).
