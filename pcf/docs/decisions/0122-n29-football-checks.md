# 0122: night batch N29, the technical calls (2026-12-26)

Results: [`projects/retro/batches/N29.md`](../../projects/retro/batches/N29.md). Any of these can be vetoed before the merge.

1. **H297 starts at 2010, not 2006.** Before 2009, play-by-play names the receiver on under 1% of incompletions (F1136), so
   yards per target can't be built. Targets start in 2009.
2. **H311's team plant is one effect per team, kept across seasons.** The rules said "per team-season", but an effect redrawn
   each season can't move last season's weight by construction.
3. **I1098's baseline is a stand-in:** `main` ships no season yards-per-target projection.
4. **H310 by week counts catches plus drops as the catchable balls** (PFR has no catchable count), and a planted check for the
   quarterback's series was added.
5. **H312 is read strictly as written:** its "for movers too" clause fails it.
6. **I1099 graduates but doesn't ship:** it reverses on 2014-2017 (the charter's earlier-seasons block).
7. **I1099 reads player-opportunity's cached team-games** and calls its `team_walk`; nothing is rebuilt or written there.
8. **A cost plant was added to I1147** (its rules named only the habit plant).
9. **`pcf.validation.crossed`** holds the shared two-owner code, so later attribution questions don't rewrite it.
