# The quarterback's seat, and WAR rebuilt on VOE version 3

2026-12-26. The CEO: "Yes put the quarterback expert into wars weekly forecast and rebuild war". Rules and odds were committed before any score ([`QB_SEAT_RULES.md`](QB_SEAT_RULES.md)). Seasons through 2024. **Status: the seat and VOE 3 are switched in** as WAR version 5, the default run (run `d846b05cdf274a33af1d2236ceb404b1`), on the CEO's word, 2026-12-26: "Merge war work, and make the two switches". Part 3 is not switched. The body below is what was found when both were still candidates, except the section on 2018-19, added at the switch.

## In short

| Change | Result | My recommendation |
|---|---|---|
| **1. The quarterback expert in the weekly forecast** | **Passes.** 1.18% less squared error on the offense (90% 0.79 to 1.58), knowing only what Saturday knows. All 5 seasons, 19 of 19 shuffled copies | **Switch it in** |
| **2. WAR on VOE version 3** | A correction. The weekly forecast is **very slightly worse** (0.005% more squared error), which by the rule I wrote counts as worse. The board's VOE column changes for defenders | **Switch it in**, as a fix to what the number means, not as a gain |
| **3. The expert's next-season number on the board** | **Can't see it.** 2.0% more error than WAR's own (90% -6.5 to +2.2), but the planted check failed before the verdict: the test can't see a gain under about 15% (W74) | **Don't switch** |

All together (1 and 2), against today's WAR: offense 1.18% less squared error (0.80 to 1.59), defense unchanged, both sides 0.57% (0.37 to 0.77). Nearly all of it is change 1.

"Squared error removed" is the share of the forecast's squared miss, in EPA a play per unit and game, that goes away. A plus is better.

## 1. The quarterback's seat (I1258)

The candidate adds one column to the weekly regression: `qb-talent`'s value (its saved walk-forward history) for the quarterback expected to start. The expected starter is last game's starter unless he is ruled out or off the roster; in the first game, and when he is out, the depth chart decides. He is the listed starter in 93.2% of 4,222 team-games.

| Offense, 2020-2024 | Expected starter (decides) | Listed starter (known at kickoff) |
|---|---|---|
| All games | **+1.18%** (0.79 to 1.58) | +1.60% (0.98 to 2.24) |
| A backup started (491 games) | +2.52% (1.37 to 3.68) | +4.20% (2.39 to 5.93) |
| The usual starter started (2,195) | +0.85% (0.48 to 1.24) | +0.96% (0.39 to 1.53) |
| We had the starter wrong (199) | +3.40% (1.45 to 5.36) | +4.86% (2.31 to 7.40) |
| Weeks 1-4 (638) | +1.79% (0.86 to 2.75) | +2.51% (1.19 to 3.84) |
| Weeks 5 on (2,048) | +0.97% (0.61 to 1.35) | +1.29% (0.64 to 1.95) |

| Season | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Expected starter | +0.44 | +0.79 | +0.87 | +1.29 | +2.41 |
| Listed starter | +1.27 | +0.84 | +1.04 | +1.71 | +3.01 |
| No depth chart at all | +0.33 | +0.41 | +0.70 | +0.96 | +2.01 |

- **Pass rule:** interval above zero; beats 19 of 19 shuffles (best copy +0.04%); negative in 0 of 5 seasons.
- **Without any depth chart:** +0.89% (0.59 to 1.22).
- **In plain units:** the offense's mean miss goes from 0.1551 to 0.1542 EPA a play. Real and steady, but small.
- **Calibration:** the 80% range holds 80.4% of offense games (today 79.9%), at the same width.
- **Elsewhere:** defense unchanged (-0.00%); teams resampled instead of weeks, +1.18% (0.78 to 1.57).
- **With WAR's own quarterback taken out of its lineup column:** that alone costs 0.35%; adding `qb-talent` then gives +0.97% (0.48 to 1.47). WAR's quarterback number and the expert's aren't the same information.
- **Planted check:** a made-up seat with a known effect is found (+1.42%, 0.56 to 2.27), and nothing is found when nothing is planted.
- **Odds:** the row's 80% held; +1.18% is inside its range (+0.5 to +1.8).

## 2. WAR on VOE version 3

WAR was rebuilt with `voe/job_values` 3 in place of 1. A control rebuild on version 1 first matched today's saved forecast to 1e-15. Only run defense changes (8,624 of 9,006 rows; the two versions agree at r 0.69).

| Squared error removed from today's forecast, 2020-2024 | |
|---|---|
| Both sides | -0.005% (-0.009 to -0.001) |
| Offense | -0.000% (-0.005 to +0.005) |
| Defense | -0.009% (-0.015 to -0.004) |
| By season, 2020-2024 | -0.009, -0.008, +0.002, -0.006, -0.003 |

- **It forecasts worse, by the rule I wrote** (the interval is wholly below zero). The size is about a hundredth of anything that would matter. I bet 80% it wouldn't be worse and lost by the letter; the size is inside my range.
- 2018 alone is +0.26%, so over 2018-2024 version 3 is very slightly ahead of version 1.
- **Next season's test can't change:** WAR's player rates never read VOE. Ratings, ranges, `war_forward` and `war_season` match to 1e-12 for all 1,154 players on the 2024 board.

**The board.** Only `voe_war` (VOE's opinion beside WAR's) and its disagreement flag move.

| 2024 | Rank agreement old vs new `voe_war` | Position total, wins | Disagreement flags |
|---|---|---|---|
| DL | 0.958 | 17.4 to 12.5 (moved a lot) | 8 to 10 |
| LB | 0.962 | 13.6 to 10.6 (moved a lot) | 11 to 11 |
| DB | 0.970 | 15.2 to 14.2 (just over the 1-win line) | 58 to 59 |
| Offense positions | 1.000 | unchanged | unchanged |

Ten biggest risers (rank within position): John Jenkins (DL 191 to 122), Demario Davis (LB 131 to 77), Mazi Smith (DL 194 to 148), Tremaine Edmunds (LB 127 to 83), Bobby Brown III (DL 189 to 145), Jonathan Bullard (DL 101 to 60), Geno Stone (DB 149 to 112), Tyrann Mathieu (DB 164 to 128), Germaine Pratt (LB 128 to 92), D.J. Jones (DL 164 to 130).

Ten biggest fallers: Braden Fiske (DL 52 to 159), Roger McCreary (DB 92 to 195), Jeremy Chinn (DB 78 to 171), Budda Baker (DB 94 to 168), Andru Phillips (DB 116 to 184), Nick Cross (DB 119 to 183), Preston Smith (DL 112 to 173), Donovan Wilson (DB 68 to 117), Dante Stills (DL 122 to 164), Lavonte David (LB 47 to 88). Full list: [`qb_seat/board_voe1_voe3.csv`](qb_seat/board_voe1_voe3.csv).

The values behind these moves are small (mostly under 0.15 wins), so ranks jump easily.

## 3. Next season's quarterback (I1259)

`qb-talent` has its own next-season forecast, so no stand-in was used. Each forecast got the same straight-line map to the target (EPA a play with the quarterback on the field, 200+ plays), fit on earlier seasons. 213 quarterback-seasons, 68 players, 2018-2024.

| | Against WAR's own | Mean miss, EPA a play | Correlation |
|---|---|---|---|
| WAR's own | | 0.0711 | 0.42 |
| `qb-talent` | -2.0% (-6.5 to +2.2) | 0.0718 | 0.40 |
| Both together | -0.2% (-2.4 to +2.0) | | |

- **By season:** 2018 -36.5 (the map is fit on one season), 2019 +5.1, 2020 +0.8, 2021 +1.4, 2022 +4.7, 2023 -6.1, 2024 +0.3. Without 2018: +0.8% (-3.4 to +4.6).
- **Target = next season's WAR rate instead:** +0.5% (-3.0 to +4.2).
- **Can't see it (W74). The planted check failed.** A made-up column worth 0.3 of a standard deviation wasn't detected (+4.6%, -5.0 to +14.6). Run after the result: 0.5 is detected (+16.6%), 0.4 isn't. So the test can't see a gain under about 15%, and the +3% bet couldn't have been settled by it.
- **Odds:** the 55% isn't settled, since the test couldn't see a gain of the size bet. -2.0% is at the low edge of the range (-2 to +8).
- The candidate board with `qb-talent`'s quarterback number is shown anyway, as the rules said: [`qb_seat/board_2024_candidate.csv`](qb_seat/board_2024_candidate.csv) (`next_rate_war` keeps WAR's own). The two orders agree at 0.92. Biggest rises: Justin Fields 29th to 16th, Drake Maye 34th to 23rd; biggest falls: Malik Willis 24th to 39th, Kirk Cousins 18th to 28th.

## The case against

- **The expert saw these seasons.** `qb-talent` was last improved while looking at 2020-2024. Its history is walk-forward, but the choice of method isn't, so 1.18% probably flatters it. The clean test is live weeks.
- **The gain grows toward the present.** 2024 is twice the next best season. Without it the gain is smaller, though positive in every season.
- **Depth charts carry no snapshot date**, so the first-game and injured-starter picks may use a chart newer than Saturday. Without any chart the gain is +0.89% and still passes.
- **Elo and the betting line already know who starts.** This shows WAR's forecast got better, not that it now knows something they don't. No margin or closing-line test was run.
- **VOE 3 forecasts no better.** The case for it is only that version 1 mixed sacks into run defense.

## What wasn't checked

- **No live run.** I found no weekly WAR run for a live season, and `qb-talent`'s value history ends in 2024. Switching changes the saved history; forecasting 2026 weeks needs both built for those weeks.
- **Readers still on version 1.** `war.run` writes version 5, but every script that reads a saved WAR run is pinned to version 1.
- **The rebuild** ([`qb_seat/check.py`](qb_seat/check.py)) redid the expected starter, value lookup, target, fits and resampling from the files and matched every deciding number (intervals within 0.03, as its draws differ). It did not rebuild WAR's own predictor columns, including version 3's `Pv`; it read them from the saved builds. Part 3's map for 2018 needs the build's ratings, since the saved history starts a season later.
- **Part 2's planted check was badly designed** and didn't show the plant (-0.007%). A better one, added after the result, does (+0.012%, 0.006 to 0.018).
- Margin forecasts, `team-strength` and `game-simulator` weren't rerun on the candidate.

## The seat does worse on 2018-19 (found at the switch)

The review above scored 2020-2024 and didn't report the two earlier walk-forward seasons, which the charter asks for (W14). Scored against the same build without the seat:

| Seasons | Offense | Both sides |
|---|---|---|
| 2018 | -4.93% | -2.58% |
| 2019 | -0.07% | -0.17% |
| **2018-19** | **-2.31% (-3.81 to -0.97)** | **-1.33% (-2.07 to -0.66)** |
| 2018-2024 | +0.17% | +0.02% |

- **This is a reversal:** the interval is below zero, which under W14 blocks shipping until it's fixed or the CEO gives the go. The CEO's go came before this was known, so **it needs their word again before the merge.**
- **The likely cause, not tested:** 2018's fit learns the seat from 2017 alone, and gives it 0.013 where 2020 on gives 0.003 to 0.007. 2019, with two seasons to learn from, is near level.
- **What a live week uses:** a fit on every earlier season, so the 2018 problem doesn't carry forward.

## The saved candidates

In `outputs/war/<run id>/`, pinned in the registry as `war.history_runs` versions that nothing reads:

| Version | What | Run |
|---|---|---|
| 1 | today's (unchanged) | `a8774897749247efa568f2b4e8a69108` |
| 2 | quarterback's seat | `213ff20814184e2096ec34508389266b` |
| 3 | VOE 3 | `f07611da7c6c4e3b8dd8b426a8f668ac` |
| 4 | both | `f355aac502b140ff9c11204f0dc7cb70` |

Scripts and their outputs are in [`qb_seat/`](qb_seat/).
