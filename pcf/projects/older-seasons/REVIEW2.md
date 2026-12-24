# Review of part two (the strategy chat, 2026-12-24)

Reviews `RESULTS2.md` on branch `claude/older-seasons-2-f1dc6f` (5fb18e1a, not merged). The report's numbers match its outputs, and `METHOD2.md` was committed before any repeat.

## Three follow-up checks: rules, written before running them

These come after the results were seen, so they can explain the verdict but never change it to "held".

1. **Does the old era lean lower overall?** The mean gap in movers' r (old minus new) over the 17 stats that aren't luck, resampling players across all stats at once. *Clear* if the 90% interval leaves zero. Also as the mean gap in the share of the stayers' r (movers' r minus stayers' r), which separates "travels less" from "noisier all round".
2. **Why did QB hits taken flip?** Four versions: as reported; every sack counted as a hit (only 82% to 95% are flagged, fewer in the old years); hits on non-sacks only; road games only on both sides (home scorers judge hits, and a QB who moves changes home scorer). Then the floor lowered to 100 dropbacks for more movers. If the old movers' r reaches 0.30 in most of the versions, the flip is a definition or small-sample matter; if it stays under 0.15, it stands as an unexplained difference.
3. **Is three old seasons' carry unusual?** Movers' lineup carry in each three-season window: 2013-2015 (guessed), 2016-2018, 2019-2021 and 2022-2024 (true), same penalty. If the new windows swing as far from their own pooled value as 2013-2015 does, the old seasons are no worse than any other three seasons.
