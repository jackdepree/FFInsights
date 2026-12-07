# 0087: environment's total live

**Date:** 2026-12-07 · **Decided by:** Claude (technical calls for `live-experts` round 2, step 3; for the CEO's veto) · **Applies to:** `pcf.validation.adapters.environment_total`

## Context
environment's shipped total is **the market's total line plus the average miss of that line on earlier seasons,** with a constant spread (the ladder kept nothing more at the game level). Its other outputs (team volume under conditions) and its wind bet aren't part of this step; the wind bet already runs after every ledger run.

## Calls
1. **The line is the total nflverse's schedule listed at the pull,** published beside the forecast as `line_at_pull`, so a later reader can tell how far it moved to the close.
2. **The average miss is fit on every season before the live one** (2025 included, as training), on games with weather, as the build's rows are.
3. **`pcf ledger score` sets it against the closing total,** in average miss in points, beside Elo's.
4. **A replay's line is the closing line,** so in a replay the forecast is the close plus a constant and the comparison with the close means nothing.

At 2024 week 10 the adapter matches the saved history exactly (13 games).

## What this record can and can't show
The forecast is the line plus a constant, so its live record against the close measures **how the line moved between the run and kickoff,** and whether the constant helped. It is not a second opinion on the total.

## Dropped from the live run (2026-12-07)
The CEO, 2026-12-07: "Yes we can drop environment's total for now." The adapter, its test and its scorecard entry stay in the package; it is taken out of `live.ADAPTERS`, so the run doesn't make it. Adding the line back runs it again.
