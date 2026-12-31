# I1674: one pass-rush rating from VOE's and WAR's. Results

2026-12-29. Rules and odds first ([`RULES.md`](RULES.md)), the 2025 recipe committed before the one
2025 read ([`CONFIRM.md`](CONFIRM.md)). Edge and interior rushers, 150+ pass snaps both seasons,
ratings from season S against season S+1's **hit-or-sack plays and PFR pressures a pass snap**
(the number below is the mean of those two correlations; higher is better).

## The answer, on one page

**No. One rating from both does not follow a rusher to his next team better than VOE alone, and last
season's plain pressure and hit rates follow him better than either rating or both.**

| Movers (changed teams) | Seasons S 2018-2023 (254 moves) | Held out: 2025 weeks 1-16 (40 moves) |
|---|---|---|
| **Plain stats:** last season's pressure and hit rate, pulled to the position average | **0.449** | 0.589 |
| VOE alone | 0.363 | **0.606** |
| Half VOE, half WAR | 0.344 | 0.573 |
| Weighted on past seasons (I1674's claim) | 0.339 | 0.580 |
| WAR alone | 0.308 | 0.517 |
| Plain stats with VOE and WAR on top | 0.443 | 0.547 |

- **Weighted pair minus the better rating (VOE): -0.024** (90% -0.049 to +0.001); 2025: -0.026
  (-0.061 to +0.009). The claim was +0.01.
- **Pair minus plain stats: -0.110** (-0.151 to -0.067). Plain stats led every season of the six for
  movers, game to game, and for all men (0.564 against 0.491). On 2025's 40 movers they are level with
  VOE; on 2025's 153 men they lead again (0.605 against 0.530).
- **Adding both ratings to the plain stats adds nothing** (-0.006, -0.018 to +0.006).
- **What the test could not see:** the two ratings agree at 0.91, so a half-and-half blend can beat
  either one by about 0.009 at most. A true +0.009 was found **0% of the time**, +0.02 16%, +0.04 36%
  (movers). So "no +0.01" is not something this can prove. What it does show: the pair is not ahead,
  and both ratings are well behind the plain stats, a gap large enough to see.

**Cause or goes together:** all of it is "goes together". Movers take the team out of the rating, but
teams choose whom they sign.

## In the CEO's order

| Test | VOE | WAR | Weighted pair | Plain stats | Pair minus VOE |
|---|---|---|---|---|---|
| 1. Team to team (254) | 0.363 | 0.308 | 0.339 | 0.449 | -0.024 (-0.049 to +0.001) |
| 2. Game to game, movers (3,446 games) | 0.143 | 0.118 | 0.131 | 0.177 | -0.011 (-0.023 to -0.001) |
| 2. Game to game, all (13,951 games) | 0.210 | 0.199 | 0.207 | 0.237 | -0.004 (-0.008 to +0.001) |
| 3. All men (1,011) | 0.495 | 0.480 | 0.491 | 0.564 | -0.003 (-0.015 to +0.005) |
| Stayers (757) | 0.529 | 0.525 | 0.531 | 0.594 | +0.002 (-0.012 to +0.007) |

"Game to game" means: does the season-end rating show up in each of next season's games. The ratings
exist only by season.

- **Edge and interior apart (movers):** edge VOE 0.432, WAR 0.333, pair 0.404, plain 0.507. Interior
  0.298, 0.292, 0.283, 0.392. Same order.
- **Per season, movers** (VOE / pair / plain): 2018 .45/.40/.46, 2019 .15/.12/.29, 2020 .40/.38/.50,
  2021 .32/.31/.41, 2022 .55/.55/.63, 2023 .37/.38/.45.
- **Does each rating repeat,** S against S+1: movers VOE 0.35, WAR 0.34, pair 0.35, plain 0.46;
  stayers 0.55, 0.57, 0.56, 0.62.
- **Without off-ball linebackers** (after the fact; [`sensitivity.txt`](sensitivity.txt)): pair minus
  better rating -0.012 and -0.025, pair minus plain stats -0.078 and -0.073. Same answer.

## The causal part

**Does the new team's rush improve by what the rating promised?** Team pressure rate, season to
season, on what the newcomers' ratings promised, with returners', leavers' and last season's rate held
(192 team-seasons, 359 newcomers; 1 = delivered in full).

| Rating | Slope (90%) |
|---|---|
| VOE | +0.35 (-0.27 to +0.95) |
| WAR | +0.37 (-0.28 to +1.03) |
| Weighted pair | +0.36 (-0.26 to +1.00) |
| Plain stats | +0.30 (-0.31 to +0.89) |

A full delivery would have been found about 90% of the time. No slope clears zero, so **not shown**;
the middle is about a third of the promise. The pair is no different from either rating.

**F1711 again** (each rating adds to the other when a rusher sits), pressure points a spread with the
other in ([`onoff_repeat.txt`](onoff_repeat.txt), [`onoff_2025.txt`](onoff_2025.txt)):

| Seasons | VOE | WAR | Chance of seeing 0.9 |
|---|---|---|---|
| 2018-2024 (the first test, reproduced) | +0.92 (0.25 to 1.59) | +0.88 (0.22 to 1.54) | 72%, 80% |
| Odd only | +1.04 (-0.02 to 2.10) | +0.42 (-0.62 to 1.47) | 47%, 32% |
| Even only | +0.92 (0.04 to 1.79) | +1.13 (0.29 to 1.96) | 50%, 60% |
| 2025 weeks 1-16 | +2.44 (0.39 to 4.49) | -1.41 (-3.46 to 0.65) | 11%, 6% |

**It did not repeat cleanly.** The halves lean the same way but are too small to tell, and 2025 puts
it all on VOE. Treat F1711 as unconfirmed.

## Where the two disagree

The fifth of rushers they differ most on (203 of 1,011).

- **The lower rating was nearer, both ways.** When VOE was the higher (104 men): VOE said +1.06 (in
  spreads), WAR +0.32, next season was +0.31. When WAR was higher (99): WAR +0.84, VOE +0.08, next
  season +0.11. Whichever one stuck out was mostly wrong.
- **Sacks against hurries:** no difference in who was right. VOE does rate sack-heavy men higher than
  WAR does (the gap goes with the sack share, +0.33).
- **Stars against role players:** on men with fewer snaps WAR's order was as good or better (0.48
  against VOE's 0.33); on full-time men VOE's (0.59 against 0.46).
- **Good secondary behind him:** WAR rates a rusher higher when his team's defensive backs rate higher
  (the gap goes with them at -0.25). It did not change who was right. This is what a plus-minus that
  can't fully split front from coverage would do; "goes together", not shown to be the cause.

**Names for the CEO's eye** (rank within his group that season; 1 is best; "next" is next season's
hit and pressure rate):

| Rusher, season | VOE | WAR | Plain stats | Next | Nearer |
|---|---|---|---|---|---|
| Bruce Irvin 2018, Raiders to Panthers | 8 | 58 | 34 | 21 of 80 | VOE |
| Jamie Collins 2019, Patriots to Lions | 56 | 14 | 75 | 80 of 82 | VOE |
| Carl Nassib 2018, Buccaneers | 20 | 69 | 27 | 61 of 80 | WAR |
| Chandler Jones 2019, Cardinals | 15 | 52 | 24 | 27 of 82 | VOE |
| Alex Highsmith 2022, Steelers | 12 | 44 | 37 | 46 of 83 | WAR |
| Denico Autry 2023, Titans to Texans | 9 | 38 | 22 | 32 of 88 | WAR |
| Haason Reddick 2020, Cardinals to Panthers | 12 | 33 | 29 | 25 of 76 | WAR |
| Markus Golden 2018, Cardinals to Giants | 51 | 23 | 49 | 10 of 80 | WAR, and neither near |
| Leonard Williams 2019, Jets to Giants | 25 | 12 | 14 | 3 of 83 | WAR, then plain stats |
| Clay Matthews 2018, Packers to Rams | 49 | 73 | 60 | 22 of 80 | VOE, and neither near |
| Aaron Donald 2018, Rams | 1 | 1 | 1 | 3 of 90 | all three |

The full lists are in [`disagree.txt`](disagree.txt). They were picked after the fact.

## The case against

1. **The plain stats play at home.** The outcome is hit and pressure rates, and the bar is last
   season's hit and pressure rates. VOE and WAR price value (a sack is worth more than a hurry), so
   they could follow a man's *value* better than these two counts do. That was not tested: there is
   no outside measure of a rusher's value that neither model made.
2. **WAR's number is his whole defense,** run plays too, as saved. A pass-only WAR might do better.
3. **The position rule let some off-ball linebackers in** (Barr, Bradham, Collins). The rerun
   without them says the same, but it was chosen after the results.
4. **Movers are few** (254, about 40 a season) and the test is blind at the size claimed.
5. **The pair's weights for 2018** were fitted on 164 rushers from one season pair and put most of the
   weight on WAR. Later seasons' weights were stable (VOE 0.30 to 0.35, WAR 0.18 to 0.24).

## Misses

- I1674 said 30%, middle +0.01 (80% -0.01 to +0.04). It came in at -0.024, below the range.
- Game to game (-0.011) and all men (-0.003) were below their ranges too: a blend of two near-copies
  was expected to add a little and did not. Weights learned on all men did not suit movers.
- The pair on top of the plain stats (35%), the new team's rush (20%), F1711 in both halves (35%),
  2025's pair above VOE (55%) and 2025's on/off (30%): all missed.

## What shipping would change

**Nothing ships; no package code.** If something needs "how hard will this rusher hit the passer next
season", especially after a move, use his pulled pressure and hit rates, not a VOE-WAR blend. What
this says to the two models: their pass-rush numbers lose to two counts at forecasting those counts
(F1128 had found pressures add to VOE; here the counts alone do as well as counts plus ratings).

**Open for the CEO:** is a rusher's rating for forecasting what he will do (rates) or for saying what
it was worth? This test answers only the first.

## Checks

- [`planted.txt`](planted.txt): finds nothing when nothing is planted (0 to 1%).
- [`rebuild.txt`](rebuild.txt): separate code, pass snaps from participation's own lists. All deciding
  correlations match to 0.001 (2025 from the table the one read saved).
- [`onoff_new.py`](onoff_new.py) on 2024 reproduced war/onoff's rows exactly (73,601).
- Nothing of 2025 week 17 on, or 2026, was read. 2025 is reported apart and never blended in.

## Run it

From `pcf/`, with `PYTHONPATH=src` and `PCF_DATA_DIR`: `build.py`, `planted.py`, `analyze.py`,
`team.py`, `onoff_repeat.py`, `disagree.py`, `sensitivity.py`, `rebuild.py` (all in this folder).
