# 0089: line-play and dline-play live

**Date:** 2026-12-08 · **Decided by:** Claude (technical calls for `live-experts` round 2, step 4; for the CEO's veto) · **Applies to:** `pcf.validation.adapters.line_play`, `dline_play`, `lines`

## Context
Both are in-season pipelines (decisions 0064, 0065) that forecast a team's next game, and for some quantities the rest of its season. They follow the adapter rule of [0085](0085-live-adapters-and-player-opportunity.md).

## Calls
1. **The shipped quantities only:** line-play's 5 (`ceo.shipped`) and dline-play's 7 (`history.IN_SEASON`). The between-seasons histories aren't forecasts of a game and aren't run.
2. **A game not yet played gets an expected size.** Both builds weight a game by its dropbacks or carries, and their ranges narrow as that count rises. The backtest used the game's own count; before kickoff there is none, so a game due takes its team's average over the previous 8 games (times the games left for a rest-of-season quantity). The games due carry no target, so they never train a fit.
3. **Participation is read through last season** (rule m): this season's isn't published until it ends.
4. **`matchup_pressure_next_game` is fit on 2016-2024.** It reads line-play's `pressure_next_game`, whose saved history stops at 2024; for the games due it reads this run's line-play forecast. The other eleven quantities train on 2025 and earlier.
5. **The published columns are the main drivers** (`five_pm`, `qb_pm`, `m_sh`, `m_yb`; `defteam`, `d_sh`, `d_st`, `o_sh`, `o_st`), not every column in the histories (`five_snaps`, `m_shq`, `ravg`, `star_out` are left out).
6. **Regular season only,** as both pipelines are: no rows for playoff games.

## Checks
At 2024 week 10 all 12 quantities' means equal the saved histories exactly (13 games). The ranges' widths are 0.97 to 1.07 of the backtest's at the median; single games differ more (0.70 to 1.44 for the stuff quantities), which is call 2.

## What this record can and can't show
The pressure and pass quantities are measured against participation, which is published after the season, so they can't be scored until then.
