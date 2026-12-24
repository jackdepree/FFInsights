# 0104: N27's forecast half, the technical calls (2026-12-22)

Night batch N27 part A ([report](../../projects/retro/batches/N27_A.md)). Any of these can be vetoed before the merge.

1. **The blend lives inside `eff_rest`'s expert class**, not in a saved history read back: the live run uses the class, so the rest-of-season forecast switches at the merge. Each fit walks its own earlier seasons to set the range offsets (the live job took 688 s of its 2,370 s limit).
2. **Version 2's history is walked from the saved features** (`n27_blend.py`), with no MLflow run. Version 1 is untouched.
3. **The next-season forecast reads VOE's saved plays** (nflverse EPA a play, seasons before the target season), as N26 did. It is data, not a VOE model's forecast. `voe` is not in player-opportunity's `depends_on`; the build chat should decide whether to list it.
4. **Only what the two proven gains touch moves at the next game.** Backs' usage thirds and the rookie correction learn the shipped recency picks' misses from 2016; every other dispersion is still fit on the one-weight walk. On 2019-2024 no other row of the history changes.
5. **The rookie lift does not move the `_if_plays` forecasts** (not what was tested). Targets, carries and opportunities are each corrected on their own, so lifted targets plus carries differ from lifted opportunities by 0.022 a game on average.
6. **The live adapter reads draft numbers from the roster tables at the run's moment** (the saved history reads them as of now; a draft number doesn't change).
7. **The QB rushing row is package code (`composites/player_opportunity/qb.py`) with no forecast wired to it.** I1060 was a test.

## At the merge (2026-12-23)

8. **The rookie lift is off** (the CEO: "Yes, merge both and publish N27, rookies off"). `ranges.forecast` takes `lift=False` by default; the code stays for tests. On 2017-2018 it was a tie and rookies' carry range score got 1.57% worse (F973). So calls 5 and 6 describe code that doesn't ship.
9. **Published and pinned:** opportunity-quality `eff_rest` version 2 `15c8d6fd7cb74faaa668fe37614937e6`; player-opportunity next game version 2 `ab0970f2822c431e97cb3f9c1482a6fb`; next season version 2 `83e35ff8acab4ed38fe0111b5710995f`. Against version 1 of the next-game history, no mean moved and only backs' carry and opportunity ranges changed. The rest-of-season history came out the same, so its pin stays.
10. **`voe` is added to player-opportunity's `depends_on`** (call 3).
