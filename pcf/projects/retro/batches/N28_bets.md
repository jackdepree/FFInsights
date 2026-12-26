# N28 "wire in what's proven": bets and design, written before any scored run (Claude, 2026-12-26)

## Present state (read from the code, nothing scored)

None of the seven is in the shipped code. I961's row is built (`composites/player_opportunity/qb.py`) and read by nothing. `qb-talent` still ships one flat backup-start offset (v2). `team-efficiency`'s champions are `off_next3_change` and `def_next3_ridge`; `pace` ships `proe_shrunk` with no backup term; `context-live` ships `4-live-trees` for depth of target; `stabilization` fits one k per rate.

## Pass rule (all)

Ship only if the gain beside **today's shipped forecast** has a 90% interval above zero (weeks resampled; players for stabilization), beats the best of 19 shuffled copies, at most a third of test seasons negative or else flagged small (W13 rule: still ships), and the earlier seasons don't reverse (W14: interval below zero there blocks). Test seasons 2016-2024 (or the expert's own), never 2025. Where the change is a shift on flagged rows, the primary score is the flagged rows; all rows is reported.

## Order

1. I1060/I961 (`qb_rushing` board, beside the saved `qb_rushing_next_lasso`; crude's pinned inputs unchanged).
2. I247 (`qb-talent`).
3. I41 (`def_next3_ridge`), then I54 (`off_next3_change`). Separate quantities.
4. I384 (`pace/proe_shrunk`; `dropbacks_full` and `runs_full` reported).
5. I185 (`stabilization`, next season).
6. I612 (`context-live`, depth of target).

No item changes another's baseline in these tests: every downstream reader stays on its pinned version. What a new champion does to readers of these experts is a publish step, not measured here.

## Design per item

- **I1060:** the row's average quarterback is taken from every quarterback (not the board's), as a live wiring would (N27's note); the lasso gets one more column. Earlier seasons 2017-2018.
- **I247:** two bins (under 100 dropbacks seen, 100+) in place of the flat offset, each walk-forward, on the listed starter's backup starts. Scored on backup starts beside v2. Earlier 2010-2015.
- **I41, I54:** N4's walk-forward flat shift on games 1-4, beside the champion (I54 was first scored beside ridge, not `change`).
- **I384:** N21's walk-forward shift by two bins of dropbacks seen on probable-backup games.
- **I185:** the shipped next-season rung rebuilt on a per-position m1 (k per position where 60+ player-seasons, else pooled), for the 4 rates that cleared (yards a route, aDOT, targets a coverage snap, aDOT allowed). Those 4 were picked on 2018-2024, so their earlier target seasons are the real check.
- **I612:** the passer's previous-season depth of target as one more field in the air-yards trees, 2023-2024 beside `4-live-trees`; earlier check on the back-history (2019-2022) beside its own rung.

## Odds (middle, 80% range), shrunk from the first test's size

| item | first size | bet on the gain beside today's forecast | P(ships) |
|---|---|---|---|
| I1060 + I961 | +2.83% of QB rushing squared error | +2.4% (+1.4 to +3.3) | 90% |
| I247 | +2.50% on backup starts | +1.3% (-0.2 to +2.8) | 60% |
| I41 | +4.47% flagged rows | +3.0% (+0.5 to +4.8) | 60% |
| I54 | +3.45% flagged rows (beside ridge) | +1.8% (-0.3 to +3.8) | 45% |
| I384 | +2.19% backup games | +1.6% (+0.2 to +2.9) | 60% |
| I185 | +0.49 to +0.89%, 4 rates | +0.3% per rate (-0.2 to +0.8) | 30% each; 50% at least one |
| I612 | +0.10% beside situation trees | +0.03% (-0.15 to +0.20) | 12% |

Expected: three of the seven ship (N28's row bet three or four).
