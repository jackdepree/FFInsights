# 0121: night batch N28, wiring in what's proven (2026-12-26)

Technical calls ([report](../../projects/retro/batches/N28.md), [bets](../../projects/retro/batches/N28_bets.md)). Any of these can be vetoed before the merge.

1. **The quarterback flags are rebuilt point-in-time** (`experts/qb_starts.py`). N4's I54 and N21's I384 read the game's own listed starter, which is known at kickoff; team-efficiency and pace run on Saturday. The flags now read earlier games' starters, the injury report (Out or Doubtful) and the weekly roster.
2. **A flat shift is fit inside the expert** (`baselines.common.fit_shifts`): the recency-weighted mean training miss on flagged rows (none under 10 flagged rows), added in `predict`; the ranges' offsets are taken after it. N4 and N21 walked a shift over saved misses. This needs no second pass and is walk-forward by construction.
3. **I41 and I54 move the champions' `mean` only.** The published `off_rating` and `def_rating` are unchanged, so the crude forecaster (which reads those) sees no difference.
4. **I384 shifts `proe_shrunk` only**, in two bins (under 100 career dropbacks, or more). Dropbacks and runs were not tested.
5. **I247 replaces the flat offset with the two bins** wherever a bin has 20 earlier backup starts, else the flat one. Version `qb-talent` v3.
6. **I185 changes only the rate's own M1** in the next-season rungs (`nextseason.PER_POSITION`); the other rates' M1 as ridge inputs stay pooled, and so does in-season. Only targets a coverage snap. Version `stabilization` v2.
7. **The QB row is wired as the pulled product with k = 8, no line, from this season and the one before** (`qb.moment_row`), not N27's lined row with k chosen by season: a forecast at one moment reads two seasons. It was re-scored in that form. It goes into `qb_rushing`'s next-game lasso only (the form tested).
8. **Nothing is wired for I612** (a tie).
9. **Pinned versions are not changed** (publish steps in the report).
