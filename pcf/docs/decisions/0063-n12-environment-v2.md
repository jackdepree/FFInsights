# 0063: night batch N12 (environment v2), its technical calls

**Date:** 2026-11-29 · **Decided by:** Claude (technical calls, listed for the CEO's veto at merge), inside the batch's home ([`projects/NIGHT_BATCHES.md`](../../projects/NIGHT_BATCHES.md), N12; the CEO, 2026-11-29: "start both. 2; yes next batch during the night, continue usage after 5am if needed") · **Project:** `environment` (discovery: nothing ships). Report: [`projects/retro/batches/N12.md`](../../projects/retro/batches/N12.md).

## Shared

1. **Scripts, not package code.** Every idea is a discovery script in `projects/retro/batches/n12_*.py`, reading environment's frames and walks through its own package (`pcf.experts.environment`), the yardstick's saved boards and pace's saved walk-forward histories. `n12_common.py` builds the play-mix rows the way `run.mix` does, so every script starts from the shipped rows. Nothing in any package changed; a graduate is built by the build that takes it.
2. **Seasons.** Environment's walks: test 2016-2024, the earlier-seasons check (W14) 2008-2015, as the build scored them. The yardstick's boards: 2019-2024, with 2018 as their earlier season (the boards' steps start in 2016; the taxes' walk starts its test in 2016). Pace's history starts in 2016, so a slope fit on its earlier seasons scores 2017-2024, and pace has no earlier window. The vault (2025) is never read: every walk stops at 2024.
3. **Copies.** I212: the two flags moved together to another game of the same month and roof (environment's `shuffle_conditions`). I214 and I215 on the boards: `score_input`'s copies (the inputs shuffled together within each week). I214 beside pace: environment's 19 game copies (`game_copies`, the build's null), with the taxes refit and the slope rewalked on each. I213 and I228 have none: a season term and a recount aren't weather, so the shuffled-weather null doesn't test them.
4. **Intervals.** Weeks resampled, 1,000 draws (environment's `gain`; the yardstick's own `gain` on the boards).

## The ideas

5. **I212's flags** (fixed before the run): wet = outdoors and 0.02+ inches an hour in the game's window; snow = outdoors and any snow. Both beside the linear rung's own precipitation in inches, so the test is whether the yes-or-no adds to the amount.
6. **I213's forms:** the trend, (season − 2012) / 10, is primary (the row's first); the 5-season window is second. It graduates for runs only, the row's target: dropbacks' baseline with the trend ties (−0.35%) and pass rate over expected's is worse (−0.38%), so no other outcome takes it. Environment's shipped runs baseline is unchanged here; the next environment build takes the term.
7. **I228's looks:** look 1 (by weather bucket and season) changes no forecast, so it can explain the tie but can't fix it. Look 3's scrambles are the team's scramble rate times its dropbacks (play-by-play has no scramble count on the team-game table), and each recount gets its own previous-8 means (environment's `prior_means`). No look met the fix rule, so I228 is killed with "no cause found".
8. **Dropbacks' weather rung stays shipped:** its earlier window is a tie (−0.01%, −0.42 to +0.42), not a reversal, and W14 as amended blocks reversals only. The CEO had kept it shipped until this ran; a question in the report asks the CEO to confirm.
9. **I214's parts are two pieces of one fit** (`walk(..., tax_cols=part)` on the linear rung with all 11 conditions), not two separate fits, so the parts' taxes add up to the whole exactly and only their gains can overlap. The team-board half reruns environment's build's split (disclosed: seen before the row's odds were written); only 2018 is new there.
10. **I214 beside pace:** pace's forecast plus a slope times the tax, the slope fit with no intercept on the earlier seasons of pace's history. The slope fixed at 1 (the tax as it is) is reported beside it. "Adds nothing" is scored on the slope form.
11. **I215's join:** each player row takes its team's four taxes (the whole tax, all 11 conditions) by game and team, 0 where missing (every row had one). Scored beside participation (the boards' usual company) and against the crude forecast alone.
12. **The era check (`n12_forecast_era.py`) was written after I214's and I215's results** (disclosed in its header). It splits the graduates' gains into 2019-2021 (observed weather) and 2022-2024 (the archived forecast). It sizes the flags and changes no verdict: a gain carried by some seasons stays graduated, flagged small (the CEO, 2026-11-28).
13. **New ideas' homes:** I255 (pace takes the whole tax at a fitted slope) goes to `game-simulator`'s build, the registry's first model that reads both pace and environment (`depends_on`). I256 (the player-board tax on forecast seasons only) goes to N11, After 2026, since it needs forecast-weather seasons no test has seen.
14. **Graduates' home:** I213, I214 and I215 graduate into findings (F195, F198, F199). They have no build yet: environment has no next version in the registry. Where they are built joins N2's first question (the report says so).
15. **`shuffle_conditions`' copies aren't repeatable** (its `group_by` has no `maintain_order`, so the groups' order, and so the copies, change between runs with one seed). Found on I212's confirming rerun (best copy +0.27%, then +0.13%; the gain identical). Not fixed here: it is package code. The saved outputs are each script's first run. A follow-up for the next environment build.

## The CEO's answers (2026-11-30)

The CEO: "no vetoes." Calls 1-15 stand, and call 15's bug stays a follow-up for the next environment build. The graduates' home: "I think n2 and n12 can go into player opportunity." The merge: "Yes merge batches now too, thank you!" Weather inputs on forecast seasons only: "yes."

16. **The forecast-seasons rule, from now on.**
    - A weather input is any input built from environment's weather conditions: wind, cold or precipitation, or a tax whose fit includes them.
    - It is reported on 2019-2021 (observed weather) and 2022 on (the archived forecast) beside the pooled gain.
    - It graduates only if it clears on 2022 on.
    - A schedule-only input (dome, turf, rest, altitude, prime time) is not a weather input.
17. **Tonight's graduates under the rule.** They ran before it, so their verdicts stand as written.
    - I213 is a season term, not weather.
    - I214's weather part clears on 2022-2024 (+1.48%, +0.52 to +2.48).
    - I215 ties on 2022-2024, so `player-opportunity`'s build applies the rule before shipping it: it ships only if 2022 on clears.
18. **I253** (the CEO's read on dome, rest and prime time) is homed with I214 in `player-opportunity`'s build.
