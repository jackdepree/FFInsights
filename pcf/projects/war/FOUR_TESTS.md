# Four tests on VOE and WAR: results

2026-12-30. Rules, committed before any result: [`FOUR_TESTS_RULES.md`](FOUR_TESTS_RULES.md). Code: [`four_tests/`](four_tests/). Seasons through 2024.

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
