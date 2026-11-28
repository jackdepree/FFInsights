# 0055: qb-talent's exploration

**Date:** 2026-11-27 · **Decided by:** Claude (technical calls, for the CEO's veto) · **Asked by:** the CEO, 2026-11-27: "I love all three models please test them. Yes next epa per dropback is a great target. Yes pre register the exploration and run it in this session." · **Detail:** `projects/qb-talent/EXPLORATION.md` (pre-registered in commit 7ea85e4, then Results)

**The calls:**
1. **The window is 2016-2024** (the CEO: "We should use 2016-2024 as the years"). A stat that starts later is screened on its own years: PFR and coverage from 2018, FTN's charting 2022-2024.
2. **A dropback is credited to nflverse's `id`** (scrambles included; kneels and spikes out).
3. **EPA over the situation is EPA less the season's league mean in its cell** (down, distance, field, score). No context-live edition forecasts EPA.
4. **The floors:** QB seasons with 200+ dropbacks (100+ as a second reading) and QB games with 15+. A mover is a QB whose main team (most dropbacks) changes between seasons.
5. **The target and the baseline:** next season's EPA per dropback over the situation, walk-forward for 2018-2024. The baseline is his pulled EPA per dropback (stabilization's shrink, then the second pull's slope). Walk fits need 20 earlier pairs, since 2018 has 26 before it.
6. **Teammates' quality is read from their previous season** (receivers' catch over expected, YAC and separation, each pulled by targets / (targets + 60)). The line is the team's pressure rate on throws out in under 2.5 seconds, plus its designed-run EPA. The defenses faced are opponents' EPA allowed to other teams. Who is on his team next season is read from that season's targets, a stand-in for the opening roster.
7. **The latent abilities:** eight binary answers per dropback. Each item's difficulty comes from a per-season logistic on the situation, pressure, coverage and shotgun. The fit is a joint maximum a posteriori one, with abilities drawn from N(0, 1).
8. **After the run (no pass rule changed):**
   - the lasso is scaled on features known up to the target season;
   - `design()` sorts its rows, because positional arrays from two calls must align;
   - the readings beyond the pre-registration are marked as such in the outputs.
9. **The fourth look's controls** (the CEO: "Run the re-test, please"): the opponent's pass defense (EPA per dropback allowed to other teams), his team's plays, seconds a snap over expected and no-huddle share that game, and its season's designed-run EPA. Repeats are read on opponent-adjusted rates.
10. **The draft brief's calls:**
    - fits from 2006, test seasons 2016-2024, and the earlier-seasons check on 2010-2015;
    - trees aren't planned, since about 30 pairs a season leave nothing for them to find;
    - his team next season is read from its first game, not from the season's targets;
    - the map and the style ability are outputs, not forecasts.
11. **The value in points** (the CEO, 2026-11-28: "1; yes I approve. 2; yes the brief should add value in points to his team. 3; agree as is. 4; qb talent build will run when I give the go."):
    - replacement level is the average pulled EPA per dropback of QBs in their backup starts, from earlier seasons only;
    - his value is his pulled rate less replacement, times his team's expected dropbacks a game (last season's, then this season's shrunk toward it), since EPA is already in points;
    - the market check fits the closing spread on home field, team-season and opponent-season terms plus the starters' value differences, so the slope is read from starter changes within a season;
    - it is an output, not a rung: its check doesn't decide what ships.
