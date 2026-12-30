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
