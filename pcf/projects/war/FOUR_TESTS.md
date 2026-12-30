# Four tests on VOE and WAR: results

2026-12-30. Rules, committed before any result: [`FOUR_TESTS_RULES.md`](FOUR_TESTS_RULES.md). Code: [`four_tests/`](four_tests/). Seasons through 2024.

## Plain summary

**Nothing held. Nothing changes in VOE or WAR, and no range is narrowed.**

| Test | Verdict | Size |
|---|---|---|
| I1548: when VOE and WAR agree on a player, does the rating hold up better? | **can't see it** | A planted 4% smaller miss was found 54% of the time; real number not computed |
| I1690: WAR's receiver gap rebuilt from EPA a target x target share | **can't see it** | With VOE's in, a planted +0.003 EPA a throw was found 10% of the time. Alone (labelled): rebuilt +0.015, WAR +0.010, VOE +0.019, not told apart |
| I1543: cap any one play at 4 points | **failed** | -0.18% of next season's error removed (-0.51 to +0.15); team changers -1.00% (-1.73 to -0.27) |
| I1544: leave out decided plays | **can't see it** | A planted 0.4% was found 15% of the time; weekly forecast -0.13% (-0.42 to +0.15) |

## 1. I1548, does agreement make a rating hold up: can't see it

**The real number was never computed.** A planted effect of the expected size (players the two models agree on miss 4% less than players they split on) was found in 54% of 200 draws, under the 60% bar. With nothing planted it raised an alarm in 14%.

| | 200+ plays (the rule) | 100+ plays (one retry) |
|---|---|---|
| Player pairs / players | 3,941 / 1,410 | 4,923 / 1,722 |
| Planted 4% found | 54% | 58% |
| False alarms, nothing planted | 14% | 7% |
| Made-up partner rating (should read 0) | +0.6% (-2.5 to +3.8) | -0.1% (-3.0 to +3.2) |

- **What it could see:** an effect of about 6% would be found most of the time (my arithmetic from the spread of the planted draws, not a planted run).
- **The published range:** not opened, so nothing says the gap could narrow it, or that it couldn't.
- **This is not a "no".** It is too few player-seasons for an effect this small. About twice as many rating seasons would settle it.
- **Case against stopping here:** the planted check was close (54-58% against a 60% bar), so a looser bar would have opened it. The bar was set before.
- **The two ratings' correlations** inside a position (rank scores): QB 0.88, WR 0.82, TE 0.80, DL 0.77, RB 0.74, LB 0.73, DB 0.11. So on offense there is little disagreement to work with, and defensive backs supply most of the wide gaps.

## 2. I1690, WAR's receiver gap rebuilt from EPA a target times target share: can't see it

**This is a second use of the on/off judge's plays.** Nothing here is a first look.

**The question the odds were written on was never fitted.** With VOE's rating in the same model, a planted effect of the expected size (+0.003 EPA a throw per spread) was found in 10% of 200 draws, the same as the false alarms with nothing planted (10%). The likely error of that estimate is about 0.0066 EPA a throw, twice the planted size. The two ratings' gaps correlate 0.83, so there is little room between them.

**Beside it (labelled, never changes the verdict): each rating alone.** 2018-2024, 9,781 man-games, 384 receivers and tight ends. EPA a throw the team loses per one spread of the rating's gap, 90% range. All three passed their own planted check (found 97-100%, false alarms 6-10%).

| Rating, alone | Per spread (range) | Slope (1 = sizes the drop right) |
|---|---|---|
| Rebuilt (EPA a target x target share) | +0.015 (0.002 to 0.028) | 0.56 (0.08 to 1.03) |
| VOE | +0.019 (0.006 to 0.031) | 0.67 (0.23 to 1.11) |
| WAR | +0.010 (-0.003 to 0.023) | 0.28 (-0.08 to 0.63) |
| Rebuilt minus WAR | +0.005 (-0.007 to +0.017) | |
| Rebuilt minus VOE | -0.004 (-0.011 to +0.003) | |

- **The rebuilt value clears zero alone and WAR's doesn't, but the two can't be told apart.** "One clears zero and the other doesn't" is not a difference. On a tie the simpler, existing rating stays.
- **It is close to VOE's rating under another name:** gaps correlate 0.83 with VOE's and 0.44 with WAR's (VOE's with WAR's, 0.35).
- **Second readings:** unshrunk +0.009 (-0.001 to 0.019); three seasons weighted 1, 0.5, 0.25: +0.017 (0.005 to 0.030). Shrinking matters more than the measure.
- **Whole games missed** (227 men): nothing clears zero for any of the three (rebuilt +0.011, -0.004 to 0.026). **Left hurt:** all three can't be seen.
- **Per season (rebuilt):** above zero in 6 of 7 (-0.008 to +0.031), the range clearing zero in one, 2024.

**Carry**

| Part of the plays | Rebuilt | VOE | WAR |
|---|---|---|---|
| Now on another team than the rating came from (194 men) | can't see it | can't see it | +0.015 (-0.017 to 0.046) |
| Same team (340 men) | +0.010 (-0.003 to 0.024) | +0.017 (0.004 to 0.029) | +0.009 (-0.006 to 0.024) |
| Odd weeks | +0.024 (0.007 to 0.041) | +0.029 (0.013 to 0.046) | +0.021 (0.002 to 0.039) |
| Even weeks | +0.005 (-0.012 to 0.022) | +0.008 (-0.010 to 0.025) | -0.000 (-0.015 to 0.015) |

- **Team to team: nothing shown.** Game to game: all three ratings are strong in odd weeks and near zero in even ones, so the size depends heavily on which games are in.

**Checks that must read zero**
- Yards on designed runs (the judge's unrelated group): rebuilt +0.019 (-0.032 to 0.069), VOE and WAR also hold zero (yards, per spread).
- Fake dates (the game before each miss marked as missed): the rebuilt version **couldn't be checked**, because its planted effect was found only 52% of the time there. VOE's and WAR's hold zero.

**What could still fool this**
- **Why he sat.** The plays don't say. A man benched because he is playing badly, or rested in a won game, is not a random absence. Holding the game, down, distance, score and clock removes some of this, not the coach's reason.
- **Who replaced him** is picked by the coaches too, and the package around him changes with him.
- **Missing him changes the defense.** Coverage that leaves with him is in the result but in no rating.
- **The season before** is the only rating used, so a rebuilt value can look like VOE's simply because last year's target share is in both.

**Case against the reading "the rebuild is better than WAR's":** the difference holds zero; it was found on plays already used to pick this rebuild as the thing to try (F1712); and whole games, which the coaches choose less than single snaps, show nothing.

**Change if it had held:** none is proposed. No WAR version is built.

## 3. I1543, cap any one play at 4 points in WAR's player values: failed

6,352 of 295,328 plays (2.2%) are over 4 points either way. The rebuild from uncapped plays matches the saved WAR run to 0.000000000000001 EPA a play, values and weekly forecast both.

**Planted:** a gain of 0.4% was found in 62% of 200 draws (bar 60%); a signal worth nothing raised an alarm in 6%. A narrow pass.

**Next season's value from capped against today's ratings.** 4,890 player pairs, 1,746 players, rating seasons 2018-2023. Plus is good: the share of squared error capping removes. 90% range.

| | Pairs | Error removed |
|---|---|---|
| **All positions** | 4,890 | **-0.18%** (-0.51 to +0.15) |
| Changed teams | 1,134 | **-1.00%** (-1.73 to -0.27) |
| Same team | 3,756 | +0.08% (-0.28 to +0.43) |
| QB | 182 | +0.10% (-1.30 to +1.42) |
| RB | 286 | -0.41% (-1.53 to +0.59) |
| WR | 579 | -0.25% (-0.71 to +0.24) |
| TE | 335 | +0.63% (-0.22 to +1.54) |
| OL | 949 | +0.21% (-0.19 to +0.61) |
| DL | 887 | +0.51% (+0.25 to +0.76) |
| LB | 645 | -0.34% (-1.10 to +0.37) |
| DB | 1,027 | -1.89% (-3.81 to -0.15) |
| Without LB and DB (labelled, not in the rules) | 3,218 | +0.18% (-0.05 to +0.40) |

- **By season:** 2018 -0.85, 2019 -0.54, 2020 +0.05, 2021 +0.24, 2022 +0.19, 2023 -0.17%. No range clears zero.
- **Team to team: worse.** **Game to game: better.** A capped rating from odd weeks sits closer to today's rating from even weeks: +0.39% (0.20 to 0.57), and the reverse +0.41% (0.17 to 0.66), same players, same season. So capping steadies a rating inside a season without telling us more about the next one, and less about a player who moves.
- **It barely reorders anyone:** rank agreement of capped with today's is 0.99 to 1.00 in every position.
- **Weekly forecast** (2020-2024, 5,372 unit-games): +0.05% (-0.02 to +0.12), a tie. The planted 0.4% was found every time, but a change worth nothing also raised an alarm in 29% (capping shifts the forecast's level a little), so read a small plus here with care.

**Verdict: failed** (pooled estimate below zero; top of the range +0.15%, under the +0.4% that was asked). Nothing changes in WAR.

**Case against the verdict**
- **LB and DB are judged unfairly against capping.** Their values pool three seasons, so two of the three seasons behind the target are also behind the rating, big plays included. That favours the uncapped rating. Without them the figure is +0.18%, still short of 0.4% and still not clear of zero.
- **DL alone clears zero** (+0.51%). One position of eight can do that by luck, and no cap for one position was asked before the result.
- **One cap size.** 3 or 6 points was not tried.
- **Capped receivers were the lead** (F1011: capped points travel better with movers). That was points a snap for receivers; this is WAR's season value.

## 4. I1544, leave out plays already decided: can't see it

46,035 of 295,328 plays (15.6%) have the offense's win chance under 5% or over 95%. Same 4,890 pairs as I1543, a second try on them.

**Planted:** a gain of 0.4% was found in 15% of draws at the 95% level this second try needs (25% at 90%). Dropping a sixth of the plays moves every rating so much that the likely error is about 0.54%, more than the gain looked for. **The real season-to-season number was never computed.**

**Weekly forecast (labelled; it can't change the verdict).** Its own planted check passed (0.4% found 88% of the time, alarms 4%): **-0.13%** (-0.42 to +0.15), a tie leaning worse. By season: -0.14, +0.42, -0.16, -0.64 (the one range wholly below zero), -0.19%.

**Case against:** "can't see it" is about next season's value only. A gain smaller than about 1% could be there. The row's own expected size was -0.1%, so nothing suggests looking harder.

**Change if either had held:** none is proposed.
