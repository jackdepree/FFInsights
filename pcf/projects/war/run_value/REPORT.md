# A run-only value for defenders in WAR: what it showed

2026-12-25. Method fixed first: [`METHOD.md`](METHOD.md). Rules: [`RUN_DEFENSE.md`](../../player-or-team/RUN_DEFENSE.md). Full run output: [`results/`](results/). Seasons 2016-2024; 2025 was not read. Nothing published changed.

## In short
- **The run value can be built, and it is not ready to use.** It doesn't beat runs-only tackles for loss (I1239), it doesn't lower WAR's weekly error (I1240), and the missed-games check can't say either way.
- **It can barely tell one man from another.** A planted effect comes back at about 12% from one season and 22% to 27% from three.
- **It repeats less than tackles for loss:** 0.15 next season against 0.29.
- **It does see what you described, on your two names.** Reader is high on it and low on tackles for loss. Bolton is the reverse. That is a look at two players, not evidence.
- **Swapping the runs-only VOE value into WAR changes nothing** (gate +0.069 before and after).

"Run value" here: how much less often runs succeed than the down, distance and yard line expect while he is on the field, holding the other 21 players fixed, pulled hard toward his position's average. Success is 40% of the yards to go on first down, half on second, all on third and fourth. "V1" is the plain fix: tackles for loss on runs only.

## Reproduced first
| | Published | Rebuilt |
|---|---|---|
| WAR weekly gate (partial r beyond VOE) | +0.069 | +0.069 (+0.049 to +0.087) |
| VOE defense test, 2019-2024 | +6.14% | +6.14% (+2.27 to +10.19); runs only +4.56% |

**Run plays:** 122,448. Of them 7,729 scrambles (6.3%) and 1,555 QB sneaks (1.3%, my rule: a quarterback, not a dropback, 2 or fewer to go, middle). Kneels: none (nflverse files them apart).

**Chosen from earlier seasons:** three seasons pooled from 2018 on (2016 and 2017: one), penalty 1,000 (2,000 for 2016-17).

## The planted check
Made-up results on the real 2023 lineups, with a known effect.

| | One season | Three seasons |
|---|---|---|
| One man, 5 points less run success: share recovered, high-snap linemen | 12% | 27% |
| ... rotating linemen (35% to 50% of run snaps) | 12% | 22% |
| Spread of a value with nothing planted, as a share of that effect | 8% | 11% to 12% |
| Everyone has an effect: correlation of value with truth, high-snap linemen | 0.53 | 0.73 |
| ... rotating linemen | 0.43 | 0.54 |
| Closest pair, plant on one: he gets / partner gets | 12% / 6% | 24% / 4% |

(The closest pair shared 303 run snaps, 97% of one man's season.) The fit finds effects and finds nothing where nothing is planted, but shrinks them by 4 to 8 times. So the sizes below are small on purpose and only their order means much.

## I1239: against runs-only tackles for loss, next season's run result
Gain over last season's rate alone, in percent of squared error (90% range, teams resampled).

| Target, seasons | Run value (success) | V1 | Run value minus V1 |
|---|---|---|---|
| **Success allowed, 2019-2024 (decides)** | **-3.06 (-17.05 to +9.89)** | +3.60 (+0.21 to +6.35) | **-6.66 (-21.51 to +7.02)** |
| Success allowed, 2017-2018 | -1.03 (-7.45 to +6.02) | -3.69 (-11.27 to +6.15) | +2.65 (-8.15 to +11.14) |
| EPA a run, 2019-2024 | +3.13 (+0.16 to +5.99) | +0.01 (-2.18 to +1.83) | +3.11 (-0.65 to +7.25) |
| EPA a run, 2017-2018 | -3.31 (-8.97 to +1.78) | -4.44 (-10.83 to +2.09) | +1.12 (-5.32 to +7.30) |

**Fails.** The run value built on EPA is worse on both targets (against V1 on success: -4.60, -8.05 to -0.41). Without scrambles: -6.84 (-21.81 to +6.59), the same answer.

**Planted:** with 0.2 sd of the outcome planted per sd of the value's sum, the test shows +12.27 (-0.15 to +23.48). It finds it, only just: this test is too noisy to rule out a modest gain.

**Why the range is so wide (added after the result).**
- The value summed over a roster is mostly last season's team rate again: correlation 0.63 to 0.94 by season (V1: 0.15 to 0.54).
- The 2019 forecast is fit on only 64 team-seasons, and with two near-copies it took wild weights. 2019 alone is -44%.
- Without 2019: +5.60 (-1.48 to +12.68), and against V1 +0.96 (-7.47 to +10.07). With weights fit on all other seasons: +0.87 (-6.01 to +8.16) against V1. **So at best it ties V1.** These don't replace the decision above.

## I1240: WAR's weekly forecast, 2018-2024
Squared error removed by adding last season's run value, beside VOE and gate WAR.

| | Both sides (decides) | Defense only | Partial r |
|---|---|---|---|
| Success value | **-0.029% (-0.217 to +0.160)** | -0.222% (-0.586 to +0.136) | +0.014 (-0.006 to +0.035) |
| ... one season | -0.042% (-0.203 to +0.127) | -0.189% | +0.006 |
| ... three seasons | -0.040% (-0.229 to +0.144) | -0.248% | +0.015 |
| EPA value | -0.063% (-0.279 to +0.158) | -0.180% (-0.353 to -0.013) | +0.012 |

**Fails.** By season: 2018 +0.00, 2019 -0.15, 2020 +0.15, 2021 -0.25, 2022 +0.08, 2023 -0.06, 2024 +0.06. A planted 0.1 sd is found (+1.35%, partial r +0.113).

**Second outcome, the defense's run success in that game:**

| | Squared error removed | Partial r |
|---|---|---|
| Success value | -0.155% (-0.796 to +0.476) | **+0.048 (+0.020 to +0.074)** |
| EPA value | -0.666% (-1.301 to -0.075) | +0.009 (-0.018 to +0.035) |
| V1 (added after) | not run | +0.050 (+0.020 to +0.082) |

The value goes with next-game run success, but a forecast using only earlier seasons doesn't improve, and V1 goes with it just as much. The success value adds +0.041 (+0.013 to +0.066) beside V1 (also added after).

**Runs-only VOE value in the gate:** gate WAR beyond VOE +0.069 (+0.049 to +0.087), VOE itself +0.044 against +0.045, squared error removed by the fix -0.000% (-0.008 to +0.008).

## The causal check: a regular front defender misses a game
681 missed games of DL and LB regulars (60%+ of snaps) who had a value from the season before, 2017-2024. Slope 1 would mean runs succeed more by exactly what his value says; 0, that it says nothing.

| Value | Real slope | Made-up dates | Real less made-up |
|---|---|---|---|
| **Success, chosen** | +1.32 (-0.22 to +2.73) | -0.24 | **+1.56 (-0.22 to +3.18)** |
| Success, one season | +0.51 (-1.87 to +2.65) | -0.36 | +0.87 (-1.95 to +3.42) |
| EPA, chosen | +0.86 (-0.59 to +2.27) | -0.20 | +1.06 (-0.59 to +2.67) |

**Can't say.** The range holds both 0 and 1. With no value at all, the defense's run result is 0.6 points worse when a regular front man is out (-1.4 to +0.2, net of made-up dates): also not clear. The predicted change is tiny (0.4 points of success a run) beside one game's noise. The war build's placebo (the game before) gives +1.72 (-0.48 to +3.62) for the chosen value, and +2.07 (+0.02 to +3.76) for the EPA one.

## Is it the player's or the team's?
**Share of a season's spread that lies between teams** (teams shuffled, 95th percentile), 200+ run snaps:

| | DL | LB | DB |
|---|---|---|---|
| Success value, one season | 48% (42%) | 51% (45%) | 54% (29%) |
| Success value, three seasons (chosen) | 40% (42%) | 41% (46%) | 39% (30%) |
| EPA value, one season | 55% (42%) | 61% (46%) | 64% (30%) |
| V1 | 37% (42%) | 36% (46%) | 20% (30%) |

For linemen and linebackers, a little of the spread is the team's beyond chance; for defensive backs, much more. The team's share of the **sum** is larger (see I1239). Teammates are hard to split: the closest same-position partner is on the field for a median 74% of a lineman's run snaps, 85% of a linebacker's, 96% of a defensive back's.

**Repeats next season** (correlation, 200+ run snaps in both, 90% range):

| | All | Stayed | Moved |
|---|---|---|---|
| Run value, one season | +0.15 (+0.11 to +0.19) | +0.15 | +0.13 (+0.05 to +0.22), 345 |
| ... DL | +0.16 | +0.15 | +0.17 (+0.00 to +0.31), 93 |
| ... LB | +0.15 | +0.16 | +0.14 (-0.03 to +0.31), 93 |
| ... DB | +0.11 | +0.13 | +0.08 (-0.07 to +0.22), 159 |
| V1 | +0.29 (+0.24 to +0.35) | +0.30 | +0.22 (+0.13 to +0.31) |
| ... DL | +0.28 | +0.29 | +0.08 (-0.10 to +0.24) |
| ... LB | +0.29 | +0.28 | +0.31 |
| ... DB | +0.32 | +0.33 | +0.27 |

The three-season value's own repeat isn't shown (its windows overlap). The run value and V1 barely agree (r 0.09 to 0.14): they measure different things.

## Reader, Bolton and Williams (a look; it picks nothing)
Percentile within position group, 200+ run snaps.

| D.J. Reader | 2016 | 2017 | 2018 | 2019 | 2021 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| Run value (chosen) | 78 | 62 | 86 | 95 | 99 | 74 | 92 |
| ... one season | 78 | 62 | 88 | 99 | 63 | 43 | 95 |
| Tackles for loss | 31 | 7 | 32 | 44 | 23 | 26 | 37 |

(2020 and 2022: under 200 run snaps.)

| Nick Bolton | 2021 | 2022 | 2024 |
|---|---|---|---|
| Run value (chosen) | 68 | 70 | 46 |
| ... one season | 53 | 29 | 84 |
| Tackles for loss | 100 | 88 | 87 |

(2023: under 200.)

**Quinnen Williams** was added after the results (the strategy chat, passing on that the CEO named him as Reader's opposite: tackles for loss, but poor against the run).

| Quinnen Williams | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Run value (chosen, success) | 97 | 96 | 66 | 48 | 50 |
| ... one season | 96 | 44 | 18 | 91 | 29 |
| ... EPA value | 85 | 89 | 24 | 32 | 8 |
| Tackles for loss | 88 | 67 | 55 | 88 | 70 |

(2019: under 200.) **Mixed.** On the main value he was high in 2020-2021 and average in 2023-2024, not poor. On the EPA value he is low from 2022 on (24, 32, 8). The one-season value swings from 18 to 91, which is the reader's noise.

**Top 10, 2024** (value in points of run success a run; TFL = percentile on tackles for loss):

| # | Linemen | Value | TFL | Linebackers | Value | TFL |
|---|---|---|---|---|---|---|
| 1 | Grover Stewart, IND | 2.32 | 96 | Elandon Roberts, PIT | 2.29 | 78 |
| 2 | Harrison Phillips, MIN | 1.92 | 1 | Ernest Jones, SEA | 1.75 | 41 |
| 3 | Jonathan Bullard, MIN | 1.68 | 88 | Robert Spillane, LV | 1.71 | 82 |
| 4 | John Jenkins, LV | 1.66 | 49 | Nate Landman, ATL | 1.47 | 3 |
| 5 | DeForest Buckner, IND | 1.65 | 23 | Jahlani Tavai, NE | 1.38 | 44 |
| 6 | Zach Sieler, MIA | 1.51 | 55 | Jordan Hicks, CLE | 1.26 | 31 |
| 7 | Malcolm Roach, DEN | 1.50 | 68 | Yaya Diaby, TB | 1.15 | 100 |
| 8 | Greg Rousseau, BUF | 1.39 | 100 | T.J. Watt, PIT | 1.07 | 99 |
| 9 | Micheal Clemons, NYJ | 1.37 | 2 | Lavonte David, TB | 1.02 | 16 |
| 10 | D.J. Reader, DET | 1.36 | 37 | Darius Muasau, NYG | 1.02 | 63 |

Teammates come in pairs (Stewart and Buckner, Phillips and Bullard), which is what the planted check warns of.

## Claude's odds against the results
| | Odds | Middle (80% range) | Result |
|---|---|---|---|
| I1239 | 30% | +0.5 points (-2 to +3.5) | failed; -6.7, outside the range |
| I1240 | 15% | +0.05% (-0.1 to +0.25) | failed; -0.03%, inside |

## The case against
1. **The I1239 test may be unfair to the run value.** A sum that repeats the team rate makes the two-column fit unstable on 64 rows. A shrunk fit might have tied V1. That would still not be a win.
2. **The I1240 and causal nulls are weak evidence.** The value recovers a small share of a man's effect, so a real but modest effect of good run defenders would look like this.
3. **The success standard is coarse.** A 3-yard gain on 2nd and 10 and a 6-yard loss both count as one failure.
4. **The penalty was chosen to predict plays, not players.** A lighter one would keep more of the man and more noise; not tried, so it isn't chosen after the fact.
5. **Three names prove little.** They were picked for what is thought of them; Bolton doesn't rank high on the value, and Williams isn't low on the main one.

## Not checked, or couldn't
- No film: nothing shows who broke the blocking. Box counts and run gaps were not used, nor was the opponent adjusted for in the causal check beyond the fit itself.
- The 2025 vault was not opened. H355 was not tested.
- 2016's expected success is fit on 2016 itself (it feeds only 2016 values).
- The second outcome's defense-only rows have no earlier-seasons check of their own.
- Link with the pass-rush value: not computed (the rules ask it of the VOE versions).

## Seen in passing (not fixed)
The published roster sum (`pcf.experts.voe.rct.roster_sum`) counts distinct `play_id` as a team's snaps. Play ids repeat across games, so the count is low: median 912 against 1,024 real. Every player's share is inflated, by different amounts by team. It was kept here so both sides of I1239 match the published test.

## Technical calls, for veto
Success over expected from a small tree model on down, distance and yard line, earlier seasons only; war's ridge plus-minus unchanged, centred by group; shrinkage and horizon chosen by next-season play error; random played games as the placebo; regulars at war's 60% threshold.

## To rerun
From `pcf/`, with `PYTHONPATH="src;projects/war/run_value;projects/player-or-team"`: `rv_values.py succ`, `rv_values.py epa`, `rv_values.py report`, `rv_planted.py 1` and `3`, `rv_yardstick.py`, `rv_gate.py`, `rv_causal.py`, `rv_players.py`, `rv_diagnose.py`. Values are saved in `data/interim/war_run_value/`.
