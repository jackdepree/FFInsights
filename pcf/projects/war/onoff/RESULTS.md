# The on/off judge (I1547): results

2026-12-28. Rules, committed before any result: [`RULES.md`](RULES.md). Numbers: [`judge.txt`](judge.txt); rebuilt in separate code: [`check.txt`](check.txt); a labelled second look: [`second_look.txt`](second_look.txt).

## Short answer

- **Mostly no.** The rating sized the drop in **1 job of 6** (receivers, VOE only). Claude had 35% on 3 or more, middle 2 (80% 1 to 4).
- **Pass rushers: both models point the right way, and strongly, but both overshoot.** When a man rated 1 pressure point better than his replacement sits, pressure drops 0.8 of a point by VOE's sizing (barely under 1) and 0.5 by WAR's.
- **Receivers and tight ends:** VOE's gap holds up; WAR's doesn't clear zero. With both in, VOE's still counts and WAR's adds nothing.
- **Backs and run defenders:** WAR's gap shows nothing. VOE's can't be seen.
- **Tackles and corners:** can't be seen, for either model.
- **No winner is named** in any job: no VOE-minus-WAR difference per spread of rating clears zero.

## Main test

2018-2024, same man, same game. **Slope 1 = the rating sizes the drop right; 0 = says nothing.** Ranges are 90%. "Found" is how often the planted effect was found (60% needed); "false" is alarms with nothing planted.

| Job | Model | Found / false | Slope (range) | Verdict | Above shuffles (of 200) | Men / man-games |
|---|---|---|---|---|---|---|
| Pass rushers (pressure) | VOE | 100% / 10% | **+0.80** (0.61 to 0.99) | too big, barely | 200 | 505 / 14,704 |
| | WAR | 100% / 9% | **+0.50** (0.41 to 0.59) | too big | 200 | |
| Tackles (pressure allowed) | WAR | 14% / 8% | closed | can't see it | | 126 / 354 |
| Corners (share of throws to his side) | VOE | 46% / 9% | closed | can't see it | | 183 / 1,237 |
| | WAR | 43% / 6% | closed | can't see it | | |
| Corners (their depth) | VOE, WAR | 38%, 34% | closed | can't see it | | 177 / 982 |
| Receivers, tight ends (EPA a throw) | VOE | 98% / 8% | **+0.67** (0.23 to 1.11) | sized | 198 | 384 / 9,781 |
| | WAR | 100% / 6% | +0.28 (-0.08 to 0.63) | nothing shown, and too big | 194 | |
| Backs (yards a carry) | VOE | 26% / 10% | closed | can't see it | | 136 / 2,784 |
| | WAR | 100% / 7% | +0.00 (-0.09 to 0.10) | nothing shown, and too big (see doubts) | 105 | |
| Run defenders (yards a run) | VOE | 25% / 10% | closed | can't see it | | 631 / 16,251 |
| | WAR | 100% / 8% | +0.11 (-0.16 to 0.38) | nothing shown, and too big | 153 | |

No odds were written job by job; the only odds are the count above.

### VOE against WAR, same men and plays

Per one spread of each model's gap, so the unit conversion can't decide it.

| Job | VOE | WAR | VOE minus WAR (range) | Gaps correlate | Both in one model: VOE | WAR |
|---|---|---|---|---|---|---|
| Pass rushers, pressure points | 1.7 (1.3 to 2.1) | 1.7 (1.4 to 2.0) | +0.0 (-0.2 to +0.2) | 0.90 | 0.9 (0.3 to 1.6) | 0.9 (0.2 to 1.5) |
| Receivers, EPA a throw | 0.019 (0.006 to 0.031) | 0.010 (-0.003 to 0.023) | +0.009 (-0.005 to +0.022) | 0.35 | 0.018 (0.005 to 0.031) | 0.001 (-0.014 to 0.017) |

- **Converted slopes do differ for rushers** (VOE minus WAR +0.31, 0.17 to 0.45). That says WAR's *size in pressure points* is further off, which may be the conversion's fault (it assumes all of WAR's value is pressure). It does not say VOE orders men better.
- **Combining:** for the pass rush both add, even though the two gaps mostly agree. For receivers only VOE adds.

### Unrelated groups

Zero for rushers, receivers, backs, run defenders (both models). **Not zero** for tackles (WAR) and VOE's corner depth, both in jobs that are closed anyway. The rusher's unrelated group (runs) is not perfectly unrelated.

## Second readings (labelled; they don't change the verdicts)

**Left hurt** (off = the rest of a game he left and didn't come back from). Only pass rushers and backs opened.

| | VOE | WAR |
|---|---|---|
| Pass rushers | +0.81 (0.11 to 1.51), sized | +0.78 (0.44 to 1.13), sized |
| Backs | closed | +0.09 (-0.25 to 0.44) |

The coaches didn't pick these exits, and the rush still follows the rating. WAR's slope is higher here than in the main test (0.78 against 0.50); the two were not compared with a range.

**Whole games missed,** with the fake-date version (the game before each miss marked missed; it should read zero).

| Job, model | Missed games | Fake dates |
|---|---|---|
| Rushers, VOE | +0.42 (0.00 to 0.83) | +0.27 (-0.32 to 0.86) |
| Rushers, WAR | +0.33 (0.14 to 0.53) | +0.22 (-0.05 to 0.50) |
| Receivers, VOE | +0.42 (-0.07 to 0.91) | -0.41 (-1.30 to 0.48) |
| Receivers, WAR | +0.08 (-0.27 to 0.43) | -0.40 (-1.00 to 0.20) |
| Backs, WAR | +0.01 (-0.21 to 0.22) | +0.26 (-0.03 to 0.55) |
| Run defenders, WAR | +0.54 (0.11 to 0.96) | -0.20 (-0.95 to 0.55) |
| Corners, share a spread, VOE and WAR | -0.001 and +0.002, both zero | closed |

- Rushers' fake dates sit most of the way to their real slopes, so much of the missed-game reading is the team's form around absences (as in F743).
- Run defenders' WAR gap shows up over whole games and not within a game. A lead, seen once.

**WAR not sized** (`season_points`): rushers 0.51 (0.41 to 0.60), receivers 0.22 (0.07 to 0.38), backs -0.01, run defenders 0.14 (-0.14 to 0.42). Same picture.

## How independent the two are

VOE is **not** an input to the WAR values tested here (only to WAR's weekly forecast). Ties that remain:

| Job | Tie |
|---|---|
| Pass rushers | WAR adds a hit-or-sack term made of the same events as VOE's; gaps correlate 0.90. Close to one measure |
| Receivers, backs | Same plays; EPA a touch against yards over expected. Fairly independent (receivers' gaps 0.35) |
| Run defenders, corners | EPA plus-minus against tackles for loss or breakups. Largely independent (run defenders also carry WAR's hit term) |
| Tackles | VOE rates none |

## Doubts, and the case against

- **WAR's converted gaps have absurd values for backs** (half under 0.33 yards a carry, 1 in 100 over 3, the largest 17.7): a back who rarely runs gets a huge per-run figure. Those extremes can flatten a slope, and they make the planted check's "100% found" look better than it is. **Read "too big" for backs as "nothing shown; conversion doubtful."** Receivers have one odd value too (largest 1.19 EPA a throw).
- **The second look** (ranks of the raw gap, run after the results, no planted check) agrees: rushers 1.8 and 1.7 pressure points a spread, both clear; receivers VOE clear, WAR not; backs and run defenders nothing, with ranges wide enough (-0.07 to 0.09, -0.02 to 0.05 yards a spread) that a small effect could hide.
- **VOE's rusher verdict "too big" rests on 0.99.** The rebuild's range (0.67 to 0.94, errors by man only) agrees, but call it near right.
- **Coaches choose** when a man sits and who comes in. The injury reading helps only for rushers and backs.
- **What holds up may partly be hits counting as pressures:** a man who hits the passer more raises his team's pressure by definition. It is still a forecast (last season's rating, this season's plays).
- **A slip:** the rebuild's first run printed VOE's closed estimates for backs and run defenders. Claude saw them; they are removed, used nowhere, and changed no verdict. A later test of those two should not be called blind.

## What each model should learn

- **WAR, pass rush:** its pressure-point sizes look about twice too big, or about half its value is something other than pressure. The data here can't split those.
- **WAR, receivers:** its value doesn't say what sitting costs once VOE's is known. This is a lead for the disagreement work (I1594, I1595), and I1690.
- **WAR, backs:** its per-snap value can't be turned into yards a carry; don't use it for that.
- **VOE:** pass-rush sizing is near right (a little high), receivers fine. Its back and run-defense values are spread too thinly to be judged this way.
- **Both:** for pass rushers, two views beat one.
- **Still unjudged on defense:** corners. The question "which model is right on defense" is only partly answered: pass rush (they agree), not coverage, and not the run.

## Calls Claude made (for veto)
1. Test seasons 2018-2024, because WAR's saved history starts in 2017.
2. WAR's sized value (`forward_points / plays`) is "what WAR says".
3. A corner's side comes from last season's credited plays; men without one are out.
4. Errors clustered by man and team-game, widened to the shuffle spread.
5. After the rules were committed and before any result, `build.py` was widened to keep each job's unrelated-group plays.
