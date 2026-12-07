# 0085: live adapters, and player-opportunity's

**Date:** 2026-12-07 · **Decided by:** Claude (technical calls for `live-experts` round 2, step 2; for the CEO's veto) · **Applies to:** `pcf.validation.adapters`, `pcf ledger run`

## Context
td-expert, opportunity-quality and availability follow the Expert contract and join the live run with one line each. player-opportunity, qb-talent and environment make their forecasts in their own pipelines, which read whole seasons at once and stop at 2024.

## Calls for every adapter
1. **An adapter runs the pipeline's own functions at the run's moment** and keeps the rows for the games due. The pipelines gained parameters (a moment, a last season, a test season); their maths and their saved histories are unchanged.
2. **Every adapter's moment is Saturday noon** (Thursday noon for Thursday and Friday games), the same as the experts they sit beside.
3. **The listed starter and lines come from the schedule as it was pulled** before the run. The gateway dates them at kickoff, because past seasons only hold closing values; for a game that hasn't kicked off, what is on disk was known when it was pulled. **In a replay they are the closing line and the real starter,** which is hindsight. A replay is never counted.
4. **An adapter that needs another model's rows runs after it** and reads them from the same run (`live.NEEDS`). If that model failed, the adapter fails too, and says why.

## player-opportunity
5. **The player rungs are fit on 2016-2024, not 2025.** They are fit where participation has a walk-forward history (rule e), and there is none for 2025: making one would open the vault. His state and his team's volume still read 2025 and 2026 as past games. This changes when the vault is opened and participation's history is extended.
6. **Shipped quantities only:** next game `targets`, `carries`, `opps` (unconditional, mean and q10-q90) and rest of season `ros_targets`, `ros_carries`, `ros_opps` (per team game left).
7. **The recency weight for the 2026 forecasts is picked on the walk's earlier seasons,** the build's own rule moved one test season on.

## Scoring
8. **A pipeline model's outcome is rebuilt from the build's definitions** (`adapters/truth.py`): the player's targets and carries in the game (0 if he didn't play), the same per team game left for the rest of the season (scored when the season ends), and the starter's EPA a dropback over the situation with 15+ dropbacks.
9. **No ECR comparison of targets and carries:** nflverse's FantasyPros archive holds ranks and projected points, not projected targets or carries.

## Why not the alternatives
- **Rewrite each pipeline as an Expert:** a second model to validate (brief, call 1).
- **Predict 2026 with the pipeline's saved coefficients:** none are saved; the pipelines refit by season.
