# VOE run defense: the choices settled before any result

Written 2026-12-25 by the VOE run-defense session, after reading the code and counting plays and credits, and **before any version was scored**. The binding rules are [`RUN_DEFENSE.md`](../../player-or-team/RUN_DEFENSE.md). Anything changed after a result is marked "after results".

## What was counted before writing this
- Runs (`play_type == "run"`, the same as `pass == 0`), 2016-2024: 122,448. Of them 7,729 are scrambles and 3 are kneels. QB sneaks aren't flagged: 19 descriptions say "sneak", and 2,175 are non-scramble QB runs with 1 yard or less to go.
- Credit from the wrong play type: run defense 51.9% (the bug), pass rush 0%, coverage 0%. So **only run defense is changed**.
- Plays with no defensive on-field rows: 0.003%. Credit there has no chance behind it; ignored.

## The fix
- `values.run_d_credit(p)`: tackles for loss on run plays only. `job_tables` uses it by default. `run_d_all_plays=True` reproduces the published V0 and nothing else.
- `run.py`'s I461 block uses the same function.

## Shared definitions
- **Data:** `interim/voe/outcomes.parquet` and `on_field.parquet` as VOE built them; 2016-2024.
- **Values** are events (or points) over the position group's rate per run snap, `x / (n + 300)`, not pooled, as VOE's defense is published. The unit is the player-season.
- **Success** on a run: yards gained at least 40% of the distance on first down, 50% on second, all of it on third and fourth. Fumbles don't change it.
- **Expected success:** the success rate of runs in the same down, distance band (1, 2-3, 4-6, 7-9, 10, 11+) and field band (20-yard bands of `yardline_100`), from **all earlier seasons** (2010 on, `plays.parquet`).
- **Prices** (points per event): least squares of the play's EPA on the event, run plays of the six seasons before (`plays.parquet`, 2010 on). Points saved = minus the slope.

## The versions
- **V0:** `run_d_all_plays=True`. **V1:** the fix.
- **V2:** one credit per player per run: a tackle for loss, or else a **stop** (any tackle credit, solo, tackle-with-assist or assist, on a run that failed). The two are priced together (one regression on both indicators). `tackle_with_assist` isn't in VOE's cache, so it is read from raw play-by-play.
- **V3:**
  - Defensive backs: V2's value (stops counted and priced).
  - Linemen and linebackers: `a x V1 + b x pass-rush value`. `a` and `b` are least squares on the player's next-season run-only tackle-for-loss rate over his group, front players pooled, 300+ run snaps in both seasons. Season s uses pairs whose later season is s or earlier. 2016 has no pair, so it is V1 (`a=1, b=0`).
  - V1's part is in events per run snap for front players and V2's in points for defensive backs. V1 is turned into points with that season's tackle-for-loss price, so the column has one unit.
- **V4:** V2 + presence x price. Presence = (success over expected on his team's runs **without** him) minus (**with** him), same team and season, two or more teams weighted by his snaps with each. Shrunk by `n_eff / (n_eff + k)`, `n_eff = on x off / (on + off)`; no off snaps means 0. `k = sigma² / tau²` by method of moments on earlier seasons (sigma² = variance of success over expected; tau² = variance of raw differences minus mean noise, players with 100+ on and off); 2016 uses 300; if tau² is 0 or less, presence is 0. Price = EPA slope on failure, from earlier seasons. No fitted weight between the two parts.

## The tests
- **Published test** (decision 1, V3 against V0): `rct.gain`, defense, columns `rush` and `run_d`, rate = EPA over expected on all plays. 2019-2024, and 2017-2018 as published (`others=True`).
- **Run yardstick** (decision 2, V4 against V1; also V2 and V3): the same function and roster weights, but the team rate and last season's rate are **run plays only**, success over expected, signed for the defense, and the **only column is `run_d`**. EPA over expected on runs is second.
- **Reversal:** the 2017-2018 range of the difference sits below zero (charter, W14). The point sign is reported too.
- **Proposal:** V1 unless V2, V3 or V4 beats V1 on the main run yardstick with its range above zero and no reversal. If several, the simplest whose difference from the best has a range including zero. Simplest first: V2, V4, V3 (V3 has fitted weights and a second job).
- **Sensitivities, never decisive:** run yardstick with columns `rush` and `run_d`; roster shares of run plays instead of all plays; V2 without tackle-with-assist; V3 as separate team columns (`rush`, `run_d` = V1, stops for DBs, rush value of the front).

## Planted effects (before reading a null)
- **In the plays** (tests V4 and the run yardstick): 20% of linemen and linebackers, drawn once per player, turn each run they are on the field for from success to failure with probability 0.05 each (0.10 as a second size). Tackle credits are untouched, so only presence can see it. Expected: V4 minus V1 goes up, planted players' presence sits higher than others'. With nothing planted the planting code must leave results unchanged.
- **In the team result** (tests the published test): add to each team-season's target a multiple of V3's roster sum not explained by V0's, sized at 2% of the target's variance, and check V3 minus V0 finds it.
- **Twin:** shuffled values within season and position group must gain about nothing.

## Also reported
- Repeats next season (all, stayers, movers), same-season link with pass-rush value, each by position group, at 300+ run snaps (pass rush 300+), on the shrunk values. V0 and V1 also on raw rates, to match `IDEAS_REVIEW.md`.
- Reader and Bolton: percentile within position group among players with 200+ run snaps that season. Top 10 linemen and linebackers, 2024, 200+ run snaps. A look only.
