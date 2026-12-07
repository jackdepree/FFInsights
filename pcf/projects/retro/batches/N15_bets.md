# Night batch N15: odds and pass rules (written before any result)

Written 2026-12-06, before any N15 script was run. Odds are copied from `projects/IDEAS.md`. Test seasons 2019-2024; gains are the share of squared error removed, 90% intervals by resampled weeks (boards) or team-seasons (player-opportunity's rows). A tie goes to the simpler side. W14: the boards' walk can also forecast 2017-2018, reported beside.

## I145: soft targets for the yardstick's lasso

- **Odds (retro 4):** 30% it lowers rushing's squared error clearly. No size was written then. **Size written now:** rushing +0.2% (80% −0.8% to +1.2%); receiving 0.0% (80% −0.6% to +0.6%).
- **Teacher:** player-opportunity's R2 walk-forward rest forecast (carries for rushing, targets for receiving, per team game) times the position's yards per opportunity from earlier seasons. Rows without a teacher keep their true outcome.
- **Student:** the yardstick's lasso beside participation, fit on `(1 − w) × outcome + w × teacher`; the penalty is picked and the ranges are made against the true outcome. **w = 0.5 is the bet**; w = 0.25 and 0.75 are readings, and none is picked after the fact. Crude inputs alone is also a reading.
- **Pass rule:** on rushing, at w = 0.5, the 90% interval is above zero **and** the gain beats all 19 copies (teacher moved among players of the same week and position). Receiving is scored the same way. The package's yardstick does not change in this batch.

## I530: why the rest boards like the reconciliation

- **Odds:** 60% the difference is the board's unit (per game played against per team game); explains 0.5 of the rushing gain (80% 0.2 to 1.0).
- **Seen in the code before this rule was written:** the rest boards' outcome is per **team** game (a missed week counts 0), the same unit as player-opportunity's target. I expect the unit bet to fail.
- **Pass rule:** holds only if scoring in per-game-played units instead of per-team-game moves the carries gain by at least half of the board's +1.40%.
- **Also reported** (explanations, not bets): the reconciled column against R2 on the outcome as opportunities, changing one thing at a time: side (carries, targets, both), rows (all, the board's rows, positions), and a walk-forward straight-line refit of each column (the board's lasso refits its inputs, so a level error costs nothing there).

## I532: qb-talent's forecast on the rest-of-season passing board

- **Odds:** 40% it counts; +0.5% (80% −0.5% to +1.8%).
- **Input:** N14's form unchanged (rung 2's next-game forecast for every board row, opponent term included). His part alone is a reading.
- **Pass rule:** beside participation, the 90% interval is above zero and the gain beats all 19 copies (the yardstick's rule). If one or two seasons carry it, it graduates flagged small.
