# WAR version 6: the weekly forecast knows the opponent

2026-12-26. The CEO: "Yes have the opponent and opposing qb built into war's forecast." Decision [0130](../../../docs/decisions/0130-war-opponent.md). Run `0dd7d31d25374e8eb704771858a52abc`. Seasons through 2024.

## 2018-2020 first

**No season or side has an interval below zero, so W14 doesn't block it.** Squared error removed from version 5 as it shipped (90%, season-weeks resampled):

| Season | Offense | Defense | Both | What the step used |
|---|---|---|---|---|
| 2018 | 0 | 0 | 0 | nothing: version 5's number stands |
| 2019 | -0.76% (-3.28 to +1.86) | -0.10% (-4.10 to +4.02) | -0.43% (-3.34 to +2.66) | the opponent, learned from 2018 |
| 2020 | +6.88% (+3.58 to +9.89) | +11.94% (+8.70 to +15.14) | +9.46% (+7.05 to +11.96) | also the opposing quarterback, on defense |

2019 is a tie, leaning worse.

## 2021-2024

| Season | Offense | Defense | Both |
|---|---|---|---|
| 2021 | -3.14% (-6.76 to +0.42) | +6.28% (+1.55 to +10.81) | +1.74% (-1.68 to +5.10) |
| 2022 | +0.78% (-2.07 to +3.47) | +5.90% (+2.32 to +9.36) | +3.40% (+1.08 to +5.57) |
| 2023 | +0.12% (-1.39 to +1.64) | +11.08% (+6.28 to +15.51) | +5.89% (+3.42 to +8.18) |
| 2024 | +2.07% (+0.86 to +3.27) | +14.13% (+11.34 to +16.87) | +8.46% (+7.06 to +9.90) |
| **All four** | **-0.12% (-1.41 to +1.13)** | **+9.60% (+7.56 to +11.63)** | **+4.95% (+3.68 to +6.23)** |

- **The gain is the defense's.** On offense the step ties version 5 over 2021-2024. Under the tie rule the offense would keep version 5's number; it was built on both sides as asked. That is the CEO's call.
- **Null:** opponents shuffled within season and side, 19 copies, 2021-2024: the best removes -0.99%, the real step +4.95%. The opposing quarterback shuffled alone (defense): best +0.15%, real +1.35%, beats 19 of 19.

## Why this is below the study's +5.4%

The study ([`check.py`](check.py)) compared against version 5 **refitted alone**, each side on earlier saved seasons. That refit is itself worse than version 5 as it ships: -1.13% (-1.78 to -0.51) over 2021-2024, -1.14% on offense. The step pays that cost too.

| 2021-2024 | Offense | Defense | Both |
|---|---|---|---|
| The opponent against the refit (the study's number) | +1.00% | +9.38% | +5.38% |
| The refit against version 5 | -1.14% | -1.13% | -1.13% |
| The opposing quarterback on top (the study's number) | | +1.35% | |
| Version 6 against version 5 | -0.12% | +9.60% | +4.95% |

Both of the study's numbers reproduce exactly.

## The rules for thin seasons

The opponent enters once one earlier season of saved forecasts exists (2019), the opposing quarterback once two exist (2020). **The quarterback's rule was chosen after seeing that it made 2019 worse with one season** (the study, -1.1%). Neither was tuned here.

## Ranges

Refitted per side on the step's misses in earlier seasons. The q10 to q90 range holds (80% meant):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | All |
|---|---|---|---|---|---|---|---|---|
| Offense | 78.7 | 79.9 | 81.6 | 78.9 | 84.9 | 80.9 | 78.1 | 80.4 |
| Defense | 74.8 | 79.9 | 80.3 | 79.2 | 85.1 | 81.4 | 77.6 | 79.8 |

2018 is version 5's own ranges.

## Checks

- **No player's value changed.** History, board and multipliers match version 5 in every non-number column, and every number within 2.3e-13 (rows come out in a different order for ties). The board file has the same lines.
- **Rebuilt apart** ([`build_check.py`](build_check.py), [output](build_check.txt)): from version 5's saved units, by normal equations; the forecast and ranges match the saved run within 3e-15.
- **Leakage:** both inputs are the other unit's forecast for the same game, made before kickoff. Changing every result from 2022 on moves no forecast up to 2022.
- **Unit tests** ([`test_war_opponent.py`](../../../tests/experts/test_war_opponent.py)): the pairing, the start seasons, no later results, a missing opponent forecast (the unit keeps its own), the shuffled null.

## Who reads `units.parquet`

`mean`, `q10`, `q50`, `q90` now include the opponent. `own`, `own_q10`, `own_q50`, `own_q90` are the unit alone (version 5's numbers). **Anything that pairs two units, or wants a team's strength, reads `own`.** Every reader stays on its pinned version.

| Reader | Pinned to | Reads | If it moves to 6 |
|---|---|---|---|
| `war/downstream.py` | the run it is given | `Pv`, `Pg`, `P820` | no change |
| `war.run`'s margin test | the run in memory | `Pg` | no change; it never reads `mean` |
| `fantasy-projections/explore/02_frame.py` | 1 | `mean`, own offense and opponent's defense | `own`, or it counts the opponent twice |
| `player-or-team/mixture.py` | 1 | `mean`, `Pv`, `Pg` | `own` |
| `player-or-team/mixture_check.py` | 1 | `Pv`, `Pg` | no change |
| `team-capital/explore/s09_i1084.py` | 1 | `actual`, `Pg`, `Pv` | no change |
| `autopilot/seat_check.py` | 5 | `Pv`, `Pg`, `P820`, `Pgu`, `qb`, `actual` | no change |
| `war/opponent/check.py`, `rebuild.py`, `build_check.py` | 5 | `mean` | `own` |
| `war/qb_seat/check.py`, `together.py` | 1 | `mean` | records; leave |

No expert, composite or product in `src/pcf` reads a saved WAR run.

## The case against

- On offense it adds nothing, and 2021 leans 3% worse.
- The unit's own weight is refitted on fewer seasons than version 5 used, which costs about 1.1% that the opponent has to win back. Adding the opponent without that refit might do better (I1290); it wasn't tried, to avoid tuning after seeing results.

## Not checked

- Margin and total forecasts with `own` against `mean`.
- A live 2025 week: the vault is closed.
- `yardstick.txt` wasn't rerun; it doesn't read `mean`.
