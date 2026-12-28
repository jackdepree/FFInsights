# Separating VOE and WAR, and the players they disagree on (I1593, I1594, I1595)

2026-12-28. Seasons through 2024. Rules written first ([RULES.md](RULES.md)), run log in [META.md](META.md).

## In short

- **WAR's weekly forecast can't drop VOE yet.** Offense loses nothing, but the defense forecast gets 0.48% worse. Nothing in the code was changed.
- **The two models mostly disagree for plain design reasons.** On defense it is one thing: WAR credits a defender with every point on the plays he was on the field for, VOE only with plays the record names him on (sack, hit, pass defended, interception, tackle for loss). On offense it is mostly that VOE averages three seasons and WAR measures each player against a replacement-level one.
- **Most of the disagreement is defensive backs.** 32% of them are flagged, against 1% to 10% elsewhere. Neither rating of a defensive back repeats well.
- **Next season sides with neither.** Among players the models split on, it backs WAR 50% of the time. A rule for which to believe can't be seen with this much data, so it wasn't opened.

## 1. WAR without VOE (I1593): failed

Version 7's weekly forecast against the same without VOE's column, 2020-2024. Positive means dropping VOE helps.

| side | error removed | 90% range | harmless? |
|---|---|---|---|
| offense | +0.05% | -0.03% to +0.13% | yes |
| defense | **-0.48%** | -0.80% to -0.17% | **no** |

By season on defense: 2020 -0.26%, 2021 -1.93%, 2022 -0.10%, 2023 -0.05%, 2024 +0.16%. One season carries most of it.

**Looked at after the answer:** the whole loss comes through one path. The defense's opponent step reads the *opposing offense's* forecast, and that forecast is what uses VOE. Take VOE out of the opposing offense only: -0.48%. Out of the defense's own forecast only: +0.01%. The earlier "-0.03%" (F1170) was measured before the opponent step.

Options, none built: (a) leave it; (b) keep VOE only inside the opposing-offense number the defense reads, which leaves WAR depending on VOE in one named place; (c) look for another input that gives the opponent step the same information, as its own test.

**Also not fixed:** the board computes its disagreement flags before it replaces the season value, so they use a column it no longer shows. The task said to change nothing in `src/` if the test failed, so this waits.

## 2. Why they differ (I1594): held, with a limit

924 of 7,351 player-seasons (200+ plays, 2017-2024) are **flagged**: their WAR and VOE percentiles within position differ by 40 or more. Player lists, repeat cases and 2024 first: [lists.md](lists.md).

**Explained** (one or two design switches close half the gap): 99.7%. Shuffled copies, where each player gets another player's changes, reach 28% to 34%.

**The limit:** a high number was close to certain. On defense, "count named plays instead of all plays" is nearly the whole of VOE's design, so switching it on closes the gap by moving WAR most of the way to VOE. It says *where* they part, not that one is wrong.

| position | rated | flagged | WAR higher / VOE higher (split) | main reasons (average share of the gap) | left unexplained |
|---|---|---|---|---|---|
| QB | 346 | 3 (1%) | 4 / 7 | three seasons 40%, whole passes 29%, baseline 10% (3 players; don't read) | 0 |
| RB | 556 | 42 (8%) | 21 / 25 | baseline 46%, three seasons 22%, luck 17% | 0 |
| WR | 1,110 | 45 (4%) | 49 / 37 | three seasons 49%, shrinking 25%, baseline 13% | 0 |
| TE | 630 | 45 (7%) | 49 / 33 | three seasons 46%, baseline 20%, luck 17% | 3 |
| DL | 1,596 | 65 (4%) | 59 / 55 | named plays 65%, hits bonus 33% | 0 |
| LB | 1,220 | 116 (10%) | 49 / 65 | named plays 72%, hits bonus 22% | 0 |
| DB | 1,893 | 608 (32%) | 292 / 277 | named plays 85%, three seasons 9% | 0 |

"Split" is one model 70th percentile or higher and the other below average, so it is not the same set as "flagged".

What the reasons mean:
- **Three seasons:** VOE's offense number is a weighted three-season average; WAR's is this season.
- **Baseline:** WAR subtracts a replacement level for every touch, so a player with many touches gains on one with few. Fullbacks sit at the far end.
- **Named plays / hits bonus:** above.

**What can't be seen.** The planted check failed for the smaller switches (adjusting for the situation, shrinking, how a pass is split, scrambles, teammates): made-up differences of exactly that kind, plus noise, weren't ranked first. Their small shares mean "can't tell", not "no effect".

**Against luck.** Each rating was rebuilt on odd and on even weeks. Two noisy ratings of the very same thing would be flagged this often, against what we see:

| position | QB | RB | WR | TE | DL | LB | DB |
|---|---|---|---|---|---|---|---|
| flagged by luck alone (at most) | 9% | 23% | 23% | 25% | 16% | 15% | 26% |
| flagged in fact | 1% | 8% | 4% | 7% | 4% | 10% | 32% |

Only defensive backs disagree more than luck could produce. The bound is loose elsewhere because both ratings read the same plays, so their luck is shared. A flagged player's gap keeps its direction in both halves 88% to 90% of the time and into next season 76% to 77%; it stays 40 or more apart next season only 14% (offense) and 28% (defense) of the time. The same player splits the same way twice more often than chance (174 cases against 134, 95th percentile 146).

## 3. Who was right (I1595): neither, and the rule can't be seen

Split players, rating seasons 2017-2023, judged on the next season. "Above the middle" next season sides with the model that was high on him.

| judge | n | sides with WAR (90% range) |
|---|---|---|
| success rate on his plays (neither model uses it) | 682 | 50% (47 to 53) |
| same, players who changed teams | 167 | 56% (49 to 62) |
| his team's unit in games he missed | 466 | 47% (44 to 51) |
| WAR's own next value | 682 | 67% (64 to 70) |
| VOE's own next value | 682 | 43% (39 to 46), so 57% for VOE |

Each model's own yardstick favors itself, as expected. On the success-rate judge:

| group | n | sides with WAR |
|---|---|---|
| offense | 146 | 50% (43 to 57) |
| defense | 536 | 50% (47 to 54) |
| WR / TE / DL | 52 / 52 / 79 | 54% / 60% / 54%, each range includes 50 |
| LB | 78 | 40% (32 to 49) |
| DB | 379 | 52% (48 to 56) |
| main reason: hits bonus | 55 | 36% (26 to 47) |
| main reason: three seasons | 69 | 64% (54 to 73) |
| main reason: named plays | 481 | 52% (48 to 56) |

QB and RB are too few to read. About 20 cells were read, so one or two outside 50 are expected by chance. The three-seasons cell points the other way on "games he missed" (40%, 28 to 52).

**The rule test** (learn from earlier seasons which model to trust by position and direction): with a made-up effect of 0.4% less error, the rule was found in 1 of 200 tries; at 1.8%, in 36. Recorded as **can't see it**; the real answer was not opened.

## 4. Ten cases

Percentiles within position and season. These illustrate; they are not the verdict. Full figures: [cases.txt](cases.txt).

| player, season | WAR / VOE | what each saw | switch | next season |
|---|---|---|---|---|
| Kyle Juszczyk, RB 2023 (split 5 seasons) | 34 / 82 | VOE: efficient on 22 touches. WAR: few touches, little over replacement | baseline alone moves WAR to 87 | success rate 67th; WAR 13th, VOE 66th |
| Kareem Hunt, RB 2023 | 74 / 16 | WAR: 156 touches add up over replacement. VOE: -0.04 points a run | situation with baseline | unit worse without him (86th); WAR 84th, VOE 40th |
| Cooper Kupp, WR 2020 | 41 / 83 | VOE carries 2018-2019; WAR reads 2020 only | three seasons, with shrinking | both about 100th |
| Evan Engram, TE 2023 | 29 / 80 | 143 targets, +0.08 points each | three seasons, with shrinking | success 11th; WAR 9th, VOE 65th |
| Matthew Stafford, QB 2022 | 17 / 72 | a bad half season beside a strong 2021 | luck with three seasons | success 56th; WAR 79th, VOE 75th |
| David Onyemata, DL 2019 | 78 / 42 | WAR: good results with him on. VOE: 14 sacks and hits, few other plays | named plays | WAR 90th, VOE 94th |
| Jeffery Simmons, DL 2022 | 46 / 84 | VOE: 22 sacks and hits, 7 passes defended, 9 tackles for loss. WAR: average results with him on | named plays | WAR 53rd, VOE 66th |
| Deion Jones, LB 2017 | 12 / 77 | VOE: 13 passes defended or intercepted. WAR: offenses did well with him on, and few hits | hits bonus with named plays | success 81st; WAR 55th, VOE 86th |
| Jordan Poyer, DB 2023 | 95 / 5 | WAR: three seasons of good results with him on. VOE: 4 passes defended or intercepted | named plays | success 60th; WAR 95th, VOE 2nd |
| Jaire Alexander, DB 2022 | 6 / 98 | VOE: 19 passes defended or intercepted. WAR: poor results with him on | named plays | success 51st; WAR 19th, VOE 60th |

## 5. What each model should learn (proposals only, none built)

**VOE**
1. **Show this season beside the three-season number, and save this season's play counts.** Evidence: three seasons alone closes half the gap for 39% of flagged offensive players. The saved counts are three-season totals, so any reader that multiplies them inflates veterans (WAR's board VOE column, by up to 1.75 times; it flags 166 offensive players where a one-season count flags 135). Test: new columns only; then which forecasts next season's success rate better, walked forward. Distinct: it sharpens VOE's own question, "did he do his job this season". Claude: 30% that one season forecasts as well.
2. **Say how far a defender's number can be trusted,** as WAR does with its grade. Evidence: a defensive back's VOE from odd weeks barely matches even weeks (0.13). Test: does a grade-weighted value forecast next VOE better than the bare one. Distinct: uses VOE's own events only. Claude: 75%.

A third isn't proposed; nothing else here points at one.

**WAR**
1. **Fix the board's comparison column and flags** (this-season counts; flags on the shown column). A plain fault, not a valuation change. Evidence above. Test: every value column identical before and after.
2. **Check the hits bonus against the next season** for linemen and linebackers. Evidence: the 55 split players whose main reason was the bonus sided with WAR 36%; one cell of about 20, so it may be chance. Test: planted size first, then WAR with and without the bonus on missed games and next season. Distinct: it is WAR's own "with him out" yardstick. Claude: 25% the bonus hurts.
3. **Pull a defensive back's number harder toward average, and show how little it repeats.** Evidence: odd against even weeks 0.23, and 32% flagged. Test: a stronger pull chosen on earlier seasons, scored on missed games and split halves. Distinct: still only points on the plays he was on. Claude: 40%.

## The case against

- "Explained" is a low bar here: the defense's big switch is the difference between the two models' evidence.
- Gaps are in percentiles, so a small value difference in a crowded position looks large.
- The success-rate judge for defenders is an on-field measure, closer in kind to WAR. It still split evenly.
- The luck comparison is an upper bound and says little where the two share plays.

## Technical calls the CEO can veto

- A gap is the difference in within-position percentiles; "explained" allows any one or two switches.
- The planted check's noise is the size of a half-season rating's own luck.
- The rule test fits one straight line a position.
- "With him out" is his team's points a play in games he missed against games he played.
- A player split both ways isn't a repeat case; a repeat needs the same direction twice.
- The flag bug wasn't fixed, because the separation test failed.

## What went wrong

- The planted check failed for the small switches (section 2).
- The I1593 independent rebuild first joined each game's two offenses into the opponent number; fixed, then it matched.
- The part 2 rebuild first left backs' replacement level out (1% against 21%) and lacked 2016 for the three-season average (34% against 39%); both were faults in the check. It now gives 21% and 40%.
- One back-season in the switch build differs from saved WAR by 0.0007 points a play; VOE's three defensive jobs, recounted for the half samples, differ from the saved values by up to 0.8 points in a season (correlation 0.9999).
- The first lists had blank names for players gone before 2024.
- One script took 4.5 minutes.

## To rerun

From `pcf/`: `without_voe.py`, then `switches.py`, `halves.py`, `analyze.py`, `who.py`, `cases.py` with one scratch folder as the argument; `without_voe_check.py` and `check_part2.py` rebuild.
