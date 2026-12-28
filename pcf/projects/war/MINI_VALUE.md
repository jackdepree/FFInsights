# A mini value inside WAR, in place of VOE (I1598)

The CEO, 2026-12-28: "I would be interested if we could fill in that gap with something simple, like a mini VOE model. It's not exactly VOE, but it kind of serves the same purpose. And so we would keep the two experts separate."

## Rules, written before the test
- **What it is:** each passer's, receiver's and runner's points a play against the average for that job that season, from WAR's own plays. Seasons count 1, 0.5 and 0.25; the rate is pulled to average by 150 plays. No situation adjustment, nothing read from VOE, offense only. The 150 is a round number and is not tuned.
- **Where it goes:** the slot VOE's column holds in the weekly forecast (offense, and through it the opponent step).
- **Test:** version 7 against version 7 with the swap, 2020-2024, teams resampled.
- **It passes** if on both offense and defense the 90% range stays above -0.25% (the rule dropping VOE failed).
- **One try.** No second version is tuned on these seasons.
- **Already seen:** no VOE costs the defense 0.48% (0.17 to 0.80), mostly 2021, and a true 0.25% loss passes this rule 8% of the time.
- **Claude's odds:** 45% it passes. Middle for the defense -0.10% (80% -0.40 to +0.15).

## Result (2026-12-28): failed
| | mini against VOE | 90% range | |
|---|---|---|---|
| offense | +0.01% | -0.08 to +0.12 | passes |
| defense | **-0.48%** | -0.76 to -0.21 | **fails** |

- Against having nothing in the slot, the mini adds nothing: defense -0.01% (-0.09 to +0.08), offense -0.04%.
- By season on defense: 2020 +0.04, 2021 -2.10, 2022 -0.23, 2023 -0.16, 2024 +0.25. Again 2021.
- Its column only partly matches VOE's (0.59).
- Output: [`mini_value.txt`](mini_value.txt). Not rebuilt separately. No second version was tried.

## Dropping VOE: for and against
| For | Against |
|---|---|
| WAR and VOE become separate witnesses, so agreement means something | The defense's weekly forecast is 0.48% worse over 2020-2024 |
| A VOE change no longer changes WAR | It fails the rule we wrote |
| The offense loses nothing | |
| Since 2022 the defense's change is -0.10, -0.05 and +0.16 by season | Those seasons were picked after seeing the result |
| One input fewer, and none of VOE's faults passed on | |

**Claude's call, as the CEO left it open while leaning this way: drop VOE, put nothing in its place, and state the cost.** Built as version 8, with the board's play-count and flag faults fixed. Not built yet.
