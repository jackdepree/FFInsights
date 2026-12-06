# 0081: next season's opportunity forecast includes rookies, from draft capital

**Date:** 2026-12-06 · **Decided by:** the CEO ("Yes next season forecast should include rookies, we will need to expand on this in future experts") · **Applies to:** `player-opportunity` (next season, N1), future experts

## Context
`player-opportunity`'s next-season forecast (N1, decision 0078) has rows only for players with a past season, so rookies have none. Night batch N14 (I493, F533) found that the draft pick alone removes 43% (90% 32 to 52) of a position-mean forecast's squared error for a rookie's first-season opportunities per team game, every season 2016-2024.

## Calls
1. **Rookie rows go into the next-season forecast** in `player-opportunity`'s next round, built in the package with tests (N14's script is discovery only).
2. **Their known-at date is the draft** (late April), not 1 March like the other rows. The forecast publishes in two waves: veterans on 1 March, rookies after the draft. The cadence stays `offseason_events`.
3. **The draft-capital form starts as N14's:** first-season opportunities per team game from the pick, by position (RB, WR, TE); a drafted player who never plays counts 0. I531 (the drafting team's vacated opportunities) is tested beside it in the same build.
4. **The baseline is weak, and that's said wherever it's reported:** the market already knows the pick. The gain says the forecast needs these rows, not that PCF has an edge on rookies. The build compares them to ADP or ECR where free history exists.
5. **"Expand in future experts"** (the CEO): rookies' rows are a start. Later experts (roles, aging, a college or combine source, which would need the CEO's sign-off as a new data source) build on them.
