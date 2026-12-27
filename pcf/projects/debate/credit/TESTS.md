# The credit debate's tests: I1523, I1524, I1522

2026-12-26. Rules, committed before any result: [`TESTS_RULES.md`](TESTS_RULES.md). Code and saved numbers: [`tests/`](tests/). Experiments only: nothing in `src/` or in what ships changed.

## In plain words

| Idea | What it asked | Answer |
|---|---|---|
| **I1523** | Give running backs their catches in WAR, half each with the passer | **Passes on the weekly forecast; the roster-change test can't see it.** No harm, and no clear gain. It moves the good receiving backs up |
| **I1524** | Pay every targeted pass once (passer half, receiver half) | **Can't see it.** Neither test can find a loss of the size we set, so no verdict |
| **I1522** | Do PFR's hurries add to a rusher's hits and sacks? | **Not settled.** The first test read 2.8% less error (1.2 to 4.4), but much of that was hurries telling ends from tackles. With position held it is 1.4% (0.3 to 2.6) or 0.6% (-0.4 to 1.7), depending on how (corrected after the strategy chat's review) |

**I1523 is not for the weekly forecast** (the strategy chat's review, 2026-12-26). In 2018 the weekly offense error is 3.4% worse, and with season-weeks resampled the range is wholly below zero (-4.6 to -2.3). That is the range WAR version 6 was judged by. My rules, fixed before the results, decided on the range with teams resampled, which includes zero, so by them it isn't a block. 2018 is the season WAR learns from 2017 alone. Either way there's no clear gain on 2021-2024, so version 5 keeps shipping.

## How to read the numbers

- **Error removed:** how much smaller the squared miss gets. Above zero is better. Ranges are 90%.
- **Roster change:** how well last season's player values, summed over the players a team actually used, forecast its offense or defense. The change from version 5 is in points of the error left by last season's team rate alone. Above zero is better.
- **Planted check:** a fake effect of the expected size is put into made-up outcomes; the test must find it at least 60% of the time, or its real number is no verdict.
- **The baseline:** my copy of the pipeline reproduced the shipped version 5 (run `d846b05c…`): 7,420 weekly forecasts to 1e-15 and 15,916 player rows (values to 3e-13).

## I1523: backs' catches

A back's targets count with his runs at half weight; the passer gets half on those targets.

| 2021-2024 (the main window) | Result | Planted loss found |
|---|---|---|
| Weekly offense error removed | **+0.03%** (-0.03 to +0.10) | -0.1%: 82% of draws (seen) |
| Offense roster change, forward value | **+0.49 points** (-0.39 to +1.40); version 5 removes 2.53%, this 3.02% | -0.3 points: 23% (**can't see**) |

Both no-harm rules are met. "A better forecast" isn't shown, and couldn't be: the planted +0.05% was found 36% of the time.

| Earlier seasons | Weekly, error removed | Roster change, points |
|---|---|---|
| 2018 | -3.40% (-10.21 to +0.62) | +3.71 (+0.37 to +7.49) |
| 2019 | +0.06% | -1.34 (-3.63 to +0.78) |
| 2020 | -0.02% | -0.07 |
| Pooled | -1.07% (-3.45 to +0.23) | +0.45 (-1.08 to +2.02) |

Defense rows: +0.007% (+0.002 to +0.011). The weekly forecast's own centred rate, reported beside the roster change and deciding nothing: +0.30 points (-0.49 to +1.21), with 2019 at -2.59 (-4.79 to -0.21).

**The order of running backs** (forward value, backs with 200+ plays): rank correlation with version 5 of 0.95 over 2021-2024 (0.96 in 2024). In 2024, 24 of 67 backs move five places or more. Up most: De'Von Achane (24th to 10th), Ty Johnson, Samaje Perine. Down most: Miles Sanders (53rd to 67th), Tony Pollard, Jonathan Taylor (14th to 25th).

**Christian McCaffrey** (the CEO's best receiving back), rank among backs, version 5 to this:

| Season | 2018 | 2019 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|
| Rank | 4th to 2nd | 9th to 1st | 23rd to 11th | 6th to 2nd | 2nd to 1st |

He has under 200 plays in 2020 and 2024. 2017 is left out: version 5's running-back multiplier is 0.0 that season, so every back's forward value is zero.

**Side readings** (they decide nothing), 2021-2024, against version 5:

| Version | Weekly error removed | Roster change, points |
|---|---|---|
| The back credited whole, like a receiver today | +0.12% (+0.01 to +0.23) | **+3.85** (+2.20 to +5.45) |
| Receivers' and tight ends' runs counted too | +0.10% (+0.02 to +0.19) | +0.83 (-0.18 to +1.98) |

The back credited whole reads better than half on the roster change (+3.36 over the main version, +2.08 to +4.47). It was a side reading, noticed after seeing it, and it pays the pass twice (I1524's complaint). It would need its own test.

## I1524: one payment

Passer half, receiver half, on every target to a back, receiver or tight end.

**The weight check.** No target is paid twice, and a planted double payment is caught. But the weights sum to one on 156,316 of 156,659 targets, not all: on 271 the thrower isn't a quarterback (his half is paid to nobody, as his whole was before), and 72 pay nobody. On 389 the receiver isn't a back, receiver or tight end, and the passer keeps the whole play. Under version 5, 125,369 targets are paid twice.

| 2021-2024 | Against version 5 | Against I1523 | Planted loss found (against version 5) |
|---|---|---|---|
| Weekly offense error removed | +0.21% (+0.00 to +0.41) | +0.18% (-0.02 to +0.36) | -0.1%: 29% (**can't see**) |
| Offense roster change | -14.4 points (-23.5 to -7.2) | -14.9 (-23.5 to -7.9) | -0.3 points: 9% (**can't see**) |

The numbers below are shown, not a verdict.

- The weekly range against version 5 touches zero: +0.003 at its low end in the first build, -0.002 in the rebuild.
- Earlier seasons, weekly: pooled -0.44% (-1.88 to +0.50), 2018 -1.41%. Roster change: 2019 -5.0 points (-10.4 to -0.4).
- **The -14 points is mostly one season** (2022: -72), and it comes from the shipped sizing rule, below. 2021, 2023 and 2024 read +3.4, -2.5 and +1.5.
- It isn't called better than I1523: the weekly range between them includes zero.

## I1522: hurries

Next season's hits and sacks a dropback, from this season's hits and sacks, with and without PFR's hurries. Defensive linemen and edge rushers together decide. 291 players, 785 season pairs, targets 2020-2024. 2 of 2,174 rusher seasons had no PFR row; 195 other linebackers or positions were left out.

| Group | Error removed by adding hurries |
|---|---|
| **Linemen and edge (decides)** | **+2.75%** (+1.16 to +4.44) |
| Linemen | +3.55% (+1.55 to +5.39) |
| Edge | -0.83% (-3.58 to +1.60), 140 rows |
| Inside linebackers | +1.44% (-0.86 to +3.95) |
| Movers (linemen and edge) | +3.27% (-0.16 to +6.53) |
| Each season, 2020-2024 (linemen and edge) | +1.4, +4.8, +1.8, +1.1, +5.4% |

The planted +3% was found 71% of the time; with nothing planted it was found 0% of the time. For linemen, next season's rate (against the group's mean) = 0.47 x hits and sacks + 0.26 x hurries; 0.55 x hits and sacks alone.

### Corrected: position was mixed in

The first test's "line" group held ends and tackles together, with rates taken against the group. Ends get more hurries and more hits and sacks than tackles, so hurries also told the forecast who plays end. The strategy chat found it. Both readings below keep the first test's target (next season's rate against the group) and were run after the result was known, so neither is a pre-registered result ([`tests/position.py`](tests/position.py)).

| Linemen and edge, error removed by adding hurries | Result |
|---|---|
| As first tested (no position) | +2.75% (+1.16 to +4.44) |
| Both forecasts get a marker for ends | +1.41% (+0.27 to +2.57) |
| Ends and tackles fit apart | +1.30% (+0.22 to +2.42) |
| Each rate taken against its position that season, with the marker | +0.64% (-0.41 to +1.73) |
| The strategy chat's: the target by position too | +0.60% (-0.40 to +1.63), reproduced |

- **Planted +3% with the marker:** found 70% of the time (nothing planted: 0%). A real gain of that size would still be seen; one near 1% mostly wouldn't.
- **Where the two readings part:** the gap in hit rate between ends and tackles moves by season (0.010 to 0.015). A marker holds the average gap; taking rates against the position that season removes each year's gap.
- **Which hits-only forecast is better:** against the first hits-alone forecast, the marker removes 2.05% (-1.05 to +5.02) and rates by position 0.99% (-2.92 to +4.71). With hurries: 3.43% and 1.62%. The marker reads better, but the two can't be told apart.
- **Movers** fall from +3.3% to +0.9% (-1.7 to +3.1) with the marker.
- **My reading:** the first number was about twice too big or more. What's left is small, and whether it is above zero depends on a choice made after seeing results. It is not a settled finding.

**Team defense can't see it** (first test's numbers; with the end marker it reads +1.36 points, +0.38 to +2.24). With hurries in the rusher's value the defense roster change gains +2.08 points (+0.15 to +3.90, 2021-2024). But a planted 1-point gain was found only 25% of the time (31% for a loss), so it gets no verdict. A test that coarse tends to overstate whatever it does find.

**Live timing** (not tested): PFR's weekly file arrives about 8-9 days after the game. A weekly forecast could use hurries only through the week before last. Values carried between seasons aren't affected.

## Found along the way (nothing changed)

1. **The sizing rule can jump to "no sizing".** The board's multipliers are shrunk toward 1 using one spread estimated over all nine groups. Noisy defense groups can push that spread to zero, and then every multiplier is exactly 1.0, including a quarterback's measured at 0.43 ± 0.11. It happened in I1524's fit through 2021. Version 5 didn't hit zero (its smallest spread is 0.21, also 2021). This touches player values, not the weekly forecast.
2. **Two replacement levels for the same touch.** The season rating sets replacement within the position. The in-season update sets it over everyone with that kind of touch, so the receivers' level includes backs' and tight ends' targets. My rebuild matched the shipped run only after copying this.
3. **Version 5's running-back multiplier is 0.0 in 2017**, so every back's forward value that season is zero.

## The rebuild

[`tests/rebuild.py`](tests/rebuild.py) counts touches its own way (half-units instead of weights) and calls none of the first scripts' functions.

| Number | First build | Rebuild |
|---|---|---|
| Version 5 weekly forecasts against the saved run | 1e-15 | 1e-15 |
| I1523 weekly | +0.034% | +0.034% |
| I1523 roster change | +0.49 | +0.49 |
| I1524 weekly | +0.210% | +0.210% |
| I1524 roster change | -14.43 | -14.43 |
| I1522 linemen and edge, as first tested | +2.75% | +2.75% |

The rebuild shares the package (data loading, plus-minus, the lineup, the multipliers), so it can't catch a fault there. It didn't redo the planted checks, the earlier seasons, the side readings or I1522's other groups.

## Not checked

- 2025 is closed and 2026 isn't read. While looking up PFR's column names I counted its rows by season without that filter, so row counts for 2025 and 2026 were printed. No values were read, and every test loads 2024 and earlier.
- The season board (`war.split`) isn't tested, and defense values weren't changed by I1523 or I1524.
- I1523's roster change and I1522's team defense are below what their tests can see.
