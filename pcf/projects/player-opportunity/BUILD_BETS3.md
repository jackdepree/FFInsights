# Round three, "the team adds up": bets and pass rules, written before any run

Written 2026-12-23, before any code of this round ran. Odds are copied from the brief ([BRIEF_round3.md](BRIEF_round3.md)) and the I1090 and I1091 rows of `IDEAS.md`; they are not rewritten.

## The bets

| Bet | Claude's odds (copied) | Source |
|---|---|---|
| R3-1 The new rung ships | **90%** | brief |
| R3-2 Better on 2026's games | **80%**, middle +2.2% (80% +0.3% to +4%) | brief |
| R3-3 Fantasy points better (I1090) | **80%**, middle +1% of squared error (80% 0% to +2%) | I1090 row (2026-12-22, after 2019-2024: +4.0%, +4.2%, then +2.56% read once) |
| R3-4 Room rank adds beside the two columns (I1091) | **50%**, middle +0.3% (80% -0.1% to +0.7%) | I1091 row (2026-12-22, after 2019-2024, beside I1090: +0.33% and +0.13%, both ties, then +0.53%, 0.13 to 0.93) |
| R3-5 Ranges meet the coverage bands | 75% | **not in the brief**: mine, written now |

## Pass rules

**The brief's table, copied:**

| | Pass |
|---|---|
| **Ships** | Targets and carries together, squared error against the shipped forecast in the expert's own walk, 2019-2024: 98% interval above zero, and no reversal in any season (W14). **2019-2024 has been used to choose these columns, so this confirms the package matches the pilot; it isn't new evidence** |
| **Fresh evidence** | The same comparison on 2026's games to date, read once at the end; reported whatever it says. The 2025 vault only by `docs/VALIDATION.md`'s rules |
| **Fantasy points (I1090)** | PPR points from the new volume against points from the shipped volume, with the same points per target and per carry for both; backs, receivers and tight ends apart |
| **Room rank (I1091)** | Added beside the two columns: interval above zero, or it's left out (a tie goes to the simpler) |
| **Calibration** | q10-q90 covers 75-85% overall and 70-90% by position (`docs/VALIDATION.md` §7) |

**The simpler side in every tie:** the shipped forecast, then the plain team pie (I1079), then the two columns.

**The I1090 row's test, copied:** "In `player-opportunity`'s own walk, fit from 2017: squared error of targets and carries against the shipped forecast, and, below it, **fantasy points for backs, receivers and tight ends**; interval above 0. Beside: the plain pie (I1079)". **The I1091 row's test, copied:** "Beside I1090 in the same build, both targets together, interval above 0; targets alone reported".

## How each rule is computed (fixed now)

- **Shipped forecast:** rung 2's Saturday form, fit from 2016, as saved (version 2). **The new rung:** per position and target, a least-squares line on the rung-1 product with the Saturday team volume (`raw`), `nohist` and one pie column (carries: the carry pie; targets: the position-mix pie), fit on games played 2017 to the season before. The pies are built from the shipped forecast of each game (walk-forward) and participation's chance of a snap (0.5 where it has none, as the pilot had it). The shipped column itself is not an input.
- **Plain team pie (I1079):** the same rung with the plain pie's two columns (each player's shipped forecast over the team-game's sum of forecast x chance of a snap, x the team's forecast). Its carries column is the same expression as the carry pie, so from 2017 the two differ only on targets.
- **Scores:** squared error of opportunities (targets plus carries, the pilot's "both"), on games played 2019-2024, given he plays. Gain = share of the other side's squared error removed. 98% interval from 2,000 resamples of whole weeks. 90% also reported.
- **Ship:** (1) the two columns against the shipped forecast: 98% lower end above 0 and no season whose 98% interval is wholly below 0 (every season's point gain is reported too); (2) against the plain pie: 98% lower end above 0, else the plain pie is what ships if it passes (1). 2018 (trained on 2017 alone) is reported as the earlier season. 19 shuffled copies (the pie columns moved within week and position) are reported.
- **Room rank:** the pilot's four columns (`final_2_rank_and_slack.py`: targets, first and second in the position room by last-8 target share x participation's chance active; carries, first and second back in the team by last-8 carry share, without the chance, as the pilot had it), without its slack column (nothing beside the carry pie, -0.01%). Beside the two columns: 98% lower end above 0, opportunities.
- **Fantasy points:** PPR from volume = targets x (receiving points a target) + carries x (rushing points a carry), each rate the position's mean over games played from 2016 to the season before (receptions + 0.1 x yards + 6 x touchdowns; rushing 0.1 x yards + 6 x touchdowns; no fumbles or two-point tries). Truth: the same points the player scored. Squared error, games played, 2019-2024, new volume against shipped; backs, receivers and tight ends apart and all together. The bet (R3-3) is read on all three together, 98% interval above 0.
- **Coverage:** q10-q90 by the randomized PIT (exact for counts; counting both ends is reported beside), targets, carries and opportunities, given he plays on games played and unconditional on every rostered row, 2019-2024. Overall 75-85%, RB, WR and TE 70-90%.
- **Gains per season** are saved for every tested input (W13).

## The 2026 read (exact rule, written before it runs)

1. **Run last,** after all code and the rest of the report are committed. One script, run once: it writes `build3/read2026.txt` and refuses to run if that file exists. It is tried beforehand on 2024 only.
2. **Games:** every 2026 regular-season game whose plays are in the data when it runs (expected: weeks 1-15).
3. **Forecasts:** each game at its own Saturday-run moment (Thursday noon for Thursday and Friday games), as the live adapter makes them, data cut by the known-at rules. Participation's snap forecast is a replay's for every game: the saved replay `20261207T220920Z_weeks1-13` for weeks 1-13, and a fresh local replay (never pushed) for later weeks. The shipped rung and the new rung are fit on 2017-2024 (2016-2024 for the shipped one); 2025 is read only as past games, as the live run does, and is never scored.
4. **Rows:** rostered RB, WR and TE who took an offensive snap. Forecasts given he plays.
5. **What is compared:** the two columns against the shipped forecast, whatever the ship test said; the plain pie beside them.
6. **Scores:** squared error of opportunities; 98% and 90% intervals from 2,000 resamples of weeks; targets, carries, each position, each week; fantasy points as above, with rates from 2016-2024.
7. **Reported whatever it says.** It changes nothing in what ships. R3-2 counts as held if the point gain on opportunities is above 0; the interval is stated beside it.

The 2025 vault stays closed. Rest of season and next season are out of scope.

## Addendum, 2026-12-23, written before 2026 was read

The tests above are done on 2019-2024; nothing below changes a rule or a bet.

- **Room rank passed, so the shipped forecast is the two columns plus it.** R3-2 is still the two columns against the shipped forecast, as written. The final forecast is read beside it, with no bet, and its PPR points too.
- **The chance he is active.** Room rank reads participation's `active` forecast, which the saved replay of weeks 1-13 doesn't hold. A fresh local replay (never pushed) makes it for every week; its snap forecasts are used only for weeks after 13, as written.
