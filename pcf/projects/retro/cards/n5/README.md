# Night batch N5 (team ratings): task cards for the external runner

Follow `pcf/docs/EXTERNAL_RUNNER.md`. Branch: `cline/n5`, made from `main` in the main FFInsights folder. Do the cards in this order, one at a time:

1. `I127.md`: teams hit hard by injuries rebound
2. `I415.md`: prime-time slots as the league's preseason read (a long shot)
3. `I227.md`: the opponent in every next-game player forecast (the longest run)

Not for the external runner (Claude runs them): I31 (needs pace's and game script's forecasts), I32 and I243 (refit team-efficiency's and qb-talent's rungs), I42 (judged on 2026 live data), I115 (an Elo variant), I418 (needs a data source not yet read).

**Never read a folder or file whose name contains `vault`, and never load the 2025 season.** Data lives under `C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data` (read only). Read tables with `from pcf.data.tables.store import load` (`load("<table>", parts=[...], seasons=[...])`); the tables are the folders under `data/tables/` and their parts the folders inside each. Read package code to learn columns; never edit it.
