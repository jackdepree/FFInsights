# 0106: the scorecard reports a second interval that also draws the season

2026-12-22, night batch N27 (I631, F611, F984).

**Decision.** `ledger_score.scorecard` adds `season_interval_lo_x100` and `season_interval_hi_x100`. Each of 2,000 draws picks one backtest season, then as many of its weeks (of the live week numbers) as were live, with replacement. 90%, the config seed.

**Calls, any of which the CEO can veto.**
1. **Beside, not instead of.** `flag` and `worse_than_interval` still read the week interval. Switching the flag to the season one is the CEO's call: it would flag less often.
2. **One season per draw,** not a mix: the live season is one season, easy or hard as a whole.
3. **The week interval is left as it was**, though it isn't reproducible (F985). Sorting in `backtest_weeks` would fix it and would move the live numbers once, within their own noise; N27 wasn't to change live results. (Replaced at the merge: decision 0107 sorts them.)

**Limits.** There are nine backtest seasons, so the season interval leans on whichever is most extreme. A live season unlike any of the nine can still fall outside.
