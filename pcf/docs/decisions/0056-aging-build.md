# 0056: aging's build, its technical calls

**Date:** 2026-11-27 · **Decided by:** Claude (technical calls, for the CEO's veto) · **Project:** `aging` (the build of the agreed brief, `projects/aging/BRIEF.md`, the CEO, 2026-11-27: "I agree to the brief. No vetoes. No scope change.") · **Vetoes:** none on calls 1-31 (the CEO, 2026-11-28: "No vetoes. Please proceed"). Calls 32-33 came after, from the CEO's answers; the CEO set call 32's reach ("Scale it at every position as a units fix") and approved the merge ("yes you may merge").

The odds the build is scored against are the brief's "What we expect" (W16, written before the build) and the ideas' rows in `IDEAS.md` (written 2026-11-25 and 2026-11-26). The ideas' pass rules were written in `ideas.py`'s header at 22:15 local, before the ideas ran. Results: `projects/aging/RESULTS.md`; the reports in `projects/aging/build/`.

## Calls made during the build

**Data and rows** (`pcf.experts.aging.data`, `frame`):
1. **Targets from play-by-play, every season.** The assembled `player_game` table carries the stats table's own `targets`, which is about a third short in 2003-2008 (about 30,000 a season against 47,000). It is dropped before the joins, and targets are rebuilt from play-by-play (`pass_targets`, with a jersey fill for receivers the play-by-play names by jersey only). Efficiency (EPA an opportunity) comes from play-by-play too. After the fix every season has 46,000-47,000 targets.
2. **Positions:** FB and HB are RB; T, G, C, OT, OG are OL; DE, DT, NT are DL; OLB, ILB, MLB are LB; CB, S, SS, FS, SAF are DB; K, P, LS stay apart. Corners and safeties are one group (DB), as the exploration had them.
3. **Camp bodies are dropped** in snap seasons (2013 on): a player-season whose only roster game is week 1 and who has no snap on his side. The 2016 week-1 roster lists about 780 such players (2,648 player-seasons become 2,151), and they made 2017's still-playing forecasts look 18 points too high.
4. **k is fit on seasons up to the origin season** (the exploration's `k_of`, per position and kind), so the pull never reads the target season.
5. **Centring on this season's position mean** (players with 2%+ share): the era comes out, and the target (next season's share less this season's mean) is known at the season's end.
6. **The weight is his team's opportunities over his roster games, in thousands** (`n/1000`). The first version divided by a median over all seasons; that is scale-free in least squares so nothing leaked, but a fixed scale makes the future-deletion check exact.
7. **Career stage:** years in the league as years and years squared (clipped 0-25); age as the cubic standardized at 27, clipped 21-38. **Mileage:** log career passing and rushing involvements through this season, and a flag for careers that began before 1999. **Star:** a top-5 PPR season at his position up to now, entered by age band (under 26, 26-29, 30+).

**The next-season ladder** (`ladder`):
8. **The climb:** add-ons in the brief's order (years, age, mileage at QB-TE, stars at QB and RB); each kept only where its 90% interval from resampling players clears 0, the next tried on what was kept. Weighted least squares with a ridge of 0.01 on standardized inputs (the intercept unpenalised).
9. **Trees (rung 5):** `HistGradientBoostingRegressor` (200 iterations, learning rate 0.05, 15 leaves, 40 rows a leaf) on the shipped rung's inputs, once. They lose everywhere, so the linear rung ships.
10. **Still playing (rung 6):** the life table (position by years in the league, each cell shrunk by 2 rows toward the position's rate) as the baseline; then a logistic (C=1) on the plain inputs, climbed with years, age and mileage on log loss.
11. **Ranges (rung 7), the spike form:** `p_nonzero` the still-playing chance; `if_nonzero_mean` the forecast share over it (so `mean` is the ladder's forecast exactly); the if-playing range from earlier target seasons' survivors' residuals in 5 bins of the forecast; a **conformal scale** (`range_scale`, searched from 1.5 down to 0.1) that gives 80% coverage on the earlier seasons' rows. Without it the ranges covered 86-91%.
12. **The shuffled-stage null:** the shipped rung refit with years and age shuffled within the season, 19 copies; the real forecast must beat every copy.

**The rest of the career** (`career`):
13. **Two chains:** touch share for QB-TE (origins 2005 on, so 2010-2015's long windows are scored) and snap share for every position (origins 2015 on, the first with two snap seasons behind it).
14. **The chain's step:** each season his years and age go up by one, his forecast share if he plays becomes his history, and his mileage grows by his own average season.
15. **Simulated careers:** 200 draws a player; a player who leaves stays out (returns are counted in the outcomes, not simulated); the residual pool is in-sample survivors' residuals, scaled by his share.
16. **Snaps left** are counted on his side at the origin season's league median full-season team snaps, as the brief says (a count of league-average seasons).
17. **The life table ships where the chain doesn't beat it clearly** on 2016-2023 (kickers, punters and long snappers, for seasons and snaps left). Its count quantiles come from its own survival chances. Specialists' plain logistic has no career stage, so the chain gave them about 7 seasons left at every age; the life table falls with years in the league.
18. **Scored through 2024,** as the brief says. Seasons left are whole numbers, so coverage is reported two ways: the usual (ends inside) and with ends counted half.
19. **Still playing in the history:** the touch walk's logistic at QB-TE (fit from 2002, more seasons) and the snap walk's elsewhere.
20. **The earlier-seasons check (W14):** touch 2010-2015; snap 2015 only (snap counts begin 2013).

**The ideas** (`ideas`, `pcf.validation.pullback`):
21. **The pull-back null** is one shared function in `pcf.validation` (rule j): a walk-forward weighted least squares on earlier seasons forecasts the measure from his own levels; the label's effect is read on the measure (raw) and on what's left (beyond), each with a 90% interval from resampling players; the verdict is beyond the pull-back, the pull-back, or no effect.
22. **I157's rows:** QB-TE player-seasons at 29+ with 10+ opportunities; the target next season's centred efficiency, weighted by next season's opportunities; pooled over positions by the mean of their gains.
23. **I158's level includes his pulled efficiency this season,** so "beyond his play" means beyond his efficiency as well as his usage, years and age.
24. **I188's re-runs** read H117 and H119 by their own written rules, beyond method 1's level (pulled rate, age) and beyond his own last seasons. H80 needs skill-over-expected's tables and isn't run here.

**Checks and outputs** (`checks`, `history`, `downstream`):
25. **Leakage:** future deletion (tables cut after 2017 and 2021; every forecast for the cut season or earlier identical), test-label scrambling (outcomes from 2018 and 2022 on shuffled; earlier forecasts don't move), known-at (every row known before 1 March of the next season), the code scan with named exceptions (`data.py` reads its own cache of gateway rows; `history.py`, `downstream.py`, `career.py` and `checks.py` read aging's own saved walks, reports and source). All pass.
26. **Known at:** `as_of` is 1 March after the input season; `train_end` is the last `known_at` of the seasons the fit read.
27. **Four variants** under one MLflow attempt: `next_share`, `still_playing`, `career`, `position_stage`, each `outputs/aging/<variant>/<run_id>/history.parquet`.
28. **`next_share` keeps the spike contract:** `mean` = `p_nonzero` × `if_nonzero_mean` exactly (decision 0014).
29. **`position_stage`** is a description on every season to 2024: the life table and survivors' mean share by position and years in the league, with normal 80% ranges.
30. **Downstream:** next season's touch share (the `mean`, and beside it the still-playing chance) joined to the rest-of-season receiving and rushing boards by player and season, beside participation, on weeks 1-4 and on every week, against 19 copies shuffled within each week (`score_input(copies=19)`). It is made by the same function that writes the saved history (rule e).
31. **The 2025 vault stays closed** (the CEO: "Keep 2025 vault closed"). The brief asked for it once at the end; its odds and pass rules are in RESULTS.md, unscored.

## Calls after the CEO's answers (2026-11-28)

32. **Snaps left's scale** (the CEO's spot-check, `projects/aging/SPOT_CHECK.md`).
    - **Why:** his share is over his roster weeks, so a survivor's snaps are scaled by the part of a season survivors spend on a roster.
    - **The scale:** survivors' snaps over the chain's credit, per position, on seasons up to the origin (`career.roster_part`, 0.85-0.95). It applies to the chain's mean, its simulated ranges and the life table's snaps.
    - **Where it ships:** on the chain at **every position** (QB-DB), and on the life table only where it beats the unscaled forecast clearly (LS; K and P tie and stay unscaled). History column `scaled`.
    - **An exception to rule k, the CEO's** (2026-11-28: "Scale it at every position as a units fix."). Why: it is a units fix (a share over his roster weeks times a full season of team snaps), not a new input. It ties on squared error at 8 positions and clearly pays at QB, DB and LS, and it removes most of the bias where it ties. First shipped by rule k at QB, DB and LS only (run d3363d7f).
    - **To revert:** in `history.career`, `scaled = chained or (...)` back to the clear-gain test alone.
33. **I200, the still-playing chance recalibrated walk-forward** (`recal.py`). Three versions, each with its pass rule written before its run:
    - isotonic pooled over a kind's positions;
    - Platt per position;
    - isotonic only below 0.4.
    - **Result:** none pays without a position clearly worse, so the shipped chance stays. `next_share` and `still_playing` would take the recalibrated chance only where it shipped (`i200.json`). `checks.code_scan` names `recal.py`'s reads, and `downstream.py`'s read of `verdicts.json`.

## For the CEO's veto

Calls 1-31: no vetoes (2026-11-28). Call 32 is the CEO's own exception to rule k; call 33 shipped nothing. The ones that were most worth a look:
- **3** (dropping camp bodies): it changes which players count as "on a roster" in snap seasons;
- **11** (the conformal range scale): ranges are tuned to 80% on earlier seasons, not left as fitted;
- **16** (snaps left at the league's median team snaps): a fast team's starter is undercounted;
- **17** (the life table ships for specialists);
- **19** (which logistic serves still playing at each position).

## At the merge (2026-11-28)

Merged into main on the CEO's yes ("1; yes you may merge. Scale it at every position as a units fix."), after the snaps-left spot-check and the scale shipped at every chained position (call 32). Status: done. History run 4118d457.
