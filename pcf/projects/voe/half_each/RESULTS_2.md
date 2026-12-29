# VOE version 4, second try: half each, the average quarterback at zero (2026-12-29)

**It passes its gates: no worse shown, and a pass is paid once.** It is not shown to be better than version 3 on the seasons that gate it. **Registered as VOE version 4 on 2026-12-29** (run `58c3a11cf3ff476eafdaf7abafe5bfc7`), after the CEO's "Yes you may merge"; WAR stays on version 3.

On the roster-change test (can last season's player values, added up over this season's roster, forecast the team?) offense goes from **+11.94% to +12.31%** on 2019-2024: +0.37 points (90% −1.29 to +2.06), a tie. **This was not a fresh test:** a look after the first try's failure had already come close to it. On 2017-2018 it is higher by +4.97 points (+2.04 to +8.20), a range that clears zero, but that is two seasons on the side reading.

Half each itself was never shown to be better than another share.

## The version
A targeted pass is split half and half; receivers' values are the [first try's](RESULTS.md). For each season, the average passer credit a chance over quarterbacks' chances (m) comes off every passer chance before shrinking. Code: `src/pcf/experts/voe/half_each_zero.py`, with tests. The rules and odds are in [`RULES_2.md`](RULES_2.md), committed first.

**The books.** The two halves still add to the play (156,659 passes, gap 0). The amount taken off is a separate line, **paid to nobody**. m is below zero every season, so every passer chance gets this much back:

| Season | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|---|
| Added to each passer chance (points) | 0.037 | 0.078 | 0.062 | 0.077 | 0.060 | 0.082 | 0.099 | 0.103 | 0.081 |
| Over all passer chances (points) | +718 | +1,460 | +1,175 | +1,464 | +1,147 | +1,625 | +1,907 | +2,028 | +1,551 |

It is not small: the whole season's targeted passes are worth +1,700 to +2,800 points.

## The gates
| Check | Result |
|---|---|
| 1. The books | **Passes** |
| 2. Carry, passers | **Passes**, as a tie. Team to team 0.082 → 0.094 (−0.10 to +0.11); game to game 0.474 → 0.487 (−0.02 to +0.04). Receivers identical |
| 3. Roster-change test | **Passes** (above). Offense better in 2 of 6 seasons (2021, 2024), worse in 4, most in 2019 (+0.1 against +2.9) |
| Walk-forward | Clean: passer values before each season, rebuilt from earlier plays only, equal the ones used |
| Version 3, its run, its caches | Rebuilt equal to `dbad2fdd`; caches byte-for-byte unchanged |

The first try's carry gain (F1726) is gone once the zero is put back.

## What it does to quarterbacks, 2024
Totals are expected points over passing, rushing and catching, pooled over three seasons. All in [`movers_2024_2.csv`](movers_2024_2.csv) and [`report_2.txt`](report_2.txt).

| # | Version 3 | This version |
|---|---|---|
| 1 | L. Jackson +151 | J. Allen +137 |
| 2 | J. Allen +148 | L. Jackson +111 |
| 3 | Goff +140 | Goff +94 |
| 4 | Purdy +91 | Mahomes +70 |
| 5 | Tagovailoa +88 | Purdy +66 |
| 6 | Hurts +81 | Tagovailoa +64 |
| 7 | Mahomes +69 | Hurts +61 |
| 8 | Love +65 | Love +60 |
| 9 | Mayfield +53 | Mayfield +47 |
| 10 | Burrow +51 | Herbert +40 |

- **Falls:** passers whose throws gained most, since they now keep half: Goff −46, Jackson −40, Purdy −26, Tagovailoa −24, Darnold −21 (12th → 20th).
- **Rises:** passers whose throws lost or gained little: Young +37, M. Jones +35, Rodgers +29, Howell +28, Lawrence +24 (47th → 19th), Rush +18 (58th → 29th).
- **Football check:** no man in either top 10 had under 200 pass plays in 2024 (the first try had 3).
- **The other positions** are as in the first try: receivers' and tight ends' totals are half of version 3's and keep their order; backs move a little. Beside quarterbacks, receivers now look smaller: St. Brown +54 against Allen's +137 (version 3: +108 against +148).
- **Replacement level** (check 5) sits about 0.07 to 0.10 points a target below the average passer.

## The fresh check: quarterback changes inside a season
159 team-seasons with two or more starting quarterbacks (2017-2024, 387 stints). Within a team-season, does the gap in the starters' values from earlier seasons go with the gap in the offense's points a dropback, opponent held? [`qb_change.py`](qb_change.py), planted first ([`qb_change_plant.txt`](qb_change_plant.txt)), then [`qb_change.txt`](qb_change.txt).

| Version | Slope, all (90%) | Slope, every starter has a past value |
|---|---|---|
| 3 | +0.48 (+0.19 to +0.77) | +0.37 (+0.02 to +0.70) |
| 4, first try | −0.28 (−0.76 to +0.18) | +0.00 (−0.59 to +0.59) |
| 4, this version | +0.80 (+0.33 to +1.28) | +0.63 (+0.05 to +1.19) |

A slope of 1 means a gap of 0.10 points of value goes with 0.10 points of offense.

- **The gap says something** under version 3 and under this version, and not (no range above zero) under the first try.
- **Which of the two says it better: can't see it.** A real difference of the expected size would be found 12% of the time (this against 3), so it stays closed. The walk-forward gains printed beside each slope (+1.4% and +2.1%) are no evidence either way.
- **Starters with no past value** (74 of 387 stints), where the zero matters most: **can't see it** (59.5%, just under the 60% line). Not opened.
- A likely reading of the first try's flat slope, not tested: without the zero, a low-volume passer sits near 0 and a high-volume one below it, so the gap mixes up skill with how much he has thrown.

## The case against
- **The pass on 2019-2024 was close to known** before the rules were written. It can't count as evidence.
- **The zero is an accounting line paid to nobody,** worth 700 to 2,000 points a season. A completed pass's two published values now come to the play plus about 0.08.
- It is one of several versions tried on the same seasons; the 2017-2018 and slope results are readings, not proof that it beats version 3.
- The roster test's column weights for 2017-2018 are fit on other seasons, later ones included.
- The separate rebuild ([`check_2.py`](check_2.py), [`check_2.txt`](check_2.txt)) matches every deciding number, but was written by the same session on the same caches.

## Odds against results (Claude)
Check 1 (99%) and 2 (90%) passed; check 3 not stopped (80%). Its middle was guessed at −0.8 (80% −2.0 to +0.3) and came in at **+0.37, above the range**. Two or fewer low-volume quarterbacks in the top 10 (80%): 0. Planted A found (90%): yes. Planted B (15%): 12%. The gap says something under this version (85%): yes. "This version's gain above version 3's" (45%) is not scored: that answer stayed closed.

## Open
As in the first try: drops 85/15, lost fumbles, and pass interference and throwaways charged to a receiver. Shrunk values still don't add up to the play.
