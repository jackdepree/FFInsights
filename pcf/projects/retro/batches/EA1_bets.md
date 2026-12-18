# Night batch EA1, the expectation audit's follow-ups (I879, I880, I881): design calls, odds and pass rules

Written and committed **before any run** (2026-12-17; the CEO picked EA1). The odds and sizes marked "idea row" are the
audit build's (`IDEAS.md`) and stand. Extra readings are marked "added". All scripts start with `seal()`; seasons end at
2024; the 2025 vault stays closed. Runs use a copy of the data folder inside this worktree (`pcf/data/`, gitignored),
copied from the main checkout after the audit's rebuild; nothing in the main checkout is written.

**Seen before writing (reading code and tables, no results):** voe's shipped columns don't appear to use `cp` or
`xyac_mean_yardage` (only the rejected rungs R2b and R3 do); `pcf_cp` is filled on about 4,900 pass plays (2016-2024)
where nflverse's `cp` is empty; there is no team pass-yards board.

**Copies:** 19, shuffled within week (the yardstick's). **Intervals:** 90%. **Planted checks (W37):** every null gets a
planted effect of a stated size, to say what the test could have seen.

## I879: voe reads our walk-forward expected yards after the catch and completion chance

1. **The swap:** `cp` becomes `pcf_cp` and `xyac_mean_yardage` becomes `pcf_xyac` (both from `play.xyac`), everywhere voe
   reads them. Ours are used as the table defines them; a second reading keeps them only where nflverse's is filled.
2. **The check:** voe's roster-change test (team EPA over expected a play, offense, targets 2019-2024, plus the
   2017-2018 check) on the shipped rung R4 and on the rungs that read the columns (R2b "nearer offensive jobs", R3 "all
   additions"), old against new.
3. **"Clearly better":** new minus old on R2b's offense, interval above zero.
4. **The swap goes into voe's code** (the audit's rule: a tie ships the swap, for one set of expectations across
   projects) if the shipped values are unchanged and neither R2b nor R3 is clearly worse. It is then "graduated: no
   gain, for consistency". If it is clearly worse, it is killed.
5. **Planted:** add to each team-season's target an effect from a new random column that explains 1%, 3% and 6% of the
   error, and see how often the old-against-new comparison finds it (20 draws each).

| Bet | Odds | Size |
|---|---|---|
| R2b clearly better with ours (idea row) | 10% | 0% (80% -0.2% to +0.2%) |
| Shipped values identical to the last digit (added; near-certain from the code) | 95% | 0 |
| R2b's and R3's verdicts against R1 unchanged (added) | 90% | |

## I880: next season's pass-rate-over-expected forecast and early pass yards

1. **The forecast:** stabilization's team next-season `off_proe` on its shipped rung (the second pull, `pull`), rebuilt
   walk-forward from today's `pcf_pass_oe` with stabilization's own code; for season S it uses S-1 and earlier only.
   It is centred (0 = the league's average).
2. **"The crude forecaster's team pass yards":** no such board exists (its team target is all yards). The primary board is
   the **passing board** (the starting QB's passing yards, next game), the closest thing to team pass yards. Second
   reading: the team board (all yards).
3. **Input:** the forecast for his team in weeks 1-4, 0 in other weeks. Scored on **weeks 1-4 only** (every row is still
   fit), beside participation (players) or Elo (team), 2019-2024.
4. **Pass rule:** the gain's interval above zero and above all 19 copies, on the passing board.
5. **Also reported (added):** the same beside participation + pace (which carries the team's season-to-date pass rate
   over expected: the destination's own input, W22).
6. **Planted:** add to the outcome a multiple of the input worth 0.5% and 1.5% of the weeks 1-4 squared error (5 draws of
   a shuffled copy each), and see if the interval clears zero.

| Bet | Odds | Size |
|---|---|---|
| Passing board passes (idea row) | 20% | +0.1% (80% -0.2% to +0.6%) |
| Team board passes (added) | 10% | 0% (80% -0.2% to +0.4%) |

## I881: do the dropback measures still pay with 2020 left out?

1. **The measure:** the audit's `h260.py` unchanged (same expectations, history, board, seeds).
2. **Primary:** dropback success over expected, play level, scored on passing-board rows of **2019 and 2021-2024** (the
   walk still trains on 2020 where it did). **Pass rule:** interval above zero and above all 19 copies.
3. **Added:** the same for dropback yards and first downs; all three on game sums; a version with 2020 also dropped from
   the training rows.
4. **For the reading of H260 (added):** all 18 outcomes at both levels rescored without 2020, and H260's rule reread.
   H260 stays closed whatever this says: that is the CEO's call. It is evidence only.
5. **Planted (if the primary fails):** add to the outcome a shuffled copy of the input worth 0.5% and 1% of the squared
   error (5 draws each).
6. **The verdict's words:** passes = "still pays without 2020" (F854's flag softens); fails = "F854 rests on 2020"
   (F854 is rewritten). Either way F854 stays flagged small unless the gain is positive in every season.

| Bet | Odds | Size |
|---|---|---|
| Dropback success passes without 2020 (idea row) | 40% | +0.4% (80% -0.2% to +1.0%) |
| Dropback yards passes (added) | 30% | +0.3% (80% -0.3% to +0.9%) |
| Dropback first down passes (added) | 20% | +0.2% (80% -0.3% to +0.7%) |
| Success passes with 2020 out of training too (added) | 35% | +0.4% |
| H260's rule still reads "failed" without 2020, both levels (added) | 90% | |
