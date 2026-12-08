# 0091: game-replay's ranges live

**Date:** 2026-12-08 · **Decided by:** Claude (technical calls for `live-experts` round 2, step 4; for the CEO's veto) · **Applies to:** `pcf.validation.adapters.game_replay`

## Context
game-replay ships rung 0: a normal range around Elo's margin and a last-8 line for the total, with the points of each side drawn from the two together. The replay engine itself isn't shipped.

## Calls
1. **Four ranges per game due:** home points, away points, margin, total.
2. **The points are computed from the joint normal exactly,** not from 1,000 random draws, so a re-run gives the same numbers. The centres are the build's; against its saved draws the means differ by up to about 1.1 points, which is the draws' own noise.
3. **Elo's margin for the games due comes from this run's `elo/margin`.** Its saved history stops at 2024, so the margin's width and the margin-total correlation come from seasons through 2024; the total's line and width read 2025 too.
4. **Regular season only.**

## What this record can and can't show
The margin's centre **is** Elo's, so the margin range says nothing Elo's own record doesn't, apart from its width. What is new is the total and the two sides' points. The build already said so: a calibrated range, not an edge (the market's is 2-4% better).
