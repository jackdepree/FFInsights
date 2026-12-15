# Night batch D12 (retro 12's dreams: I784-I791): pass rules, written before any run (2026-12-15)

The odds and sizes are the ones in `IDEAS.md` (written at retro 12) and are not changed. Pass rules below restate each row's rule and fix the details the row leaves open. Nothing was run first. Looked at before writing (no result read): the idea rows, coaching-choices' code (`situation.py`, `card.py`, `data.py`), the card's and history's column names, the participation and FTN columns in the play view, `personnel.offense_group`, draft-slot's history columns and data frames, the officials file's columns and its known-at rule (`known_at.officials`: kickoff minus 2 days).

**Common to every idea.** Every script starts with `seal()`, reads 2024-and-earlier only, fits on earlier seasons only (W27), saves per-season gains or reads beside the pooled number (`d12_iNNN_seasons.csv`, W13), and breaks ties to the simpler side (a tie is a 90% interval that includes zero). Signal-free copies: 19 of them, and the idea has to beat all 19 (observed beyond the best copy). **A planted-effect check (W37)** runs first for each new null: the copy machinery is run on the real data with a known fake effect planted, and it must find it at about its size (and nothing when none is planted). Shared code is `d12_common.py`, which reuses `pcf.experts.coaching_choices` (`data`, `situation`, `card`), `pcf.data.clean.personnel`, `d10_common` helpers and N17's `Out`. Fits that have no seed (least squares, the situation model's fixed `random_state`) need no five-seed interval; resamples use fixed seeds.

## I784: readability of the whole game plan  (odds 50%; r +0.35, 80% +0.10 to +0.55)

- **Unit:** team and head coach (the card's `unit`), each season with 200+ calls (100+ for play action, which is read on passes only).
- **Four call types:** (1) personnel: 11 personnel (one back, one tight end) against any other, participation 2016 on; (2) formation: shotgun or pistol against under center, 2016 on; (3) motion before the snap, FTN 2022 on; (4) play action on pass plays, FTN 2022 on. Calls are the downs 1-3 pass-or-run snaps of coaching-choices.
- **Surprise:** `situation.profile`'s surprise, from a situation model fit on the up-to-4 earlier seasons (at least 3; for the FTN types at least 1, since FTN starts in 2022; this leaves one season pair, 2023 to 2024, for them), the same eight situation columns as the card.
- **Pass (per type):** the season-to-season r of the unit's surprise (league-season level removed) has a 90% interval above 0 (pairs resampled) and is above the best of 19 signal-free copies (calls redrawn from the model with each unit-season keeping its own average). **Pass (the idea):** 2 or more of the 4 types pass.
- **Reported beside:** the odd-even-weeks r; "follows him": pairs where the head coach changed teams (surprise by coach, the new team's situation model), with their r and count.
- **Second outcome:** not a team or game forecast; none.

## I785: the game's swing is set before kickoff  (odds 65%; r +0.30, 80% +0.15 to +0.45)

- **Games:** 2006-2024 regular season. **Target:** the game's summed `play.leverage` spread of win chance (`stakes`, from the cached season fits, all snaps with a value). **Inputs:** the absolute closing spread and the closing total (`spread_line`, `total_line`).
- **Fit** 2006-2018 by least squares, **held out** 2019-2024.
- **Pass:** held-out r above 0 with a 90% interval above 0 (games resampled) and above the best of 19 copies (the spread and total moved together to other games within the season).
- **Second outcome (a reading below the game):** the game's mean stakes a snap on the same inputs, so "more snaps" and "closer snaps" separate. **Reported beside:** the total alone and the spread alone (the simpler models; a tie goes to the total alone).

## I786: the coach's pass lean beside the rookie prior  (odds 30%; +1%, 80% -0.5% to +3%)

- **Rows:** rookie WR and TE, classes 2014-2024, career year 1, drafted by a team whose head coach of the class season has a forecast row in coaching-choices' `history.parquet` (`key_kind` hc, measure `proe`, built from his earlier seasons only; a coach with no earlier season carries the league's value, which is a zero lean).
- **Target:** the rookie's offensive snap share that season (draft-slot's `usage_of`). **Base:** draft-slot's `draft_slot_usage` mean (its own walk-forward). **New:** plus the head coach's pass lean and the lean times tight end (the two groups may differ in sign). Fit on earlier classes, tested on classes 2021-2024.
- **Pass:** squared error falls with a 90% interval above 0 (players resampled) and the gain is above the best of 19 copies (cards shuffled within class).
- **Reported:** per-class gains; the lean alone.

## I787: a coach's repertoire narrows with tenure  (odds 35%; -1.5 thousandths a year, 80% -4 to +1)

- **Rows:** head coaches (team and coach units) 2006-2024 whose first season on the team is 2000 or later, so tenure is observed from year 1; the card's `readability` measure, with the season's league mean removed.
- **Slope:** within a unit, readability on tenure year (a unit fixed effect and the season mean removed), a plain least-squares slope. **Pass:** the slope is below 0 with a 90% interval below 0 (units resampled) and it is more negative than the best of 19 signal-free copies' slopes (the same table built from redrawn calls).
- **Reported:** a first-three-years against later-years contrast; the survivorship caveat (coaches who last are kept) is named.

## I788: F721 attacked, pass lean is partly the QB's  (odds 30% it breaks; kept share 70%, 80% 40% to 95%)

- **Pairs:** the same head coach and team in two consecutive seasons (the card's units), each with 200+ pass-or-run calls; the main starter is the QB with the most dropbacks. A pair is **same-QB** when the main starter is the same, **new-QB** otherwise.
- **Repeat:** r of pass rate over expected (league-season level removed) between the two seasons, within each kind.
- **It breaks if** the new-QB r is below the same-QB r with a 90% interval on the difference (pairs resampled) that excludes 0 **and** the new-QB r keeps under half of the same-QB r. The kept share is reported. **Second outcome:** the same split for readability (the team's surprise), and a signal-free copy check of the pass-lean gap (copies keep each unit's average).

## I789: unreadable coaches win the close ones  (odds 8%; +1 point of win rate per sd, 80% -2 to +4)

- **Games:** one-score regular-season games 2006-2024 (final margin 8 or less, no ties). **Card input:** each head coach's forecast of `readability` from coaching-choices' `history.parquet` (hc keyed, earlier seasons only), as home minus away.
- **Base:** home win on the closing spread (a logistic fit, walk-forward by season). **New:** plus the card difference. Held out 2019-2024.
- **Pass:** log loss falls with a 90% interval above 0 (games resampled) and the gain is above the best of 19 copies (card differences shuffled within season).
- **Second outcome:** the same on all games' margin (squared error), so "one-score only" is not the whole story.

## I790: referee crews and passing yards (pitch F's go test)  (odds 25%; +0.3%, 80% -0.2% to +1.0%)

- **Known-at:** `load_officials` is known at kickoff minus 2 days (`known_at.officials`), so a game's crew is known pregame, and only games before the current (season, week) feed a crew's rate. The crew is the **referee** (the crew chief; the rest of the crew rotates less than the referee).
- **Crew rate:** for each past game, defensive pass interference plus defensive holding flags, minus the league's average for the same season; averaged over the referee's earlier games. A game counts if the referee has 16+ earlier games.
- **Games:** 2016-2024. **Target:** the game's total passing yards (both teams). **Base:** least squares on the closing total. **New:** plus the crew's rate. **Fit 2016-2020, held out 2021-2024.**
- **Pass:** squared error falls with a 90% interval above 0 (games resampled) and above the best of 19 copies (crew rates shuffled across games within season). **Second outcome (W32):** the crew's own count, the game's total penalties on the same rate, as a gain over the league's mean.
- **Verdict form for pitch F:** the go test passes only if the pass rule passes. If the crew's rate repeats (r, crew-season to crew-season) but doesn't move yards, that is recorded as "real, doesn't pay".

## I791: a re-hired head coach's old card as a day-one prior  (odds 50%; +0.15%, 80% -0.05% to +0.4%)

- **Coaches:** a head coach with a head-coach season on a different team within the 4 seasons before, 2006-2024 (the first season of a re-hired stint). **Rows:** his first 4 games' pass-or-run calls.
- **Model A (the old card):** the league situation model's logit plus an intercept that makes his last head-coach season's pass rate right (the card's average). **Model B (the team's past):** the same plus the team's last season's intercept. The card's slopes ("the bend", F723: +0.08% of log loss) are left out: a documented simplification, since the bend adds almost nothing and the intercept is the card's main trait.
- **Pass:** the gain of A over B in log loss has a 90% interval above 0 (games resampled). **Reported:** the average of the two, the gain on 2006-2015 against 2016-2024 (the earlier-seasons check), and n.

## Odds and sizes (copied from the rows, for the retro)

| # | Odds | Size |
|---|---|---|
| I784 | 50% | r +0.35 (80% +0.10 to +0.55) |
| I785 | 65% | r +0.30 (80% +0.15 to +0.45) |
| I786 | 30% | +1% (80% -0.5% to +3%) |
| I787 | 35% | -1.5 thousandths a year (80% -4 to +1) |
| I788 | 30% it breaks | kept share 70% (80% 40% to 95%) |
| I789 | 8% | +1 point of win rate per sd (80% -2 to +4) |
| I790 | 25% | +0.3% (80% -0.2% to +1.0%) |
| I791 | 50% | +0.15% (80% -0.05% to +0.4%) |
