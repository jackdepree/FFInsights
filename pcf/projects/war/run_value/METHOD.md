# A run-only value for defenders: the choices, fixed before any result

Written 2026-12-25 by the WAR run-value session, before any fit or test. The binding rules are [`RUN_DEFENSE.md`](../../player-or-team/RUN_DEFENSE.md); this settles what they leave open. Anything changed after a result is listed at the bottom and labelled so.

## Data
- **Plays:** VOE's run plays (`pass == 0`) in `interim/voe/outcomes.parquet`, 2016-2024. **Lineups:** `interim/voe/on_field.parquet`, all 22 players. The 2025 season is never read.
- **Counted, not removed:** scrambles (a run with `qb_dropback`), QB sneaks (a quarterback's run, not a dropback, 2 yards or fewer to go, up the middle or no location) and kneels (nflverse calls them `qb_kneel`, so they should be 0). A sensitivity without scrambles is reported for I1239 only; it decides nothing.

## Expected success
- **Success** (the offense's view): 40% of the yards to go on first down, 50% on second, all of them on third and fourth.
- **Expected:** a small boosted-tree classifier (depth 3, 200 trees, rate 0.05, leaves of 200+) on down, yards to go and yard line, fit on run plays of seasons before the play's season, from 2016 on. **2016 is fit on itself** (no earlier season inside the limit). It is used only for 2016 values.
- **Success over expected** = success - expected. **EPA** = nflverse's EPA, as WAR uses it.

## The plus-minus
- `pcf.experts.war.ratings.plus_minus`, unchanged: one column per player and side, ridge, all 22 players on the play, the result signed so that higher is better for his side.
- **Centred** by season and position group (simple mean over players), as WAR does. Groups are VOE's on-field groups.
- **Defenders:** every DL, LB and DB. All three go into the sums.
- **Shrinkage and horizon, chosen from earlier seasons.** Grid: penalty 250, 500, 1000, 2000, 4000, 8000, 16000, 32000; horizon one season or three. For the value of season s: every pair (fit on the h seasons ending in t, predict season t+1's run plays) with t+1 <= s; the (penalty, horizon) with the least summed squared error on those plays. Players with no fit count as 0. A tie (three seasons with only one season of history) goes to one season.
  - **2016** has no earlier pair: one season, and the penalty that best predicts even weeks from odd and odd from even within 2016.
  - Success and EPA choose separately.
- **"The run value"** in every test is this chosen reader. Fixed one-season and three-season readers (at their own best penalty, same rule) are reported beside it and decide nothing.

## V1 (the thing to beat)
Runs-only tackles for loss, from `ideas_rebuild.py` (`values(tables(P1))["run_d"]`): group-relative, shrunk at 300 snaps.

## I1239, the run yardstick
- `pcf.experts.voe.rct` on run plays only: a defense's next-season run success allowed over expected (main) and EPA a run allowed (second), from last season's rate plus the lineup sum of last season's values, weighted by each player's share of the team's plays (the published test's weighting, for both sides of the comparison).
- **Decision:** the success run value against V1, on success allowed, 2019-2024: the 90% range (teams resampled) of the difference is above zero, and 2017-2018 does not sit wholly below zero.
- **Also reported:** the EPA value and EPA yardstick, both columns together, and each against last season's rate alone.
- **Planted:** the outcome given 0.2 of its sd per sd of the run-value sum; the test must find it.

## I1240, WAR's weekly gate
- Columns: `uv0`, `std`, `Pv` (published VOE), `Pg` (gate WAR); add `Pr`, the lineup sum of last season's run value, defense only (0 for offense). Walk-forward 2018-2024.
- **Decision:** squared error `Pr` removes, over both sides (the gate as run), 90% range above zero. **Also:** defense units only, and `Pr`'s partial r.
- **Second outcome:** the defense's run success over expected in that game (signed for the defense). Columns: last season's and season-to-date run success for the unit, `Pv`, `Pg`; add `Pr`. Defense units only.
- **Planted:** 0.1 sd (the war build's W37 size).
- **The VOE fix in the gate:** replace `Pv`'s run-defense points with runs-only points (V1 x the published points per unit), as `ideas_rebuild.py` does, rewritten here.

## The causal check
- **Front defenders:** DL and LB. **A regular's missed game:** `pcf.experts.war.sizing.absences` (60%+ of the snaps over the three games before, the war build's own threshold; none this game; week 4 on), and he is on that team's weekly roster that week (so a trade or cut isn't an absence).
- **Predicted loss:** his run value from last season x his share over those three games, against an average player (0). Players with no value last season are left out.
- **Outcome:** the defense's run success over expected that game, less its team-season mean. The slope of outcome on prediction is 1 if the value is right, 0 if it says nothing.
- **Placebo:** each real absence moved to a random game he did play, same team and season (1,000 draws). The result is the real slope less the placebo's mean; its range comes from resampling teams. The war build's placebo (the game before) is reported too.
- **Also:** the plain mean change when a regular is out, real less placebo, with no value used.

## Planted check (before any result)
Made-up success on the real 2023 lineups (and 2021-2023 for three seasons): each play a coin flip at its expected success.
- **One man:** 0.05 less offense success when he is on the field, nothing else planted. Ten high-snap linemen (most run snaps) and ten rotating ones (35% to 50% of their team's run plays), 10 draws each. Recovered = his value / 0.05; noise = the value's sd with nothing planted.
- **Everyone:** every defender gets a true effect (sd 0.02); the correlation of value with truth, for both kinds of lineman.
- **A pair:** the two linemen who share the most snaps: plant one, see how much the other gets.

## Team share, repeats, players
- **Team share:** `sizing.between_team` (share of the spread between teams, against shuffled teams), by season and group, players with 200+ run snaps. Also how often a lineman's closest partner is on the field with him.
- **Repeats:** next season's correlation, 200+ run snaps both seasons, by group, movers and stayers apart; V1 beside. The one-season value only counts as a repeat (three-season values overlap).
- **Reader and Bolton:** percentile within group among players with 200+ run snaps that season, beside their runs-only tackle-for-loss percentile. Top 10 DL and LB, 2024. A look; it picks nothing.

## Changes after results
No choice above was changed. One script was **added after** the I1239 and I1240 results, to explain them: `rv_diagnose.py` (how much the value's sum repeats last season's rate, the gain without 2019, and V1's partial r on next-game run success). It decides nothing.
