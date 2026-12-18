# Night batch D13 (Haiku's four): design calls, odds and pass rules

Written and committed **before any run** (2026-12-18, one of the eight D13 and N24 sessions; this one runs Haiku's dreams
I922, I923, I924, I927, from [`retro/dreams13/haiku.md`](../dreams13/haiku.md)). The odds and sizes below are Haiku's, written
2026-12-17 in the dream file; they stand and are what retro 14 scores by model. Readings added tonight carry their own
odds, marked "added" (Claude Sonnet 5.5's own gut call). Numbers used: findings F918-F924, ideas I977-I979.

Every script starts with `seal()` and filters to 2024 at the read; the 2025 vault stays closed. Copies: 19 of each (seed
20261218 + k). Intervals: 90%, resampling weeks or team-seasons as each test says. Discovery only; no package code, no MLflow.
**Each dream's test in `haiku.md` is used as written except where a line below says it can't be, why, and what replaces it.**

## The blind read's flaws, and what each fix is

| Idea | Blind read (retro 13) | Fix tonight |
|---|---|---|
| I922 | ~100 events; the plant sits on the input (time to throw), not on the 4-game miss it must explain | The plant goes on the **outcome**: a known slope on time to throw is added to the games 1-4 miss, and the test must give it back. |
| I923 | a long-term injured starter stays out the next week by definition | Count **new onsets only**: a starter listed Out whose previous game he was not listed Out. The same man's continuing absence is not an aftershock. |
| I924 | shuffling source labels within a dropback gives identical correlations, so it isn't a null | The null becomes a **same-team swap** (a rusher's source-A rate against a random same-team, same-position rusher's source-B rate), which keeps team and charter context and removes the player. Plus a planted disagreement. |
| I927 | the OLB role isn't about run stops | Kept as written; the term is tested beside the front's own forecast and by-season. Marked as a low-prior test. |

## I922: the new starter's own time to throw, beside the flat shift (games 1-4 after an in-season QB change)

- **Data:** N4's `events` (in-season starter change, game number since the change, `qb_change_1_4`) and the pinned `team-efficiency` offense forecast `off_next3_ridge` with its miss (`n4_common`). Time to throw per play from participation (2016+, through the `dline_play_build/ttt.parquet` read already built), joined to the passer in play-by-play. 2016-2024; the walk-forward shift and slope are fit on earlier seasons from 2016 and tested 2018-2024.
- **Term:** the new starter's own time to throw before the game (his dropbacks' mean up to the previous game, shrunk to the league mean with k = 150 dropbacks, minus the league mean; a QB with no history gets 0). A slope on it is fit walk-forward on the earlier seasons' flagged rows, added to the flat shift.
- **Pass rule (as written):** the term cuts the 4-game rows' squared error beside the flat shift by **at least 5%**, 90% interval above zero, beating the best of 19 copies; **W32 second outcome** (a replacement, see below) moves the same way.
- **Replacement for the second outcome:** no completion-rate forecast exists to score a gain against, so the second outcome is the **team's completion rate over expected** (play-by-play `cpoe`) in the same rows, regressed on the same term walk-forward: it must have the sign the EPA miss's slope implies (a longer throw clock and a lower EPA, a lower cpoe). Reported, with its interval.
- **Null:** 19 copies with the new starters' time-to-throw terms swapped across change events within the test season's pool.
- **W37 planted effect (replaced, as the plant must sit on the outcome):** add `-0.05 EPA a play per 1 sd of the term` to the flagged rows' misses (a fake effect of known size); the walk-forward slope must come back at 60% or more of it, and with nothing planted the gain must have its 90% interval spanning zero.
- **Odds (Haiku):** 25% it holds. Middle +2% of the shift's squared error, 80% range -1% to +5%.
- Added: the planted check passes (needed for a "no" to count), 80%. If it fails, I922 is reported "can't see it under this noise".

## I923: aftershocks, new onsets only

- **Data:** `availability/player_games.parquet` (every player-game 2013-2024: report status, snaps, team, position). **Replacement window:** the dream says 2009-2024; the built table starts 2013, so halves are **2013-2018 and 2019-2024**.
- **Starter:** by position group, the top players by that season's snaps (QB 1, RB 1, WR 3, TE 1, OL 5, DL 4, LB 3, DB 4) on the team. **Onset:** a starter whose report status is Out in a game and was not Out in his team's previous game. Unit: a team-group-game. Target: the count of onsets in the game (so the same man's continuing absence is never counted).
- **Baseline:** group mean onset rate (from earlier seasons) plus the team-group's own earlier-season rate, shrunk. **Cluster term:** `C = sum over k = 1..4 of (onsets k games ago) / k` (the dream's 1-over-time decay).
- **Pass rule (as written, with the window fixed):** the log-log slope of the excess onset rate on games since the injury (lags 1-6) has a 90% interval below zero (decay exponent above zero); the cluster term cuts the onset count's squared error by at least 2% beside the baseline (walk-forward fit); beats the best of 19 copies; same sign and positive in both halves.
- **Second outcome (W32):** the cluster term across the team's groups, against the team's next-game offense miss (`off_next3_ridge`), reported with its interval; not gating.
- **Null:** 19 copies with each team-group-season's onset timeline shuffled across its weeks.
- **W37 planted effect:** add 5% extra chance of an onset in the game after an onset; the lag-1 estimate must come back at 3% or more, and with none planted its interval must span zero.
- **Odds (Haiku):** 25%. Middle +2% of the starters-out count's squared error, 80% range -1% to +6%.
- Added: the cluster term's lag-1 bump is above zero in the raw counts, 40% (shared exposure, turf and a bad week alone would give it).

## I924: pressure repeats, a second source (the null fixed first)

- **Sources (replacement, and why):** the dream wants the pressure flag on the same dropbacks under two sources. Participation's flag belongs to the *play*, not to a rusher, so a per-rusher rate from it is only an on-off team rate; and participation's flag is the one F34 and F44 say changed in 2023. So source B is the **play-by-play's own charting of sacks and QB hits credited to a named rusher** per dropback on the field (NFL's game-stats charter), against source A, **PFR's pressures** per dropback on the field (F9's source). Dropbacks on the field come from participation's player list (an on-field count, not the pressure flag). Rusher-seasons with 150+ dropbacks on the field in both seasons, DL and OLB (OLB by PFR's listing), 2018-2024. Source B is rarer, so the raw correlation is attenuated; the **disattenuated** one (divided by the root of the two sources' repeats) is reported beside it.
- **Pass rule (as written):** F9 holds if the cross-source correlation (season, rusher) is **at least 0.6** and **each source repeats at 0.5 or more** season to season; if the correlation is under 0.6 F9's "skill" claim is marked unclear, the charter as the cause. Added: the correlation must also exceed the **same-team swap's** 90th-percentile floor by 0.1.
- **Null (fixed):** the same-team swap (19 copies), as above. The blind read's point stands against the original; it is not used.
- **W37 planted effect:** raise 20 rushers' source-A rate by 4 points of a dropback (a fake charter habit) in a copy; the cross-source residual (A minus its fit on B) must show those 20 at 3 points or more above the rest, and with nothing planted the 20 must sit within 1 point.
- **Odds (Haiku):** 30% it holds (r at least 0.6). Middle 0.65, 80% range 0.45 to 0.80. Added: B's own repeat reaches 0.5, 45%; the disattenuated r reaches 0.6, 55%.

## I927: rushing OLBs and the stuff rate, beside the front

- **Data:** `dline_play_build/runs.parquet` (rushes with a stuff flag, by defense) for the target; `features.parquet` for the front's inputs (the defense's stuff effect `d_st`, the offense's `o_st`, `prior_st`: F317's own inputs); PFR weekly defense (`pfr_week_def`: pressures and targets by player) for the role; positions from `def_player_games`. 2018-2024.
- **Term:** the snap-weighted mean **rush share** (pressures / (pressures + coverage targets), F18's rule, each OLB's earlier-games share, shrunk to the league with k = 10 events) of the OLBs the defense played in the previous game (what a Saturday depth read would give); standardized within the season. **Replacement for "F317's forecast":** F317's forecast itself isn't saved with a stuff target, so the baseline is its inputs refit: a walk-forward least squares of the game's stuff rate on `d_st`, `o_st`, `prior_st` (the front-only forecast), then the term added.
- **Pass rule (as written):** the term cuts the stuff-rate error by **at least 2%** of the front-only forecast's squared error, 90% interval above zero, beats the best of 19 copies. W32 second outcome: the same term on the defense's rush yards allowed per carry over expected (`runs.parquet`'s carriers), sign reported.
- **Null:** 19 copies with the OLB rush shares shuffled across defenses within season.
- **W37 planted effect (replaced: "+20 points on one fake defense" can't give a size):** add `-0.02 of a stuff rate per sd of the term` to the target for all rows (a fake effect); the walk-forward gain must give back at least half of it (slope 50%+), and with nothing planted the gain's interval spans zero.
- **Odds (Haiku):** 25% it holds. Middle +1.0% of the forecast's squared error, 80% range -0.3% to +2.5%. Added: it reaches the 2% bar, 8% (the middle is half of it).

## Verdict rules (all four)

- **Graduate** if the pass rule holds and the planted check passes; **graduated, flagged small** if a gain is under its bar but the interval is above zero and 5+ of the test seasons are the right sign; **kill** if the interval spans zero and the planted check passes; **can't test** if the planted check fails.
- Per-season gains are saved beside each output (`_seasons.csv`, W13). Earlier-seasons check (W14) where the window allows.
- Tally for retro 14's by-model scoring: n run, n paid (a graduate counts as paid, flagged small counts as paid and says so).
