# 0158: the vault lock works by week (2026-12-29)

**Decided by:** Claude (technical calls), building the CEO's rule in [0157](0157-vault-2026.md). Each call is open to veto.

`pcf.core.vault.window(today)` is the one answer to "what is open". The script guard (`core/seal.py`), the backtest, `pcf info`, the scorecard and the fantasy product's history reader use it.

**Calls**
- **From the schedule only:** game type, week and date from the raw nflverse file. Scores are never read.
- **Fails shut:** a week opens from the day after its last game (US Eastern), and only if the schedule was downloaded after that game. A missing or stale file opens nothing new.
- **Weeks open in order:** one unplayed game also holds back every later week.
- **Playoff rounds match by game type,** and a round opens only with all its games listed (6, 4, 2, 1).
- **In a guarded read,** a vault-season row with no week (a season total) or with week 0 stays sealed until the season is fully open. Other season columns (`x_season`) are paired with `x_week`, and judged as season totals without one.
- **Backtests keep 2016-2024 by default,** so old numbers reproduce. `open_weeks=True` (`pcf backtest --open-weeks`) adds 2025's open weeks. It drops season-level steps and any outcome not known before the first sealed kickoff, so a rest-of-season total can't carry sealed games into a score. It isn't logged as opening the vault.
- **The fantasy product's default history** stops at the last season open from start to finish (2024 today, 2025 after the 2026 Super Bowl).
- **Frozen 2025 tests are pinned to 2025:** `outcome-distributions`, `fantasy-projections` and `game-simulator` name the year themselves; `team-capital` already did.

**Not covered**
- A game postponed with no new date keeps its old date in the schedule, so once that date passes and the file is downloaded again, its week would open. Only scores could tell, and we don't read them.
- The guard checks only reads made by scripts. Package readers stop at their own `LAST = 2024`.
- `open_vault=True` still means all of 2025. A new project's vault under 0157 (2025 Week 17 on and 2026) has no runner yet.
