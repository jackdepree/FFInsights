# 0104: N27's forecast half, the technical calls (2026-12-22)

Night batch N27 part A ([report](../../projects/retro/batches/N27_A.md)). Any of these can be vetoed before the merge.

1. **The blend lives inside `eff_rest`'s expert class**, not in a saved history read back: the live run uses the class, so the rest-of-season forecast switches at the merge. Each fit walks its own earlier seasons to set the range offsets (the live job took 688 s of its 2,370 s limit).
2. **Version 2's history is walked from the saved features** (`n27_blend.py`), with no MLflow run. Version 1 is untouched.
3. **The next-season forecast reads VOE's saved plays** (nflverse EPA a play, seasons before the target season), as N26 did. It is data, not a VOE model's forecast. `voe` is not in player-opportunity's `depends_on`; the build chat should decide whether to list it.
4. **Only what the two proven gains touch moves at the next game.** Backs' usage thirds and the rookie correction learn the shipped recency picks' misses from 2016; every other dispersion is still fit on the one-weight walk. On 2019-2024 no other row of the history changes.
5. **The rookie lift does not move the `_if_plays` forecasts** (not what was tested). Targets, carries and opportunities are each corrected on their own, so lifted targets plus carries differ from lifted opportunities by 0.022 a game on average.
6. **The live adapter reads draft numbers from the roster tables at the run's moment** (the saved history reads them as of now; a draft number doesn't change).
7. **The QB rushing row is package code (`composites/player_opportunity/qb.py`) with no forecast wired to it.** I1060 was a test.
