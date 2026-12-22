# N25: bets and pass rules (committed before any run)

Night batch N25 (VOE's next round), 2026-12-21. Odds in `IDEAS.md` stay as they are; the bets below add a pass rule, odds, a middle and an 80% range for each item. Test seasons stop at 2024; the 2025 vault stays closed. Code read before writing this; nothing run.

## Item 0 (housekeeping): why the VOE recreation differs from run to run (F908)

- **What I suspect:** `first_look.on_field` uses `unique` with no order, so (a) the `unique` on game, play and position label inside `recreation` keeps a different player when two share a label, and (b) the training rows reach the trees' row sample and early-stopping split in a different order.
- **Pass:** a test builds the recreation from the same rows in two different orders and gets identical ratings and values; the test fails on the old code.
- **Odds:** 90% the fix makes two runs identical.
- **Shipped values:** "unaffected" means a rebuild of the history from the cached plays matches the pinned run `1ac8bb36` to within 1e-9 in every numeric column, in two processes. **Odds:** 80% unaffected for `value`, `points`, `sd`, `q10`, `q90`; middle of the largest difference 0, 80% range 0 to 1e-9. The likeliest break is `team` or `group` for a player with a tie, or the unit term's solver at rounding size.
- Shipped values are not changed whatever the answer.

## I613: next-season ranges as a second pair of columns (`next_q10`, `next_q90`)

- **Recipe (N24 group 4's verdict form, unchanged):** per job (qb, back, receiver, rush, run_d), the row's `points` plus the 10th and 90th percentiles of earlier seasons' misses (next season's own rate less `points`), by thirds of chances. For season s only pairs whose value season is before s (their next season has ended by s's end). Coverage (`cover`), unit and line rows stay null: not tested.
- **Pass:** (1) every existing column of the pinned history is identical after the change; (2) from the package columns, coverage 2019-2023 is 75-85% pooled and 70-90% in every job; (3) no look-ahead: changing a later season's rates doesn't move an earlier season's columns (a test).
- **Odds:** 92% all three pass. **Size:** coverage 2019-2023 middle 78.2% (80% 78.0 to 78.4: it's a rerun of N24, not new evidence).
- **Earlier seasons (a reading, no rule):** 2017-2018 have one or two seasons of misses. Middle 76% coverage, 80% range 68 to 82. If either of 2017 or 2018 falls outside 70-90% pooled, its columns are published as null.

## I510(a): the lineman-absence column, retrospective only

- **What it is for, registered before building:** an after-the-season account of a team's offense: how much of its line it was missing, for team-season roster accounts of completed seasons. It is **not** a forecast input for the season it describes, because it counts who actually played; no in-season model may read it for that season. It makes no claim that a team hit by absences rebounds next year (I127 was killed).
- **Its evidence is the same seasons as N17 and N24** (F901). This is a build of a known number, not a new test.
- **Form:** team-season, offense: 0.49 x the mean number of usual starting linemen missing a game (N8's absence definition). Saved as its own table, not as a column of the player history.
- **Pass:** the package's table matches the N24 script's team-season column within 1e-9, and the offense roster-change gain over the shipped sums on 2019-2024 comes back +4.08 points (within 0.05).
- **Odds:** 85%. **Size:** +4.08 (80% +4.03 to +4.13).

## I965: the blend's own range offsets (test only)

- **Verdict form:** for test season s, the 10th, 50th and 90th percentile offsets are fit (the experts' `fit_offsets`, same grouping) on the 50/50 blend's walk-forward misses from seasons before s. Mean unchanged.
- **Reading beside it:** the experts' own construction, offsets fit on the blend's misses on the late fifth of each training fold.
- **Pass (the row's):** on 2016-2024 the 80% range covers 78-82% and the range score against the blend with the lasso's offsets doesn't lose (90% interval's upper end above 0).
- **Odds:** the row's 70% stands. **Size:** +0.3% of the range score (80% -0.1% to +0.8%), coverage 80% (80% 78 to 83).
- **If the gain is a tie:** a planted check, outcomes drawn as the blend's mean plus resampled misses, must show coverage near 80% and the right offsets winning.
