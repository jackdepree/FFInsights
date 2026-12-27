# WAR version 6: a defense's weekly forecast knows the opponent

2026-12-26. The CEO: "Yes have the opponent and opposing qb built into war's forecast", then, on the first build's numbers, "Yes war version 6 should be changed": defenses only. Decision [0130](../../../docs/decisions/0130-war-opponent.md). Run `512204a58412447b8007a66f7612737f`. Seasons through 2024.

A defense's forecast now takes the opposing offense's forecast and the expected starting quarterback's value. An offense's forecast is version 5's.

## 2018-2020 first

**No season has an interval below zero, so W14 doesn't block it.** Squared error removed from version 5, defenses (90%, season-weeks resampled):

| Season | Defense | What the step used |
|---|---|---|
| 2018 | 0 | nothing: version 5's number stands |
| 2019 | -0.10% (-4.10 to +4.02) | the opponent, learned from 2018 |
| 2020 | +11.94% (+8.70 to +15.14) | also the opposing quarterback |

2019 is a tie.

## 2021-2024

| Season | Defense | Offense | Both |
|---|---|---|---|
| 2021 | +6.28% (+1.55 to +10.81) | 0 | +3.25% (+0.79 to +5.68) |
| 2022 | +5.90% (+2.32 to +9.36) | 0 | +3.02% (+1.16 to +4.88) |
| 2023 | +11.08% (+6.28 to +15.51) | 0 | +5.83% (+3.24 to +8.35) |
| 2024 | +14.13% (+11.34 to +16.87) | 0 | +7.49% (+5.90 to +9.11) |
| **All four** | **+9.60% (+7.56 to +11.63)** | **0** | **+5.01% (+3.91 to +6.13)** |

- Another resampling seed gives the defense +7.43 to +11.67; resampling games, +7.55 to +11.67. The point is the same.
- **Null:** opponents shuffled within season, 19 copies, 2021-2024: the best removes -0.93%, the real step +9.60%.

## The offense half, built and dropped

The first build (run `0dd7d31d25374e8eb704771858a52abc`, commit `81519235`) applied the step to offenses too. Against version 5:

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2021-2024 |
|---|---|---|---|---|---|---|---|---|
| Offense, % removed | 0 | -0.76 | +6.88 | -3.14 | +0.78 | +0.12 | +2.07 | **-0.12 (-1.41 to +1.13)** |

A tie over the test seasons, so version 5 stays: the tie rule favours the simpler model. 2020 and 2024 were above zero; 2021 leaned 3% worse. The run still reports these numbers (`build/report.txt`, rung 7).

## A game margin from both sides

The home team's two unit forecasts less the away team's two, then margin fitted on earlier seasons' games. Version 6 against version 5, squared error of the margin removed:

| | 2019-2024 (1,599 games) | 2021-2024 (1,087 games) |
|---|---|---|
| The forecasts alone | -0.29% (-1.54 to +0.92) | +0.27% (-1.08 to +1.59) |
| Beside the spread | -0.09% (-0.41 to +0.20) | +0.11% (-0.13 to +0.37) |

**Ties.** The defense's forecast is much better as a unit forecast, and the margin built from it isn't: a margin already subtracts the other team's offense. By season, alone: -0.24, -2.77, +0.29, -2.75, -0.34, +3.50 (2019-2024). The dropped two-sided build tied too.

## Why the defense gain is below the study's

The study ([`check.py`](check.py)) compared against version 5 **refitted alone**, each side on earlier saved seasons. That refit is itself worse than version 5 as it ships: -1.13% on defense over 2021-2024, and the step pays that cost. Against that baseline the opponent gives the defense +9.38% and the quarterback +1.35% more; against version 5 the two together give +9.60% (first build's `build_check.txt`, commit `81519235`).

## The rules for thin seasons

The opponent enters once one earlier season of saved forecasts exists (2019), the opposing quarterback once two exist (2020). **The quarterback's rule was chosen after seeing that it made 2019 worse with one season** (the study, -1.1%). Neither was tuned here.

## Ranges

Defense ranges are refitted on the step's misses in earlier seasons; offense ranges are version 5's. The q10 to q90 range holds (80% meant):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | All |
|---|---|---|---|---|---|---|---|---|
| Offense (version 5) | 78.7 | 79.5 | 80.1 | 80.3 | 84.9 | 80.5 | 76.5 | 80.1 |
| Defense, version 5 | 74.8 | 80.1 | 77.3 | 77.8 | 85.8 | 77.6 | 75.9 | 78.5 |
| Defense, version 6 | 74.8 | 79.9 | 80.3 | 79.2 | 85.1 | 81.4 | 77.6 | 79.8 |

## Checks

All in [`build_check.py`](build_check.py), [output](build_check.txt).

- **Offenses are version 5's, row by row** (3,710 unit-games): every column but the run labels within 3.6e-16; `own` equals `mean`.
- **Defenses:** only `mean`, `q10`, `q50`, `q90` move.
- **No player's value changed.** History, board and multipliers match version 5 in every non-number column, and every number within 3.4e-13.
- **Rebuilt apart** from version 5's saved units, by normal equations: matches the saved run within 3e-15.
- **Known before kickoff:** both inputs are the opposing offense's version 5 forecast and quarterback value for the same game. The expected starter is read before kickoff in all 2,209 games. Changing every result from 2022 on moves no forecast up to 2022. The quarterback value rows are **stamped at kickoff**, not before (made from earlier games; `qb-talent` history's rule), while WAR stamps its forecast an hour before: a live week needs the row produced ahead of its stamp. This is version 5's seat, not new here.
- **Unit tests** ([`test_war_opponent.py`](../../../tests/experts/test_war_opponent.py)): the pairing, the start seasons, an offense keeps its own, no later results, a missing opponent forecast, the shuffled null.

## Who reads `units.parquet`

On a defense, `mean`, `q10`, `q50`, `q90` include the opponent; on an offense they equal `own*`. **Anything that pairs two units, or wants a team's strength, reads `own`.** Every reader stays on its pinned version.

| Reader | Pinned to | Reads | If it moves to 6 |
|---|---|---|---|
| `war/downstream.py` | the run it is given | `Pv`, `Pg`, `P820` | no change |
| `war.run`'s margin test | the run in memory | `Pg` | no change; it never reads `mean` |
| `fantasy-projections/explore/02_frame.py` | 1 | `mean`, own offense and opponent's defense | `own`, or the defense counts that offense |
| `player-or-team/mixture.py` | 1 | `mean`, `Pv`, `Pg` | `own` |
| `player-or-team/mixture_check.py` | 1 | `Pv`, `Pg` | no change |
| `team-capital/explore/s09_i1084.py` | 1 | `actual`, `Pg`, `Pv` | no change |
| `autopilot/seat_check.py` | 5 | `Pv`, `Pg`, `P820`, `Pgu`, `qb`, `actual` | no change |
| `war/opponent/check.py`, `rebuild.py`, `build_check.py` | 5 | `mean` | `own` |
| `war/qb_seat/check.py`, `together.py` | 1 | `mean` | records; leave |

No expert, composite or product in `src/pcf` reads a saved WAR run.

## The case against

- The better defense forecast doesn't move a game margin. Its value is for the defense's own number (a matchup, a unit's week), not for sides.
- Offense and defense now follow different rules, chosen on the test seasons' results.
- 2019 shows nothing with one season to learn from.
- The defense's own weight is refitted on fewer seasons than version 5 used, which costs about 1.1% that the opponent has to win back (I1290, not tried).

## Not checked

- A live 2025 week: the vault is closed.
- `yardstick.txt` wasn't rerun; it doesn't read `mean`.
