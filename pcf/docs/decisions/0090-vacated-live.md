# 0090: vacated-live in the live run

**Date:** 2026-12-08 · **Decided by:** Claude (technical calls for `live-experts` round 2, step 4; for the CEO's veto) · **Applies to:** `pcf.validation.adapters.vacated_live`

## Context
vacated-live ([0050](0050-vacated-opportunity-build.md)) walks each season week by week. It follows the adapter rule of [0085](0085-live-adapters-and-player-opportunity.md).

## Calls
1. **Snap, target and carry share** for each player-game due, with the change an expected absence makes. A player who sits gets a row too (the forecast is "if he plays").
2. **The chance each top player plays comes from this run's `availability/next_logit`.**
3. **The pair part's penalty and the ranges come from the walk of 2014-2024,** because availability's saved history stops at 2024. The transfer rates are fit on every completed season, 2025 included.
4. **The live season takes last walked season's typical swing.** The range is scaled by the player's own swing, pulled toward his group's median. The backtest took the median over the whole season, later weeks included (a small look-ahead). Early in a live season the weeks so far would put it near zero. So a live run uses the median of the last walked season (2024).
5. **Before anyone has missed a game, the pair part is 0** (`live.fill_pair`). Cut at week 2 or 3, the walk had no pair columns at all and every forecast came out empty. The backtest's rows are unchanged.

## Checks
At 2024 weeks 2, 3 and 10 the means equal the saved history exactly. The ranges' median width is 0.89 to 1.01 of the backtest's (call 4): narrower, most for snap share early in the season.

## Limits
No rows in week 1 (no earlier game) or the playoffs. No rows if the week's roster isn't published.
