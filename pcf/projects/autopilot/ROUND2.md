# Autopilot, round four (2026-12-26)

## In plain words

- **Shifts is finished.** The one remaining test (I1270) couldn't be run: 32 teams a season is too few to see an effect the size we expected. Nothing about a lineman's own gap goes into WAR.
- **Some old numbers no longer come out the same.** Most trace to VOE's run-defense fix of 2026-12-25 and 26, which changed the code the old scripts use. No verdict was changed.
- **WAR's weekly forecast doesn't look at the opponent.** That is the clearest thing its misses share, and the one lead I'd test next (I1275).
- **The bundle of small additions couldn't be seen either.** Even together they are too small for this table.

## 1. I1270: can't be seen

All a lineman's earlier seasons with the same team, pooled and pulled to his position's average, beside WAR version 1's saved line value; target next season's team pressure rate, 2019-2024.

- A planted effect of +0.3% of the error was found **0 of 40 times** (needs 60%). Even +10% was found only 48% of the time. The answer was not opened.
- Claude's 25% is not scored. The strategy chat had seen the pooled repeat once, unplanned: r +0.08 (0.02 to 0.15). It stays a lead, not a finding.
- To run it, the kit got a `min_rows` setting (default 200, unchanged; this card uses 30).
- I1270 is closed and `shifts` is parked in the registry. F1193 now says one season's gap doesn't carry over.

## 2. Recheck of old findings

[`RECHECK.md`](RECHECK.md), rebuilt by `recheck.py` (about 4 minutes). **29 numbers in 21 findings: 17 match, 12 don't (10 findings).**

| Why | Findings |
|---|---|
| VOE's code changed since (run defense, snap count) | F1129, F1134, F901; likely F592, F906, part of F1135 |
| The ledger quotes the first run; the rerun is a separate rebuild, a hair off | F1174, F1177, F1139 |
| Not traced | F591 (movers keep 97% against 96%) |

The one to look at: **F1129 and F1134's "before" arm (+6.14%, +6.21%) can't be rebuilt** with today's code. F1135's interval also moves from run to run. The rest of the list, with why each can't be rerun (mostly: needs a full WAR or VOE build), is at the bottom of the report.

## 3. What WAR's misses share, 2018-2020

[`WAR_MISSES.md`](WAR_MISSES.md). WAR version 1 (no saved WAR weekly forecast covers 2016-2017). No 2021-2024 row was read.

- Opponent's own forecast against the unit's miss: r -0.20 (offense), -0.30 (defense), same sign every season.
- Draft ideas, untested: **I1275** opponent in the weekly forecast (85%), **I1276** opposing quarterback for defenses (65%), **I1277** opposing receivers out (20%), **I1278** league level drift (30%).

## 4. The bundle: can't be seen

Card [`B1`](cards/bundle/B1-offense.yaml), committed before scoring: backup quarterback, his run value, line pass blocking, tight end out, beside the seated quarterback value (2020-2023). A planted +0.3% was found **2% of the time**. Not opened, so no piece was taken out. Defense had only one candidate, so it had no bundle.

## Not done

Nothing was merged or pushed, the vault stayed closed, and men who change teams were left alone. `recheck.py` covers 21 findings, not every VOE and WAR one.
