# 0127: team-capital v1's build calls

2026-12-27. Results: [`projects/team-capital/RESULTS.md`](../../projects/team-capital/RESULTS.md). Every call below can be vetoed.

1. **A ships only if it also beats aging refit without pay** (added before any score). Aging runs 3 points high on veterans, so a refit alone "beats" it by about 2%.
2. **Veteran (for A):** four completed seasons, or a veteran deal signed earlier.
3. **B is fit and scored on deals dated before the season's first game.** Undated deals are out; every deal not dated mid-season is reported as a second reading (+27% over comparables, +54% over the line).
4. **I1143's treated and control:** cash paid against the guarantee at signing; three nearest controls of the same season and position group; snaps with the deal's team, 0 if gone.
5. **I1140 tied, so B ships without career and recent snaps**, and was re-scored that way.
6. **The star part ranks WAR among all players**, not among the year's signers (changed after the first score; no verdict moved).
7. **B ships with no range** (it failed). `fair_price` rows carry a mean only.
8. **A's range** is the 10th and 90th percentile of earlier seasons' misses at the same forecast size.
9. **New tables:** `contract` gains a `terms` part; `cap_year` (cash paid by season) and `transaction` (the ESPN wire) are new. `known_at`: a season's cash after its Super Bowl; a transaction the day after its date.
10. **Publishing:** histories and the MLflow run are written in the building checkout's `data/`; the main data folder was only read.

**Not checked:** whether OverTheCap revises old rows; `contract.signed` rows are known from that year's draft, so a later view can show a mid-season deal of the same year early (team-capital filters by the wire's date; other readers don't).
