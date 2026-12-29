# Who owns a sack: results (2026-12-29)

## Short answer
**Most of what lasts in a sack rate is the quarterback's, and no new VOE version is earned: keep the whole sack on the passer.**

- **The quarterback's share** of the lasting differences in sack rate is somewhere from about **0.7 to 0.9**. Two methods give two figures, so read it as "clearly more than half", not as 0.90.
- **We can't split the rest** between the line and the play caller. Nor can we split by shotgun or under center, or outside the pocket. Each planted check fell short, so those answers were never opened.
- **From game to game, every split carries worse than the plain rule,** and the less of the sack the passer gets, the worse. **From team to team, which counts first, we can't see the difference.**
- **The charters put 42% of sacks on the quarterback** (H418), inside the CEO's 30% to 45%. But the figure was 59% in 2022 and 32% to 36% in 2023-2024, so the charting seems to have changed.
- **A fair split would not replace VOE version 4's zero.** A passer's sacks cost 0.117 points a dropback on average. Charged only 0.7 of it, he is still at −0.10 a dropback before any zero, against −0.14 with all of it.

"Shares" say whose sack rate differs from the others' and stays different. They don't say who to blame for one sack, and they go together with the man rather than prove he causes it.

## Claims
"Planted" means a fake effect of the expected size was put into seasons with the real link shuffled away. Under 60% found, the real answer stays closed. Rules: [RULES.md](RULES.md), committed before each step.

| Claim | Planted: found | Real answer | Verdict |
|---|---|---|---|
| I1670: one split, all three shares | 54% (nothing planted: spreads near zero) | closed | can't see it |
| S1: the quarterback's share of all sacks (second round) | 76% | 0.90; see below | most of it |
| H408: from shotgun the line's share is largest | 14% (the CEO's own 60/30/10: 49%) | closed | can't see it |
| H409: under center the line's share is larger still | 16% (the CEO's: 33%) | closed | can't see it |
| H412: outside the pocket the quarterback's share is largest | 57%; second round 46%, 31%, 13% | closed | can't see it; "clean" can't be read at all |
| H418: charters fault the passer on 30% to 45% | a count | **42.4%** (80% 40.8 to 43.8), 1,704 of 4,021 | held, but see the seasons |
| Carry, team to team | at most 43% | closed | can't see it |
| Carry, game to game | 60% to 68% | opened | the plain rule carries best |
| I1740: one driver keeps its strength everywhere | 64% | opened | the rule passed the line and not the quarterback; see below |
| I1741: one swap at a time | 55% | closed | can't see it |

## The quarterback's share
Lasting spread in sack rate, one standard deviation: quarterback 1.65 points, line 0.33, caller 0.43. The average sack rate is 6.2%. The team in one season (nobody's) is 0.56.

| How | Quarterback's share |
|---|---|
| Three owners, random effects (the rule's own) | **0.90** (80% 0.80 to 1.0, from the planted errors) |
| Separate rebuild: pairs of seasons that share only one owner, no model ([`check.py`](check.py)) | **0.68** (rough 80% 0.51 to 0.81); line 0.17, caller 0.16 |
| The pairs method on the fit's situation adjustment | 0.74 |
| The fit on the rebuild's situation adjustment | 0.85 |
| Head coach as the caller / with a lasting team term | 0.93 / 0.90 |
| Every team-season difference handed to line and caller | 0.82 |
| 2016-2019 / 2020-2024 | 0.71 / 0.97 (line 0 in both) |
| Scrambles taken out of the dropbacks | 0.90 |

- **The rebuild doesn't match.** The situation adjustment isn't why; the method is. The pairs method uses only pairs with nothing else in common, and pairs that share a line also share a team.
- **Checked after the answer was seen** ([`after.py`](after.py); these decide nothing): with the quarterback planted at 0.20 the fit reads 0.22, and at 0.50 it reads 0.51, so it doesn't lean to him. Planted at 0.90 it reads 0.88 (80% 0.80 to 0.95).
- **My expectation was wrong:** I planted and predicted 0.50.

## Does it carry
Correlation of a passer's value per dropback in odd and even games, 2016-2024, 358 passer-seasons. Each split less the plain rule (r = 0.463), 80% range.

| Share of each sack charged to him | Gain over the plain rule |
|---|---|
| 0.9 (S1's figure, added after it was seen) | −0.006 (−0.010 to −0.002) |
| 0.75 | −0.018 (−0.029 to −0.008) |
| 0.5 (one split, as the rules set it) | −0.044 (−0.068 to −0.023) |
| By formation (0.40 shotgun, 0.35 under center) | −0.059 (−0.089 to −0.032) |
| The CEO's (0.30, 0.10, and 0.85 outside the pocket) | −0.052 (−0.090 to −0.018) |
| The CEO's, formation only | −0.076 (−0.114 to −0.041) |
| 0.25 / sacks dropped | −0.081 / −0.126 |

- Dropping sacks carries worst, so this isn't a case of less noise winning. A sack is telling us something about the passer.
- **This is the weaker of the two measures.** A passer keeps the same line and coach from game to game, so charging him for their part would also look steady.
- The planted world gave the same direction (every split worse).

## H418, by the charters
| | 2022 | 2023 | 2024 |
|---|---|---|---|
| Share of sacks marked the passer's fault | 59% | 32% | 36% |

Passers with 50+ sacks (34): from 23% to 60%, the middle half 40% to 47%. It is what charters judge, not what is true, and it was used for nothing else. The pooled figure is held by the rule written beforehand, but 2023-2024 alone (34%) is also inside the range and 2022 alone is not.

## The two designs
**I1740, same answer everywhere.** Slopes of this season's sack rate on each owner's earlier rate:

| | All | 2017-2019 | 2020-2022 | 2023-2024 | Changed teams | Stayed |
|---|---|---|---|---|---|---|
| Quarterback | 0.84 (±0.13) | 0.42 | 1.13 | 1.07 | 1.03 | 0.79 |
| Line unit | 0.17 (±0.16) | 0.11 | 0.23 | 0.10 | 0.31 | 0.21 |
| Caller | 0.08 (±0.13) | 0.49 | −0.25 | 0.02 | 0.25 | 0.00 |

- By the rule, the line "passes" and the quarterback fails because his slope differs by era.
- **The rule was badly made, and that is the finding.** "Above zero" read the point estimate, so a driver too weak to tell from zero passes. And 2017-2019 has only one to three earlier seasons behind each rate, which flattens any slope there.
- What can be read: only the quarterback's past rate forecasts (slope clear of zero), and it forecasts after a change of team.

**I1741, one swap at a time.** Planted, the quarterback's swap was found 55% of the time. Team-season pairs where only one thing changed are too few.

**The plain movers fit** (quarterback against team side, leave-one-out correction) found the planted quarterback share only 33% of the time. It is too noisy for this data: don't try it again on sack rates.

## The case against
- **The second round was chosen after the first planted checks failed.** No real link had been seen, but I kept looking until one test passed.
- **The share rests on the model.** The two methods differ by 0.2.
- **The "line unit" is my definition** (3 of last season's top 5). A line that is bad for one season lands in the team-season term, which belongs to nobody.
- **The caller is the opening offensive coordinator.** Where the head coach calls plays, his effect is partly in the line or team-season term.
- **A quarterback's sack rate carries his style and his backups' luck.** A passer who holds the ball in one scheme and moves to a similar one would look like his own effect.
- **The carry result that was opened is the measure the CEO ranks second.**
- **The rebuild was written by the same session** on the same tables.

## What I'd doubt
- The 0.97 for 2020-2024, and any single figure near 0.9.
- The line at exactly zero in each half of the data. The pairs method puts it near a sixth.
- That H418 means anything stable until the 2022 jump is explained.

## Recommendation
**No new VOE version.** Version 4 keeps every sack on the passer. The zero stays: it isn't something a sack split can fix.
What would change this: time to throw and who went unblocked on each sack, charted by hand (H410, H411). Shares from who played with whom have gone as far as they can.

## To run it again
From `pcf/` with `PYTHONPATH="src;projects/voe/sack_share"` and `PCF_DATA_DIR` set to the main checkout's `data`. Outputs in `data/interim/sack_share/`. 2025 and 2026 were never read.

| Script | Does |
|---|---|
| `build.py` | dropbacks with their three owners |
| `common.py`, `plant.py`, `score.py` | the fit and the first planted round |
| `second.py` | the second round and the movers fit |
| `opened.py`, `after.py` | H418, S1, and the checks after |
| `designs.py`, `carry.py` | I1740, I1741, carry |
| `check.py` (`check.txt`) | the separate rebuild |
