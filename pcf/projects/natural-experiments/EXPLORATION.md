# Natural experiments: exploration, stage 1

Run on 2026-12-24. Plan and odds: [KICKOFF.md](KICKOFF.md). Method, committed before any outcome or count was read: [METHOD.md](METHOD.md). Seasons 2012-2024 only. No new football claim was tested.

## In plain words
**No-go, by the rule written before the run.** The rule needed three kinds of change that could see an effect we'd care about, with empty fake dates. **None can.** The other half of the rule did pass: all three known answers came back.

- **The table is built.** Injuries, benchings, suspensions, coach changes, trades and run-game changes, each dated, with what else changed around it.
- **Truly clean changes are rare.** Football changes several things at once. Of 210 starting-QB injuries we could grade, 10 had nothing else major within two games. Of 21 in-season head-coach firings, 2.
- **One change tells us very little.** A team's points a play move by about 0.2 from noise alone when we compare "after" with "before". Seeing a 0.02 effect takes about 600 independent changes; 0.03 takes about 300; 0.04 about 150. (That is arithmetic from the noise measured on fake dates.)
- **Teams that change something were already playing worse.** Before a coach or coordinator was replaced, the team was 0.09 points a play behind similar teams. A before-and-after on a firing compares a slump with what follows it.
- **The method does find big things.** With the looser rule below, a starting QB out costs 0.052 points a play, against our 0.056.

## Go or no-go
| Condition | Version 1 (as written, decides) | Version 2 (sensitivity) |
|---|---|---|
| Kinds with a row that has enough clean changes and empty fake dates (need 3) | **0** | **0** |
| Known answers recovered (need 2 of 3) | 3 of 3 | 3 of 3 |
| Verdict | **No-go** | **No-go** |

**Version 2 was added after the first grading run**, and is logged in METHOD.md. Version 1 counts any two starters moving on the same side within five games as "something major". That left about 3 teams to compare each change with (5 were asked for), and those were the healthy, winning ones. Version 2 drops that one rule. It was written before any real effect was read.

## The kinds: counts
Regular season. "Gradeable" means dated, with a known reason, in the graded years. "Clean" is version 1.

| Kind | All listed | Gradeable | Clean | Clean with no other starter moving | Seasons |
|---|---|---|---|---|---|
| A. QB out (health) | 264 | 210 | 10 | 3 | graded 2016-24 |
| A. lead back out | 309 | 260 | 28 | 4 | |
| A. top receiver out | 209 | 184 | 17 | 6 | |
| A. tight end out | 224 | 182 | 20 | 3 | |
| A. lineman out | 1361 | 1165 | 101 | 32 | |
| A. key defender out | 1129 | 968 | 91 | 32 | |
| A. hurt in the game | 963 | 749 | 92 | 28 | |
| B. suspension | 40 | 40 | 3 | 2 | 2013-24 |
| C. head coach | 21 | 21 | 2 | 2 | 2012-23 |
| C. offensive coordinator | 25 | 23 | 4 | 1 | 2012-24 |
| C. defensive coordinator | 11 | 8 | 2 | 1 | 2012-23 |
| D. trade, giving team (starter) | 62 | 62 | 4 | 1 | 2013-24 |
| D. trade, receiving team (starter) | 62 | 62 | 7 | 1 | |
| E. rule change | 8 | not graded | | | listed only |
| F. same back, new line | 52 | 52 | 21 | | 2014-24 |
| F. same line, new back | 52 | 52 | 31 | | 2014-24 |
| G. guarantees run out | 2193 | not graded | | | listed only |
| H (added). QB benched | 134 | 131 | 8 | 3 | |
| I (added). starter back after 3+ games | 899 | 744 | 40 | 8 | |

Not graded because nothing on disk says why: 2,171 non-QB starter absences with unknown reason, 45 traded, and 73 QB changes. A missing injury report was not read as healthy.

## The grades (clean changes)
- **Used:** the changes that had enough games before them and a team to compare with.
- **Alike before:** were changed and matched teams level, and moving the same way, over the four games before?
- **Fake dates:** pretend the change happened where it didn't. Does the method find nothing?
- **Smallest visible:** the smallest effect found in 8 of 10 tries. It has to be no bigger than the size worth seeing.

Sizes are points added a play unless said.

| Kind | Worth seeing | V1 used | V1 alike | V1 fake | V1 smallest visible | V2 used | V2 alike | V2 fake | V2 smallest visible | Grade |
|---|---|---|---|---|---|---|---|---|---|---|
| A. QB out | 0.04 | 7 | no | fail | 0.196 | 124 | no | pass | 0.050 | couldn't see it |
| A. lead back | 0.02 | 20 | yes | fail | 0.166 | 130 | yes | pass | 0.047 | couldn't see it |
| A. top receiver | 0.02 | 13 | yes | pass | 0.193 | 91 | yes | fail | 0.059 | couldn't see it |
| A. tight end | 0.02 | 14 | no | fail | 0.204 | 88 | yes | pass | 0.050 | couldn't see it |
| A. lineman | 0.02 | 61 | yes | fail | 0.091 | 523 | no | fail | 0.040 | couldn't see it |
| A. hurt in game | 0.02 | 61 | yes | fail | 0.102 | 415 | no | pass | 0.025 | couldn't see it |
| A. key defender | 0.02 | 60 | yes | pass | 0.095 | 475 | no | fail | 0.039 | couldn't see it |
| B. suspension | 0.03 | 3 | no | fail | 0.296 | 19 | no | pass | 0.116 | couldn't see it |
| C. head coach | 0.03 | 2 | yes | fail | 0.165 | 11 | no | fail | 0.123 | couldn't see it |
| C. offensive coordinator | 0.03 | 3 | no | fail | 0.104 | 8 | no | fail | 0.113 | couldn't see it |
| C. defensive coordinator | 0.03 | 2 | no | fail | 0.201 | 4 | no | fail | 0.200 | couldn't see it |
| C. pooled | 0.03 | 7 | no | fail | 0.115 | 23 | no | pass | 0.074 | couldn't see it |
| D. giving team | 0.02 | 4 | no | fail | 0.149 | 25 | no | fail | 0.082 | couldn't see it |
| D. receiving team | 0.02 | 7 | no | pass | 0.095 | 44 | yes | pass | 0.057 | couldn't see it |
| F. same back, new line (run plays, season) | 0.02 | 21 | yes | fail | 0.058 | as V1 | | | | couldn't see it |
| F. same line, new back (run plays, season) | 0.02 | 31 | no | fail | 0.052 | as V1 | | | | couldn't see it |
| H. QB benched (not counted) | 0.04 | 8 | no | fail | 0.165 | 84 | no | pass | 0.055 | couldn't see it |
| I. starter back (not counted) | 0.02 | 33 | yes | fail | 0.108 | 394 | no | pass | 0.028 | couldn't see it |
| Lineman, time to throw, seconds (second outcome) | 0.02 | 55 | no | fail | 0.138 | 489 | no | fail | 0.052 | couldn't see it |
| QB out, pass rate over expected, points (second outcome) | 1.5 | 7 | yes | fail | 10.9 | 124 | no | pass | 1.79 | couldn't see it |

**No clean row passes in either version.** In version 2, two rows using *all* changes can see their size and have empty fake dates (QB out; hurt in game). Neither is alike before, and all-changes rows don't count. The nearest clean row is "hurt in game": 0.025 against 0.02.

## The three known answers
Real effects were read only here. Intervals are 90%.

| Known | Our size | V1 clean | V1 all | V2 clean | V2 all |
|---|---|---|---|---|---|
| Starting QB out or benched, points a play (F633, F653) | -0.056 to -0.059 | -0.082 (-0.158, -0.001), n=15 | -0.033 (-0.056, -0.011), n=228 | **-0.052 (-0.077, -0.029)**, n=208 | -0.058 (-0.079, -0.039), n=269 |
| Lineman out, time to throw, seconds (F656) | -0.024 | -0.012 (-0.059, +0.035), n=55 | -0.014 (-0.033, +0.005), n=682 | -0.019 (-0.039, +0.001), n=489 | -0.029 (-0.046, -0.012), n=910 |
| Backup QB, pass rate over expected, points (F390) | -1.73 | -1.59 (-4.25, +1.31), n=15 | -1.72 (-2.73, -0.77), n=228 | -1.62 (-2.62, -0.66), n=208 | -1.54 (-2.40, -0.70), n=269 |

All are recovered: right sign, our size inside the interval. Read them with care:
- **Version 1 clean is weak support.** Its intervals are so wide that almost any answer would fit, two of the three include zero, and its fake dates did not come back empty.
- **The lineman answer is the weakest.** Its fake dates are off by -0.014 seconds in both clean versions, more than half the effect.
- The QB and pass-rate answers hold up in version 2, with fake dates empty.
- They were found on the same seasons. This shows the method works, not that they are true.

## Addition: what kind of star was absent
Asked for by the strategy chat after the first report, and logged in METHOD.md before any split. **No outcome is compared between these groups**; H333 and H334 wait for the CEO's confidence. Outcomes had been read for stage 1 by then, none split this way.

`changes.csv` now has three columns for kinds A, B and D: `box_rank`, `value_rank` (with `value_source`) and `role_label`, plus `pos`. "Top fifth" means above 0.8 at his position. One absence counts once.

**How far the two ranks agree** (gradeable absences):

| Position | Absences | With box rank | With our value | Rank correlation | Box top fifth also top by value (both ranks) |
|---|---|---|---|---|---|
| QB | 212 | 206 | 169 | 0.63 | 29 of 40 |
| RB | 314 | 311 | 238 | 0.57 | 102 of 161 |
| WR | 315 | 313 | 258 | 0.62 | 111 of 177 |
| TE | 218 | 215 | 172 | 0.51 | 65 of 108 |
| OL | 1395 | none | 1124 | | |
| DL | 122 | 122 | 106 | 0.76 | 62 of 76 |
| LB | 355 | 353 | 292 | 0.45 | 78 of 173 |
| DB | 948 | 936 | 778 | 0.23 | 184 of 358 |

**The grid**, all positions but OL, absences with both ranks:

| Box score | Our value | All | Clean, v1 | Clean, v2 |
|---|---|---|---|---|
| top fifth | top fifth | 631 | 59 | 375 |
| top fifth | rest | 462 | 47 | 249 |
| rest | top fifth (the box score misses him) | 229 | 27 | 135 |
| rest | rest | 690 | 69 | 394 |

OL, by our value only: top fifth 347 (clean 44, 210), rest 777 (63, 407). The grid by position is in [stars_grid.csv](explore/stars_grid.csv).

**What is too small to use**
- **By position, almost every cell.** At the noise measured above, a 0.04 gap in points a play needs about 150 changes in each group, and more to compare two groups. In version 2 clean, the only cells that large are both-rest at DB (161) and the two OL cells (210 and 407). Under version 1, none is.
- QB "stat line but not value" has 9 clean absences (version 2), tight end "value but not box" 2, DL "value but not box" 2.
- **Pooled over positions** the four cells are large enough in version 2 for a 0.05 gap at best, and mix positions whose absences are not worth the same.

**Read the ranks with these in mind**
- **"Top fifth" is wide here.** The population includes backups, so about half of absent running backs, receivers and tight ends are in the box-score top fifth. The percentiles are saved, so a stricter cut needs no rebuild.
- **Our value starts late.** It needs a completed season: VOE from 2017, WAR from 2018. Earlier changes are empty, not zero. WAR's lineman values are mostly the team's (F745).
- **Roles** come from version 1, which has none for QB or OL, and none before 2017.
- **Defensive linemen are few** because the table's defense rows need an 80% snap share (or an in-game injury), which linemen rarely have.
- **Week 17 or 18 rest** can sit in these rows as a health absence.

## Odds against results
| Claim | Odds and range | Result | Verdict |
|---|---|---|---|
| I1173: at least two of three known answers come back | 75%; middle 2, 80% 1 to 3 | 3 of 3 | **Held**, weakly (see above) |
| I1174: at least three kinds pass their grade | 65%; middle 3 kinds, 80% 1 to 5 | 0 kinds, either version | **Failed**, outside the range |
| I1175: coach and play-caller changes fail "alike before" | 60%; middle -0.03 before the change, 80% -0.07 to +0.01 | Pooled: fails. Level -0.087 (v1, n=7), -0.124 (v2, n=23), -0.167 (all, n=47) | **Held**; the gap is bigger than the range allowed |

Each coach row, clean: version 1, the head-coach row passes "alike before" on 2 changes, which says nothing; the offensive coordinator fails on level (-0.066); the defensive coordinator fails (0.205 more allowed than matched teams). In version 2 all three fail. The direction over the four games (getting worse) is -0.03 (-0.15, +0.08) in version 1 and -0.11 in version 2.

"Used by a later page or build" (60%) can't be scored yet.

## What we could do next (the CEO's and the strategy chat's call)
- **Stop here**, and keep the table as a lookup. Any later causal test can start from these dated rows.
- **Ask only big questions of it.** Effects near 0.05 (a QB) can be seen. Most other single changes can't.
- **Pick outcomes closer to the change** than the whole side's points a play, such as a lineman's effect on pressure or a receiver's on the other receivers' targets. Less noise per change. Each would need its own method and fake dates, written first.
- **Pool kinds that share a mechanism**, to reach a few hundred changes.

## The case against
**Against the no-go:**
- The "worth seeing" sizes (0.02 to 0.04) are Claude's. At 0.05, several version 2 rows would see it.
- The fake-date sizes are likely too cautious. Few eligible teams means the same fake games repeat (about 3 options a change in version 1, 5 to 20 in version 2). Real intervals came out tighter in places: for linemen, time to throw has an interval of ±0.020 s and a smallest visible size of 0.052 s, where about 0.030 s would be expected.
- The matched difference is one estimator. One that models the slump directly might see more.

**Against the known answers:**
- "Our size inside the interval" rewards wide intervals.
- Version 2 was added after fake-date results were seen. It moved all three answers toward what we expected. It decides nothing here.
- In version 1 with all changes, the QB cost is -0.033, well under 0.056, and only the edge of its interval reaches our size.

**Against "teams that change were already worse":** matching uses form from before the four games, so a gap in those games can be a real slump. It can also be who is left to compare with: teams with no change tend to be the healthy ones. The gap is much smaller for injuries in version 2 (0.00 to 0.06) than for coach changes (0.10 to 0.19), which argues the coach gap is mostly real.

## What is unverified or missing
- **The coordinator list is hand-built** (31 dated, 5 undated) from ESPN transactions and Wikipedia notes, with no second source. A head coach taking or giving up play-calling can't be seen at all.
- **Rule changes are listed from memory**, not checked against anything on disk.
- **Reasons were not checked row by row.** A few known cases were right (McCaffrey's trade, the 2022 and 2023 firings). One is wrong: Zach Wilson in week 12 of 2023 is listed as out for health and was benched. "Named hurt in the previous game" can mislabel a benching.
- **A change in a team's first two games is not listed** (for example Aaron Rodgers, 2023), because the usual starter is read from earlier games that season.
- **Comparison teams are reused** across changes, and the intervals don't count that.
- **The planted-effect check run into the table is only a wiring check** now (METHOD.md, changes 2). The smallest visible sizes come from the planted fake draws.
- **The same-team-earlier fake date often could not run** (under 20 cases), mostly in version 1.
- **The per-change noise figures** (600, 300, 150 changes) assume independent changes. Real ones are not quite, so the true counts are higher.

## Proposed rows (not added to any shared file)
**IDEAS.md:** close I1173 (held), I1174 (failed), I1175 (held), with the numbers above.

**FINDINGS.md:**
- **F1060** (team, method): three known answers come back under one matched before-and-after method (QB out -0.052 points a play, -0.077 to -0.029; backup pass rate -1.6 points; lineman time to throw -0.019 s, interval touching zero). Version 2 of the method, 2016-2024.
- **F1061** (team, method): an in-season change of one thing can't be graded at 0.02 to 0.04 points a play on free data: clean cases are too few, and about 150 to 600 independent changes are needed. No kind of change passed.
- **F1062** (team, coach): teams that replace a coach or coordinator in season were already 0.09 to 0.12 points a play behind matched teams over the four games before (version 1: 7 clean changes; version 2: 23; all 47: 0.17). Don't read a plain before-and-after on a firing as the new coach's effect.

No new idea ids are used.

## Files and how to re-run
All in [explore/](explore/), run from `pcf/` with `PYTHONPATH=src` and `PCF_DATA_DIR` set. Two full runs gave identical CSVs.

| Script | Writes |
|---|---|
| `events.py` | `changes.csv` (the table), `major.csv`, `listed.csv`, `seasons_changes.csv`, `counts.csv` |
| `grade.py` | `grades.csv` (both versions, clean and all) |
| `known.py` | `known.csv` |
| `stars.py` (after `events.py`) | adds the star columns to `changes.csv`; `stars_grid.csv`, `stars_agree.csv` |

`changes.csv`, `major.csv` and `listed.csv` are kept out of git; `events.py` rebuilds them in seconds. `coordinator_changes.csv` is the hand-built input.
