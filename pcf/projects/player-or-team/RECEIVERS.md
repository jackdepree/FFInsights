# Receivers in VOE and WAR

2026-12-25, the strategy chat. The CEO picked receivers next, after [`NEXT_VOE_WAR.md`](NEXT_VOE_WAR.md).

## What the CEO says the stats miss
| Hidden work | The CEO's sign of it | Credit | Here |
|---|---|---|---|
| Coverage gravity | "Teammates' EPA per target and open-target rate with vs. without the receiver on the field." | High receiver credit | H361 |
| Clear-out routes | "High air yards per route run paired with a low target share on vertical concepts that yield high-efficiency underneath completions." | Split: scheme / receiver | H362 |
| Run and screen blocking | "Team rushing yards per carry and screen-pass YAC specifically when runs/screens are directed to that receiver's side of the formation." | (none given) | H363; our data doesn't say which side he lined up on |
| Motion and tight splits | "his movement forces the defense to tip its hand" | (none given) | Not testable: free data has motion for the play, not who moved, and no splits |

**Named before any test:** underrated for gravity and sacrificial routes, Courtland Sutton and Romeo Doubs; for blocking, Puka Nacua and Jauan Jennings. The CEO means 2026; our tests stop at 2024.

## I1241 closed: it was built on a mistake
Claude told the CEO that WAR only rates what a receiver does once he touches the ball. **That is wrong.** `ratings.touch` counts every target, caught or not, and multiplies by targets a play on the field. Earning throws is already in WAR.

## I1116: stop charging receivers for interceptions
Rules written before the test. Claude's odds are from 2026-12-23: 40%, next season's error -0.3% (80% -1.2% to +0.3%).

- **The change:** on an intercepted target, the receiver is charged the season's average for a plain incompletion on that down. The QB's charge doesn't change. Second version: points capped at -2 and +3.5.
- **The number that decides:** next season's points a target, **scored the old way, interceptions included** so the new version gets no help. Forecast from last season's value, shipped against new, each fit on earlier seasons only. Receivers with 50+ targets next season, 2018-2024. Error removed, range 90%, resampling players.
- **Held:** the range is above zero, and it beats all 19 copies in which the same number of random targets get the same relief. **Failed:** the range is all under +0.3%. **Unclear:** anything else.
- **Pays:** a clear gain on VOE's offense test (shipped +11.85%) or WAR's weekly error.
- **Beside it:** points a snap; receivers who changed teams; next season scored the new way.
- **Can the test see it?** Made-up seasons on the real targets: interceptions handed out at random within a QB's season (the new version should win), and handed out by a lasting receiver trait (the old one should).

Seen before: receivers who moved or changed QB, 2018-2022, carry 0.31 against 0.19 (F1011).

### One more test, on older seasons (written after the first results, before this run)
The first test came out unclear (+0.70%, -0.33 to +1.79), and made-up seasons showed it is too small to see an effect this size. So the same question goes to seasons no receiver test here has used for this:
- Forecasting 2003-2015 from 1999-2014, separate code. Points are EPA less the season's average for the down and distance (the smoothed version starts in 2016).
- Same scoring (the old way, interceptions included), same 50 targets, same three-season value, same resampling. Positions aren't in the old play-by-play, so runners (50+ carries) are split from the rest.
- **Held at player level** if the range is above zero. **Failed** if all under +0.3%. The seasons 2018-2024 are run in the same code only to check the first test.
- Whatever it says, it pays only if a team test does.

### Result: not settled, so nothing changes (2026-12-25)
| Test | Error removed by dropping interceptions | Reads |
|---|---|---|
| **Next season's points a target, 2018-2024 (decides)** | +0.70% (-0.33 to +1.79), 819 pairs | Unclear; the best of 19 copies did +0.72% |
| Same, points capped instead | +0.64% (-0.22 to +1.48) | Unclear |
| Receivers who changed teams | +0.96% (-1.50 to +3.33), 139 pairs | Unclear |
| VOE's offense test, over shipped, 2019-2024 | -0.19 points (-2.85 to +2.45) | A tie |
| ... 2017-2018 | +3.36 points (+1.13 to +6.13) | Better, on 64 team-seasons |
| WAR's weekly error | +0.05% (-0.01 to +0.12) | A tie, leaning better |
| Older seasons, complete ones only | -0.72% (-1.82 to +0.45), 717 pairs | Leans the other way |
| 2016-2017 | +1.22% (-0.79 to +3.29) | Unclear |
| All complete seasons, separate code | +0.49% (-0.26 to +1.25), 1,784 pairs | Unclear |

- **It leans better on recent seasons and doesn't hold on older ones.** A tie goes to the simpler side, so VOE and WAR keep charging receivers as they do now.
- **Receivers do repeat their interception rate a little** (0.20 season to season, 1,339 pairs; depth of target not held). So charging them nothing isn't clearly right either.
- **The first test can't see this well:** with interceptions handed out at random, where the new version should win, it never called it held in 16 tries.
- The separate code on 2018-2024 gives +2.01% (+0.68 to +3.35). It uses plain points instead of VOE's smoothed ones and splits positions more crudely. That is bigger than the first test, and it isn't the version that decides.

### A known hole in the old data, which I should have avoided
**From 2003 to 2008 the play-by-play names no receiver on interceptions, and too few on incompletions** (about 10,000 targets a season against 17,000). The older-seasons rule as written ran over those years and gave -2.48% (-3.83 to -1.11). That number is broken and not used. The complete seasons are 1999-2002 and 2009 on. The choice was made on the counts, after seeing the broken result. The hole was already written down (`docs/DATA_SOURCES.md`; `older-seasons/METHOD2.md`), and the older-seasons and link-grid work already allow for it.

Code: [`receivers.py`](receivers.py), [`receivers_old.py`](receivers_old.py).
