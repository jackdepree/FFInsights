# 0086: qb-talent live

**Date:** 2026-12-07 · **Decided by:** Claude (technical calls for `live-experts` round 2, step 2; for the CEO's veto) · **Applies to:** `pcf.validation.adapters.qb_talent`

## Context
qb-talent's pipeline builds a cache of every season's dropbacks, walks QB games, and stops at 2024. Its walk only makes a forecast for a game that has a row, and a game due has none yet.

## Calls
1. **The pipeline runs as built, with its seasons moved to 2026** and every read cut at the moment (`data.at_moment`), into its own cache (`data/interim/qb_talent_live/`), so the build's cache is never touched.
2. **Each listed starter gets a placeholder row for the game due** (one dropback worth nothing). Forecasts read games strictly before, and every fit skips games under 15 dropbacks. Checked: setting the placeholders to 40 dropbacks at +2 EPA changes no forecast.
3. **2025 is read as past games and training** (the brief of round 1: "Training on 2025 is fine; scoring it isn't").
4. **Two models:** `qb-talent/next_game` (the listed starter's EPA a dropback over the situation, with the backup-start offset, v2's champion) and `qb-talent/value` (points a game over a backup, with the usual starter's beside it).
5. **`qb-talent/value` is recorded but not scored:** points over a backup who didn't play is never observed.

## What the live rows can't match
**The pipeline measures each play against the whole season's league average for its situation.** A live run only has the season so far. At 2024 week 10, the live forecasts differ from the saved history by a median 0.008 EPA a dropback (largest 0.020; value 0.15 points, largest 0.77; correlation 0.998). Reading whole seasons, the same code reproduces the history to 17 decimal places, so this is the only difference.

That also means **qb-talent's backtest carried a little look-ahead** in what it scored against and what it built from. It is small next to the forecast's spread, but it is not zero, and it is for the build chat to log.

**The listed starter isn't always who plays.** At 2024 week 10, 3 of 26 listed starters took no dropback. Their forecasts are never scored.
