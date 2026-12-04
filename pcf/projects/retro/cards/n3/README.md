# Night batch N3 (saved walks): task cards for the external runner

Follow `pcf/docs/EXTERNAL_RUNNER.md`. Branch: `cline/n3`. Do the cards in this order, one at a time:

1. `I119.md`: a game's chance of 2+ touchdowns without a Poisson
2. `I117.md`: trees for td-expert's other forecasts
3. `I66.md`: blend the trees with the linear rung (context-live)
4. `I120.md`: a QB's thrown touchdowns as a mixture (the hardest; BLOCKED is a fine answer)

Not for the external runner (Claude Code runs them): I103 (needs opportunity-quality's next build, retro 3) and I139 (changes the package and the availability rewalk).

**Never read a folder or file whose name contains `vault`.** Those hold 2025.
Saved data lives under `C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data` (read only):
td-expert's saved features are `interim/td_expert/saved_<family>_<horizon>/` and its walks `interim/td_expert/walk_*.parquet`; context-live's saved walks are `outputs/context-live/<run_id>/`. Read the package code that wrote them (`pcf/src/pcf/experts/td_expert/run.py`, `.../context_live/back.py`, `.../context_live/run.py`) to learn the columns, but don't edit it.
