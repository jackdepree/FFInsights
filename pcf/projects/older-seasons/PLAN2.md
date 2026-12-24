# The older seasons, part two: can old data value players as well as new?

**Status:** running from 2026-12-24 (the CEO: "Please start the search with a sonnet session"). Tests the CEO's **H341** (45%) through Claude's **I1202** and **I1201**. The bets, seen-before notes and odds are in those rows, written before any test. They stand.

**The question:** how often does a stat follow a player from team to team, and is the answer as good before 2016 as after?

## Part A: stats that need no lineup (I1202)
1. **Coverage first.** For every stat, print the share of plays with the field filled, by season, and set its first usable season. Known so far: depth, QB hits and the expected values from 2006; receivers named on incompletions from 2009; tackles for loss from 2008. Don't start a stat before its field is there.
2. **The stats:** the full list is in I1202's row. Write each one's formula, floor and position group in `METHOD2.md` before any repeat is computed. Same formula, floor and code in both eras.
3. **The measure:** season to season r for stayers and movers, and the share movers keep, from `pcf.validation.owners` and `pcf.validation.consistency`. Take out each season's average within position. Old era: both seasons before 2016. New era: both seasons 2016-2024. The 2015-to-2016 pairs go in neither. Resample players, not rows.
4. **Read (a), stat by stat:** old movers' r minus new movers' r, 90% interval, number of movers. Three labels: *clear difference* (interval leaves zero), *match* (interval inside -0.15 to +0.15), *can't tell* (anything else). **Pass:** no more than a quarter of the stats show a clear difference. Print how many are *can't tell*: if more than half are, the part is unclear, not held.
5. **Read (b), the ranking:** rank the stats by movers' r in each era. **Pass:** rank r 0.7 or better, with its interval. Give it with and without the two luck stats, which make ranking easier.
6. **The rival story:** ten old seasons against nine new ones may differ because of football or charting, not data quality. Where a stat differs, compare 2006-2010, 2011-2015, 2016-2020 and 2021-2024 before naming a cause.

**Extra looks, reported apart and not part of the verdict:** whose is the QB hit (the QB's hits taken and the rusher's hits made, side by side)? Does depth of target follow the receiver or the QB more, in each era?

## Part B: value from who was on the field (I1201)
1. **The credit** is F747's lineup ridge (`known-truths/explore/realplays.py`): one season at a time, raw EPA, same penalty, 500+ snaps in both seasons for carry. First reproduce F747 on true lineups (stayers about 0.29, movers about 0.10). If it doesn't come back, stop and say so.
2. **Where we know the truth, 2016-2018:** fit the credit three ways: true lineups, filled lineups (use the chance of being on as the weight, and the likeliest 11 beside it), and snap share alone. Compare filled against true player by player within position, then stayers' and movers' carry on the same pairs. **Pass:** r 0.8 or better, and movers' carry no more than 0.05 lower.
3. **2013-2015 filled beside 2016-2018 filled:** stayers' and movers' carry, with intervals.
4. **Pooled:** movers 2013-2024 against 2016-2024. Is the interval tighter, and is the middle about the same?
5. **Planted checks:** a fake league on the real lineups with no player skill, filled the same way, must show no movers' carry (the filler gives a player the same habits every season, which could fake one). A league with planted skill must show it.

## The verdict
H341 is held if A and B both pass, held in part if one does, failed if neither does, unclear if the data can't tell. Report A and B apart. Verdicts are proposals: only the CEO closes H341.

## Traps
- **Wide ties.** "No clear difference" on 30 movers isn't "just as good".
- **Many stats.** About 20 stats at 90%: expect two false alarms.
- **Look-ahead.** The filler learned from 2019-2024. Part B is a description and never trains a forecast.
- **Three seasons are few.** About 73 movers a season with 500+ snaps, so step B3 alone can't tell 0.10 from zero.

## Limits
Free data already on disk, no downloads. 2025 and 2026 are never read. Shipped code isn't changed. Findings F1105-F1119 are reserved for this batch, ideas I1203-I1209.
