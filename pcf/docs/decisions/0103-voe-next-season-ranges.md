# 0103: VOE publishes next-season ranges as a second pair of columns

2026-12-21, night batch N25 (I613, F906). The CEO: "Add the wider ones as the second pair of columns for voe."

**Decision.** `voe`'s history gains `next_q10` and `next_q90` (`pcf.experts.voe.next_range`). `q10`, `q90` and every other column are unchanged.

**What the columns mean.** An 80% range for the player's **own rate next season**, in `points` (expected points per chance), for those who then get enough chances to have one (qb 200, back 100, receiver 50, rush and run defense 300). `q10`-`q90` stay what they were: how sure we are of this season's value.

**Calls, any of which the CEO can veto.**
1. **Recipe:** N24 group 4's verdict form unchanged: `points` plus the 10th and 90th percentiles of earlier seasons' misses, by job and third of players by chances. A row of season s uses only value seasons before s.
2. **Names:** `next_q10`, `next_q90` (the next-season pair beside the old pair; "next" is the season `use_in`).
3. **Where they're null:** `cover`, `unit` and `line` rows (not tested), and 2016 (no earlier misses). 2017 and 2018 are published: 74.0% and 77.5% coverage.
4. **Publishing adds columns to the pinned history; it doesn't rebuild it.** The old columns are identical by construction and checked. It becomes `history_runs.job_values` version 2; version 1 stays pinned for `war`.
5. **A later full `voe` build writes both pairs** (`run.history`).

**Limits.** The centre is VOE's value, not a forecast of next season (no age, role or team change). Coverage is 75-80% by job on 2019-2023, not 80% everywhere, and backs in 2017-2018 covered 62%. The claim is conditional on the player qualifying next season: players who fall out of the league aren't in it. Most rows with a range (68% to 87% by job) belong to players below the qualifying chances this season.
6. **The lineman-absence term (I510a) is published in the same run folder as its own table,** `team_absence_retro.parquet` (`pcf.experts.voe.absence`), not as a column of the player history. **Retrospective only:** it counts who played, `known_before_kickoff` is false and `as_of` is the season's release. Its purpose, registered before building: an after-the-season account of how much of its line a team was missing.
