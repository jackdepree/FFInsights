# Results: VOE's pass rush (`voe/pass_rush`, I1982 to I1986)

**Date:** 2026-12-31 · **Brief:** [BRIEF.md](BRIEF.md) · **Rules and odds:** [RULES.md](RULES.md) ·
**Calls:** [0167](../../../docs/decisions/0167-voe-pass-rush-test.md) · **Versions tried:** v4 and four ·
**No MLflow run, nothing saved to the model, nothing shipped.**

## The answer

**Should VOE pay rushers for pressures?** It helps with one thing and has not been shown to help with
the thing that matters most. **No version wins, so there is no candidate version 5.**

- The best version pays a rusher **half for his sacks and hits, half for his pressures** (`plain`).
- **It follows a rusher to his new team better, in his own numbers.** For men who changed teams, last
  season's rating lines up with this season's pressure and hit rates at 0.44, against 0.38 for VOE
  today (1 would be perfect, 0 no link). Better in 5 of 6 seasons.
- **It does not tell us better what he is worth to the new team.** Whether his new defense pressures
  more and allows less with him on the field than off it: 0.099 against 0.100. A dead tie, and both
  links are weak.
- **When a man sits out part of a game,** both ratings size the drop in his team's pressure the same.
- **Next season's team defense** leans a little its way, but that test cannot see a change this small.
- **2025 did not repeat the movers' gain:** 0.55 against 0.58. Only 37 men, so it neither confirms
  nor overturns.
- **Paying pressures alone is worse.** A sack or a hit says something a pressure count does not.
- **Adjusting for how many rushers were sent, or how long the quarterbacks held the ball, changes
  almost nothing.** We only have each man's pressures by game, not by play.
- **The play lab's first test gave no verdict.** A rerun did: half and half beats pressures alone there
  only if finishing is a big skill, which real rushers show only faintly ([below](#the-lab-again-with-finishing-as-a-skill-i2000)).

The rules asked for a winner to be ahead on **both** movers' tests. `plain` is behind by 0.001 on the
second. That is a tie, and ties go to the simpler version: VOE stays at version 4. `plain` is kept
on record as a real gain in carrying a man's rates, of unknown worth.

## The numbers
Ratings from season S, outcomes S+1, 2019-2024. 967 pairs, 241 movers. Ranges are 90%, resampling
whole teams. Correlations unless said.

### Each version
| Test | v4 (today) | `plain` | `press` | `press_n` | `press_n_hold` |
|---|---|---|---|---|---|
| A: movers, own rates | 0.376 | **0.436** | 0.414 | 0.435 | 0.436 |
| B: movers, new team on less off | 0.100 | 0.099 | 0.066 | 0.096 | 0.098 |
| G: game to game, movers | 0.140 | **0.161** | 0.148 | 0.160 | 0.161 |
| G: game to game, all men | 0.213 | 0.229 | 0.227 | 0.228 | 0.228 |
| A: all men | 0.501 | 0.544 | 0.538 | 0.540 | 0.541 |
| A: stayers | 0.532 | 0.571 | 0.568 | 0.567 | 0.567 |
| C: next defense, points less error | 4.63 | 5.49 | 5.30 | 5.39 | 5.45 |
| D: points of pressure when he sits, per spread | 1.66 | 1.66 | 1.55 | 1.65 | 1.66 |

`press`: pressures alone. `press_n`: `plain` adjusted for rushers sent. `press_n_hold`: also for the
passers' usual hold time.

### Each step against the simpler one
| Step | A | B | G, movers | C (points) | Kept? |
|---|---|---|---|---|---|
| `plain` less v4 (I1982) | +0.060 (+0.020 to +0.096) | -0.001 (-0.032 to +0.028) | +0.020 (+0.006 to +0.034) | +0.86 (-1.00 to +2.49) | yes |
| `press` less `plain` (I1983) | -0.022 (-0.050 to +0.005) | -0.034 (-0.059 to -0.010) | -0.013 (-0.026 to -0.001) | -0.19 (-1.67 to +1.16) | no |
| `press_n` less `plain` (I1984) | -0.001 (-0.007 to +0.005) | -0.004 (-0.010 to +0.002) | -0.001 (-0.003 to +0.001) | -0.10 (-0.65 to +0.45) | no |
| `press_n_hold` less `plain` (I1985) | +0.000 (-0.007 to +0.007) | -0.002 (-0.008 to +0.005) | +0.000 (-0.002 to +0.002) | -0.04 (-0.55 to +0.51) | no |

Same-game sitting (D), each less v4: `plain` 0.00 (-0.08 to +0.08), `press` -0.11 (-0.24 to +0.03),
`press_n` -0.01, `press_n_hold` 0.00 (both ±0.08).

`plain` less v4 on A, split by outcome: next hit-or-sack rate 0.356 to 0.419, next pressure rate
0.396 to 0.454. On B: team pressure 0.138 to 0.148, team points saved 0.062 to 0.050.
Shrink at 150, 300 and 600 snaps (checked after the choice): +0.056, +0.060, +0.063.

### `plain` less v4, by outcome season
| | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|
| A, movers | -0.022 | +0.083 | +0.083 | +0.144 | +0.050 | +0.036 |
| B, movers | +0.022 | +0.013 | -0.094 | -0.020 | +0.038 | +0.005 |
| G, movers | -0.020 | +0.035 | +0.026 | +0.054 | +0.016 | +0.021 |
| C, points | -0.25 | +3.05 | -1.33 | -1.69 | -0.93 | +3.76 |
| D, points a spread | +0.10 | -0.04 | -0.05 | +0.02 | +0.07 | -0.15 |

C is ahead in only 2 of 6 seasons.

### 2025, Weeks 1-16 (one look, recipe committed first; a second look at these movers' rates)
| Test | rows | v4 | `plain` | `plain` less v4 |
|---|---|---|---|---|
| A: movers, own rates | 37 | 0.583 | 0.550 | -0.033 (-0.120 to +0.046) |
| A: all men | 145 | 0.539 | 0.595 | +0.056 (+0.019 to +0.090) |
| B: movers, new team on less off | 37 | 0.208 | 0.163 | -0.045 (-0.132 to +0.072) |

### The lab test (I1986)
| Check | Result | Verdict |
|---|---|---|
| 1: one strong rusher raises his team's pressure | edge +10.4 points, interior +2.5, in all 30 settings | passed |
| 2: equal rushers, odd plays against even, within 0.10 of zero | five of six within; interior sacks -0.13 | **failed** |

Check 2 was badly designed, by me: all 30 settings use the same random draws, so averaging them did
not shrink the luck, and one reading across 64 men swings about ±0.12. I did not redraw and try
again, because the rule said stop. So the lab has said nothing either way about which credit ranks
rushers best, and nothing from it went into VOE.

## The lab again, with finishing as a skill (I2000)
Run after the above, on the strategy chat's call, because the first lab test stopped at a weak check.
Rules and odds first: [RULES_LAB2.md](RULES_LAB2.md). Simulator only; no number here is in VOE.

**The answer.** Paying half for sacks ranks rushers better than pressures alone **only if finishing
is a big skill, and only because a sack is worth about seven pressures that don't get home.**
- **Everyone finishes alike:** pressures alone ranks them a little better, but not in every setting.
- **A modest difference between men:** half and half leans ahead. Not settled.
- **A large difference:** half and half ranks them clearly better.
- **Real rushers show little finishing skill.** How often a man turns pressure into a sack barely
  carries from his odd games to his even ones in the same season (0.07 edge, 0.06 interior). That
  looks like the equal or modest lab, not the large one.
- **So the lab does not explain the real result.** On real movers, pressures alone did worse than
  half and half. Either something in hits and sacks matters that this lab lacks, or the pressure
  charting is noisy next to hard counts, or finishing is bigger than one season shows.

The lab as built had no finishing skill at all: a free rusher within reach gets the sack on one
chance (`ps`) shared by every man. The three arms add it from outside.

| Arm (two men in three finish, at `ps` 0.4) | sacks | pressures | half and half | half and half less pressures | ahead in |
|---|---|---|---|---|---|
| equal (all 40%) | 0.207 | 0.340 | 0.316 | -0.044 (-0.197 to +0.099) | 6 of 30 |
| modest (29 to 52%) | 0.347 | 0.337 | 0.393 | +0.029 (-0.203 to +0.318) | 20 of 30 |
| large (20 to 64%) | 0.509 | 0.333 | 0.536 | +0.192 (-0.103 to +0.518) | 27 of 30 |

Rank correlation with what the man adds, edge and interior averaged, middle of 30 settings; the range
is the lowest to highest setting, not a 90% range.

| | edge: ahead in | interior: ahead in | sacks per pressure, odd against even (edge, interior) |
|---|---|---|---|
| equal | 9 of 30 | 5 of 30 | 0.04, 0.08 |
| modest | 22 of 30 | 16 of 30 | 0.17, 0.11 |
| large | 29 of 30 | 24 of 30 | 0.39, 0.27 |
| real, 2018-2024 ([real_finish.txt](real_finish.txt)) | | | 0.07, 0.06 |

The real figure is rough: PFR charts pressures differently, and a real rusher has about half as many
a season as a lab man (my estimate, made afterwards), which pulls his figure down.

**Checks** ([lab2_checks.txt](lab2_checks.txt)): both passed. One strong man raised team pressure in
30 of 30 settings (edge +10.4 points, interior +2.3); all six equal-men readings were inside 0.061.

**The case against**
- It is a simulator, and its pressure timing is wrong. It has no quarterback hits, and only the first
  man to pressure gets credit.
- **The interior truth is weak:** the two halves of its own run agree at only 0.27 to 0.41 (edge 0.81
  to 0.88). Read the edge row.
- **The price of a sack decides it.** Price a sack as one pressure and half and half is ahead in only
  9 or 10 of 30 settings in every arm, large included.
- How big finishing would be in real men is not something the arms can tell.

**For VOE:** nothing changes. It agrees that pressures belong beside sacks (half and half beat sacks
alone in 29 of 30 settings with equal finishing, 18 to 29 of 30 across the arms). It says the worth
of the sack half depends on finishing being a skill, which real seasons so far show only faintly.

**Against the odds:** checks pass (70%) yes; pressures clearly better with equal finishing (70%) no,
it only leaned; half and half clearly better when modest (20%) no, when large (60%) yes.

## The case against `plain`
- **Part of the gain is a stat forecasting itself.** `plain` holds pressures, and half of test A's
  outcome is next season's pressures. Against that: it also forecasts hits and sacks better than v4,
  which is built from them.
- **The test that isn't the same stat shows nothing** (B), and so does the causal one (D).
- **2025 movers went the other way.**
- **The next-defense lean (+0.86 points) comes from two seasons** of six.
- **It adds a source** (Pro Football Reference's pressure counts, by game, charted by hand) that VOE
  does not use now.

## What could not be seen
Made-up effects planted on the real rows, before any result ([`planted.txt`](planted.txt),
[`causal_planted.txt`](causal_planted.txt)):

| Test | What it finds | What it misses |
|---|---|---|
| A, movers | a gain of 0.05 (80%); 0.02 only 34% | gains of 0.02 or less for `plain` |
| B, movers | 0.05 (70%); 0.02 only 28% | the same, worse |
| G, movers | 0.02 (95% or more) | little |
| C, next defense | 4 points only 27% | **almost everything**: "can't see", not "no effect" |
| D, sitting | a gap of 0.2 points of pressure (81 to 99%); 0.1 only 33 to 70% | gaps under 0.1 |

For the two adjustments, the planted checks said a 0.02 gain would always be found, but that assumed
the adjustment moved ratings in a useful direction. It barely moves them (they agree at 0.999).

## Against the odds
| Claim | Odds | Happened |
|---|---|---|
| `plain` ahead of v4 on A, range above 0 | 80% | yes, +0.060 (middle guess +0.055) |
| `plain` ahead on B by the point | 60% | no, -0.001 |
| `plain` ahead on G, range above 0 | 60% | yes, +0.020 (guess +0.020) |
| `plain` ahead on C by the point | 35% | yes, +0.86 |
| `plain` better at sizing the sitting drop | 60% | no, 0.00 |
| `press` ahead of `plain` on A | 35% | no |
| Rushers-sent adjustment helps | 25% | no |
| Hold-time adjustment helps | 20% | no (+0.000) |
| Some version wins | 45% | no |
| Chosen version ahead on 2025 movers | 50% | no, -0.033 |
| Lab checks pass | 45% | no |

## For a later project
| # | Takeaway |
|---|---|
| F1950 | Counting pressures beside hits and sacks carries a rusher's rates to a new team better; not shown to carry value |
| F1951 | Pressures alone carry worse than pressures with hits and sacks |
| F1952 | Game-mix adjustments for rushers sent and hold time do nothing |
| F1953 | A spread of VOE rating is 1.7 points of team pressure when the man sits, and pressure versions size it no better |
| F1954 | The next-season defense test can't see a change of pass-rush credit |
| F1955 | In the lab, half sacks beats pressures alone only if finishing is a big skill |
| F1956 | A real rusher's sacks per pressure barely repeats within a season |

## Checks on the work
- v4 as rebuilt here matches the saved run's values exactly (8,859 rows).
- A second program, written apart and from the raw files ([`rebuild.py`](rebuild.py),
  [`rebuild.txt`](rebuild.txt)), gets the same 967 pairs, 241 movers and A values (0.376, 0.436, 0.414).
- Shuffled ratings read zero on A, B and G, and add nothing on C.
- RULES.md counted 966 pairs; the code has 967.

## Running it
From `pcf/`, with `PYTHONPATH=src` and `PCF_DATA_DIR`: [`core.py`](core.py) (tables),
[`planted.py`](planted.py), [`lab_run.sh`](lab_run.sh), [`steps.py`](steps.py) `<new> <simpler> <base>`,
[`causal.py`](causal.py), [`shrink.py`](shrink.py), [`confirm.py`](confirm.py),
[`rebuild.py`](rebuild.py); [`lab2_run.sh`](lab2_run.sh) `checks|arms`, [`price.py`](price.py),
[`real_finish.py`](real_finish.py).
