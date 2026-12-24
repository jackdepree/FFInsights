# Review of part two (the strategy chat, 2026-12-24)

Reviews `RESULTS2.md` on branch `claude/older-seasons-2-f1dc6f` (5fb18e1a, not merged). The report's numbers match its outputs, and `METHOD2.md` was committed before any repeat.

## Three follow-up checks: rules, written before running them

These come after the results were seen, so they can explain the verdict but never change it to "held".

1. **Does the old era lean lower overall?** The mean gap in movers' r (old minus new) over the 17 stats that aren't luck, resampling players across all stats at once. *Clear* if the 90% interval leaves zero. Also as the mean gap in the share of the stayers' r (movers' r minus stayers' r), which separates "travels less" from "noisier all round".
2. **Why did QB hits taken flip?** Four versions: as reported; every sack counted as a hit (only 82% to 95% are flagged, fewer in the old years); hits on non-sacks only; road games only on both sides (home scorers judge hits, and a QB who moves changes home scorer). Then the floor lowered to 100 dropbacks for more movers. If the old movers' r reaches 0.30 in most of the versions, the flip is a definition or small-sample matter; if it stays under 0.15, it stands as an unexplained difference.
3. **Is three old seasons' carry unusual?** Movers' lineup carry in each three-season window: 2013-2015 (guessed), 2016-2018, 2019-2021 and 2022-2024 (true), same penalty. If the new windows swing as far from their own pooled value as 2013-2015 does, the old seasons are no worse than any other three seasons.

## What they showed ([explore2/review2_checks.txt](explore2/review2_checks.txt))

1. **The old era leans a little lower, clearly.** Movers' r is 0.09 lower before 2016 (90% -0.16 to -0.02) over 17 stats, 0.07 without QB hits taken (-0.14 to +0.01). About a third of it shows for stayers too (-0.03, -0.06 to -0.00), so part is plain noise. The gap between movers and stayers isn't clear (-0.06, -0.13 to +0.01).
2. **QB hits taken: neither rule is met.** No version reaches 0.30 before 2016 (-0.01 to +0.22 over eight), and two pass 0.15. With the floor at 100 dropbacks (40 and 53 movers) the new era falls from +0.51 to +0.22 and the difference is no longer clear. So the flip rests on 24 and 33 QBs and isn't a finding. F1106's rusher side is unaffected.
3. **Three old seasons aren't unusual.** Movers' carry by window: +0.01 (2013-2015, guessed), +0.09 (2016-2018), +0.27 (2019-2021), +0.00 (2022-2024, true lineups). The newest window sits as far below the pooled +0.14 as 2013-2015 does. Three seasons can't measure this in any era.

## Reading the failed planted check

It asked the average guessed league to beat the 95th percentile of the no-skill leagues on about 120 movers. True lineups barely pass a bar like that (+0.167 against +0.137), so it mostly measures three seasons' sample size, not the guessing. The rule was fixed beforehand and stands: Part B stays unclear.

## Verdict proposed

**H341: unclear, by the rules.** In plain words: the old data ranks the stats the same way and is a little weaker, not useless. **Guessed lineups add almost nothing over snap counts for player value** (0.88 against 0.87), so F1108 is the most useful result for future work.

The report's F1105-F1108 are fit to enter at the merge. The CONSISTENCY row for QB hits taken should say "small sample, unsettled", not "travels since 2016 only".

**Not checked:** the pooled look was chosen after seeing 13 of 19 gaps lean low, so its interval flatters it.
