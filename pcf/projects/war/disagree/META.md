# Run log: separate-and-compare (I1593, I1594, I1595)

All on 2026-12-28, seasons through 2024. Rules committed 11:37 (`ba31bc62`), before any result.

| test | run | planted check | result | why it stopped |
|---|---|---|---|---|
| I1593 WAR without VOE | 11:37-11:39 (109 s) | a 0.25% and a 0.5% noise loss called harmless in 8% and 1% of draws at worst (limit 10%): passed | offense +0.049% (-0.026 to +0.134), defense **-0.475%** (-0.798 to -0.169): not harmless | the rule: not harmless on a side, so no change to `src/`, no version 8, no decision 0150 |
| I1594 why they differ | 11:45-11:57 | **failed for the small switches** (first in under 19 of 20 draws: situation, shrink, pass, runs; defense situation, luck, teammates). Passed for luck (19/20), seasons, baseline, hits, events | 99.7% of 924 flagged explained; null copies 28% to 34% (0 of 19 reach it) | done; small switches' shares are read as "can't see" |
| I1595 who was right: the rule | 11:52-11:56 | found in 1 of 200 draws at a 0.4% gain (needed 120), 36 of 200 at 1.8% | **can't see it** | the rule: the real answer was not opened |
| I1595 side-with tables | same run | each cell needs to find a true 65% share in 60% of draws | 50% (47 to 53) of split players side with WAR | done |

Independent rebuilds: `without_voe_check.py` (I1593), `check_part2.py` (I1594's counts and deciding switches, I1595's shares). **Not rebuilt:** the shuffled null copies, both planted checks, the luck simulation.

Time over the one-minute aim: `switches.py` took 4.5 minutes (64 plus-minus fits).
