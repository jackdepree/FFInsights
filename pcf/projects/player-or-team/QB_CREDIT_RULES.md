# How much credit should a quarterback's legs get? (I1244, H364 to H366)

Rules written 2026-12-25, after the CEO's odds (25%, 25%, 65%) and before any test.

The CEO, on Daniels third and Hurts tenth: "I think we might be assigning too much credit to the qb. I wonder what ways we can tests if the qb actually increases the efficiency just as much as a rb; or how does a run by a qb compare to a run by a running back? If running the ball is bad in general for points or winning, but just gives play credit to a qb should it really increase their war?"

**Too much credit** is recorded as H367. Its test waits for the CEO's confidence.

## I1244: a quarterback's run against a running back's
- **Data:** 2016-2024 regular season; kneels and two-point tries out. A back is anyone who isn't a quarterback, receiver or tight end. Sneaks (a quarterback's designed run with 1 yard to go) apart.
- **The number that decides:** points a run, a quarterback's designed run less a back's, same team and season, same down, distance and field position. Range 90%, by team-season.
- **Held:** range above zero. **Failed:** range all under +0.03. **Unclear:** anything else.
- **Beside it:** the same in win chance; sneaks; scrambles against a back's run, and against all the other dropbacks in the same spot; and how much of a season's points from running, and from passing, shows up in his offense the next season.
- Claude: 85%, middle +0.10. Seen before: designed runs beat other runs by +0.11 (F183).

## H364: credit split by depth
- **Table:** under 2 air yards 15% to the quarterback; 2-9 45%; 10-19 50%; 20+ 65%. No depth recorded: 50%.
- Each man's season under the table, and under 50/50, forecasts the same thing: his next season's points a target (receivers, 50+ targets) or a dropback (quarterbacks, 200+). 2009-2024 throws, forecasts 2013-2024 from earlier seasons only.
- **The number that decides:** the average of the two gains (quarterbacks, receivers), range by resampling players.
- **Held:** range above zero and better than 19 random tables. **Failed:** range all under +0.5%. **Unclear:** anything else.
- **Can it see it?** Made-up seasons where the table is true.
- **Beside it:** receivers whose main quarterback changed; the jump-ball row, 2022-2024, as a look.

## H365: most of the lift is what his legs open up
- **Runner score:** a quarterback's own runs (scrambles and designed) as a share of his plays, from his other games that season and the season before, 100+ plays.
- **Same team and season, games with different starters**, 2006-2024. How three things change with the starter's runner score, in points a game over the situation's average: his own runs; the backs' runs; passes and sacks. His accuracy (completions over expected, other games) held.
- **The number that decides:** the backs' and passing change as a share of the total. **Held:** range above 50%. **Failed:** range all under 50%. **Unclear:** anything else, or a total that doesn't clear zero.
- **Beside it:** the same team across neighboring seasons.

## H366: less man coverage against a running quarterback
- 2018-2024 dropbacks with coverage charted. **Running quarterback:** runner score in the top quarter of that season's starters.
- **The number that decides:** the same defense's man rate against them less against the rest, that season; down, distance, field position and offense personnel held. Range by quarterback.
- **Held:** range below zero, and lower than all 19 shuffles of who is a runner. **Failed:** range all above -1 point. **Unclear:** anything else.

## The board
The CEO said yes, so the season value counts his runs. Today he gets half of a targeted pass and would get all of a run, while his blockers get nothing. The board is shown with his runs at full and at half credit; H367 decides which is right.

---

# Results (2026-12-25)

Every deciding number was rebuilt in separate code ([`qb_credit_check.py`](qb_credit_check.py)) and agrees closely.

## I1244: a quarterback's run against a back's
| Same team, season and situation | Points a run, quarterback less back |
|---|---|
| **As the rule was written** (4,728 runs) | **-0.17 (-0.22 to -0.13): failed** |
| **Fumbled snaps out** (4,033 runs) | **+0.13 (+0.10 to +0.15)** |
| 1 yard to go, sneaks included | +0.22 (+0.16 to +0.28) |
| Scramble less a back's run | +0.44 (+0.42 to +0.45) |
| Scramble less his other dropbacks | +0.40 (+0.38 to +0.42) |

- **My rule missed a trap.** The play-by-play books a fumbled snap as the quarterback's run, at -1.8 points each. They aren't runs. I took them out after seeing the first number, so the second is not a pre-registered result. It matches F183 (+0.11).
- In win chance, fumbled snaps out: +0.36 points of percent a run better than a back's.
- **Is running bad in general?** For backs, a little: about -0.04 points a play, against +0.02 for a dropback that isn't a scramble. Points added already charges for that, so a poor run lowers his value. A quarterback's runs are the exception.
- A scramble looks better than it is: the plays where he gets caught are counted as sacks.
- **A point from running carries into his offense's next season about as well as a point from passing:** 0.36 (0.08 to 0.62) against 0.31 (0.24 to 0.36), 472 pairs.

## The hunches (verdicts proposed)
| Hunch | The number that decides | By the rules |
|---|---|---|
| **H364, credit by depth** | -0.69% (-1.56 to +0.17); quarterbacks -0.31%, receivers -1.07% (-1.96 to -0.22) | **Failed** |
| **H365, his legs mostly help others** | The total doesn't clear zero, so no share can be read | **Unclear**, leaning failed |
| **H366, less man coverage** | +0.40 points of man rate (-0.81 to +1.62); below 3 of 19 shuffles | **Failed** |

- **H364:** the reverse table reads -0.29%, and 12 of 19 random tables did better than the CEO's. With made-up seasons where the table is true, the test never said held (8 unclear of 8), but it never said failed either. This tests which split forecasts better; it can't say who deserves the credit on one throw.
- **H365,** points a game, a running quarterback against a pocket passer on the same team, accuracy held:

| | Same season | Neighboring seasons |
|---|---|---|
| His own runs | +0.5 (+0.3 to +0.7) | +0.8 (+0.6 to +1.0) |
| The backs' runs | +0.1 (-0.2 to +0.4) | +0.5 (+0.2 to +0.8) |
| Passes and sacks | -1.5 (-2.2 to -0.7) | -0.7 (-1.5 to 0.0) |

  The backs do gain across seasons, as the CEO said (H339's subject, not its test). The passing doesn't. Runners may simply be weaker passers in ways accuracy doesn't show, so this can't prove that legs don't help the passing.
- **H366:** no season-to-season pattern (2024 +3.3, 2021 -1.2). Spies aren't in the data.

## The 2024 board, passes split 50/50, fumbled snaps out
| Quarterback | Without runs | Runs at full credit (now) | Runs at half credit | Rank |
|---|---|---|---|---|
| Josh Allen | 3.4 | 4.7 | 4.0 | 3, 1, 2 |
| Lamar Jackson | 3.8 | 4.6 | 4.1 | 1, 2, 1 |
| Jayden Daniels | 1.9 | 3.7 | 2.8 | 14, 3, 5 |
| Jared Goff | 3.7 | 3.3 | 3.2 | 2, 4, 3 |
| Patrick Mahomes | 2.7 | 3.0 | 2.6 | 6, 6, 6 |
| Jalen Hurts | 0.9 | 2.5 | 1.7 | 20, 11, 14 |

**At half credit since later the same day, the CEO's call.** First shipped at full credit ([decision 0114](../../docs/decisions/0114-war-qb-runs.md)). The numbers in `QB_RUNS.md` included fumbled snaps and are replaced by these. Backs also get all of a run with nothing for the blockers, so H367's answer would touch them too.
