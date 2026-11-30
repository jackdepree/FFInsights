# 0062: night batch N2 (stabilization v2), its technical calls

**Date:** 2026-11-29 · **Decided by:** Claude (technical calls, listed for the CEO's veto at merge), inside the batch's home ([`projects/NIGHT_BATCHES.md`](../../projects/NIGHT_BATCHES.md), N2; the CEO, 2026-11-29: "start both. 2; yes next batch during the night, continue usage after 5am if needed") · **Project:** `stabilization` (discovery: nothing ships). Report: [`projects/retro/batches/N2.md`](../../projects/retro/batches/N2.md).

## Shared

1. **Scripts, not package code.** Every idea is a discovery script in `projects/retro/batches/n2_*.py`, reading stabilization's, skill-over-expected's and aging's cached inputs and saved histories through their own package code. Nothing in `pcf.validation.stabilize` or any expert changed. A graduate is built by the build that takes it.
2. **Seasons.** Each idea is scored on its row's window: stabilization's test targets 2018-2024 (I183, I186, I189), the row's 2016-2024 (I203), aging's 2016-2024 (I229). The earlier-seasons check (W14) is every earlier target the walk already forecasts: 2010-2017 (I186), 2008-2017 (I183), 2010-2015 (I203's play-by-play rates, I229). I189 and I173 have none: the role table and skill-over-expected's traits start in 2016 (2018 for PFR's). The vault (2025) is never read: every walk stops at 2024.
3. **Copies.** Each idea that can graduate is checked against 19 shuffled copies of its own new input (moved within season, and position or week where it applies), the same bar stabilization's build used. I229 has no copies: it asks why a tie happened, and aging's shuffled-stage null already passed.
4. **No new leakage checks.** Every input is a walk-forward history or is built from rows before the forecast: earlier weeks' league rate (I183), seasons before the input season's k, aging's saved history (known 1 March, before stabilization's 1 September). The checks run when a graduate is built into the package.

## The ideas

5. **I186:** the trend is stabilization's own (`nextseason.features`: the side's M1 change over its last two seasons). The pull plus the trend is one walk-forward weighted fit on [M1, trend], no intercept, against the second pull alone.
6. **I189's roles** (fixed before the run): offense slot (slot receiver), outside (outside receiver, deep threat), receiving back (passing-down back), early-down back, in-line (inline and blocking tight ends); defense the five fine roles. The row's "coarse role" mixes the coarse and fine labels, and the coarse defense has only front and coverage, so the fine roles were used there. Centring stays by position (the pull target), only k is fit by role, on seasons 2016 to the input season; a role with under 60 rows, or a player with no role row, keeps the position's k. Compared with I185's k per position (fit on every season); the position's k fit on 2016 on is a side look.
7. **I189's k for YAC over expected's early-down backs** came out near infinite (the true spread fit at about 0, so M1 is 0 for them). It was left as fitted; the rate ties either way (−0.67%).
8. **I183's league rate** is the season's earlier weeks (last season's whole rate in week 1), so neither the target's centring nor the defense part reads a later game. Week-1 games, where the defense part is 0 and both forecasts are equal, are left out of the score. The opponent's usual is stabilization's `opponent_usual` rebuilt walk-forward (its k fit on seasons before); both forecasts get fitted slopes so the base isn't handicapped.
9. **I173's team-owned set:** skill-over-expected's three team labels (ILB pressures, ILB rush share, QB time to throw) plus the line's two OL traits (R5). Pooling across units: each trait-group's M1 and target are divided by its M1's spread over earlier pairs and its weights scaled to a mean of 1. The copies fit the slope on the same number of random earlier players per trait-group and season.
10. **I173's edge-pressure part** isn't run: it needs 2025-2026's scored seasons. It goes back with a new home, N11 ("After 2026"), and the row stays open for it.
11. **I203's inputs:** aging's `touch_share_next_season` and `snap_share_next_season` (`mean`), each centred by the input season's position mean and 0 where aging has no row, added to the ridge with the trend (rung 4) built by the same loop as `nextseason.rungs`. "Usage rates" = stabilization's 7 rates of kind usage.
12. **I229's rotation measure:** the row's two-TE rate needs personnel, which free data has only from 2016, so it can't explain a pre-2016 difference. In its place, on both windows: one less the top player's share of his team's position touches in the input season. Its QB result became a new idea (I250), homed with `player-opportunity`'s build, not built into aging here: changing aging's shipped rung is the CEO's call (a question in the report).
13. **I229's verdict:** TE's earlier window is a tie, and W14 as amended reports ties without blocking, so the rung stays shipped. QB's rung stays shipped too until the CEO decides on I250.
14. **Graduates' home:** I183, I189 and I203 graduate into findings (F190-F192). They have no build yet: stabilization has no next version in the registry (a question in the report).

## The CEO's answers (2026-11-30)

The CEO: "no vetoes." Calls 1-14 stand. The graduates' home: "I think n2 and n12 can go into player opportunity." The football read (word for word in [N2.md](../../projects/retro/batches/N2.md)) becomes ideas I251-I253. The merge: "Yes merge batches now too, thank you!"

15. **`player-opportunity`'s `depends_on` gains stabilization, aging and environment.** Its build now takes N2's graduates (I183, I189, I203) and N12's (I213, I214, I215). It reads those experts' saved histories (rule e), so the registry says so.
16. **The CEO's read becomes three ideas, not hunches.** The build chat relayed that these are claims.
    - **I251:** split by whether the head coach stayed. Free data names head coaches only, not coordinators (`DATA_SOURCES.md`, schedules), and no new sources are allowed. A coordinator change under a staying head coach therefore hides among the stayers. The idea's row says so. Home: night batch N7 (the coach table).
    - **I252:** homed with I183's build.
    - **I253:** homed with I214's build.
