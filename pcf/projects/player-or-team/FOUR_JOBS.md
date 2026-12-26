# VOE and WAR: four jobs

2026-12-26, a Sonnet session for the strategy chat. Branch `claude/voe-war-four-9debcf`. Seasons through 2024; the 2025 vault stayed closed.

## In short
1. **The corrected VOE table exists as version 3. Nothing reads it yet.** Only run defense changes, and it changes a lot. **Recommendation: switch, as one planned step that rebuilds WAR and compares it first.**
2. **Both ideas missed their pass rules** (I1251, I1252) and are in Killed.
3. **WAR's board has a version 2** with the team's part beside each player. No value changed.
4. **The stuffed-run rules and code are written and revised after review, and H370 still can't come out "held".** No data was opened.

## 1. VOE version 3
Run `dbad2fdd4a5d4363808b90ba7ce8955f` (build `792bba1776724e6fbaabd941d579dd9e` plus next-season ranges). Registered as `job_values` 3; decision 0116. Versions 1 and 2 are untouched. Full report: [`voe_v3/report.txt`](voe_v3/report.txt).

**The corrected table is right, not better.** The old run defense had sacks inside it, and sacks helped it forecast.

| | Version 2 (the faulty code) | Version 3 |
|---|---|---|
| Defense test (error removed, 2019-2024) | +6.14% (+2.3 to +10.2) | **+4.63% (+1.2 to +8.1)** |
| Offense test | +11.85% (+4.9 to +18.7) | +11.94% (+5.0 to +18.8) |
| Run defense repeats next season | 0.55 (0.45 to 0.63) | **0.27 (0.18 to 0.35)** |
| Defense, earlier seasons 2017-2018 | +3.91% (-6.5 to +12.0) | +3.65% (-4.3 to +10.4) |

- Version 3 still beats all 20 shuffles on both sides.
- The review also had next season's run defense at +4.90% against +2.90%. I didn't rerun that one.
- The snap-count error (F1134) barely mattered: it is the step from the review's +4.56% to +4.63%.

**Which rows change** (59,677 in each):
- **Run defense:** 8,624 values, with their ranges. Over all seasons the old and new values correlate 0.69.
- **Other jobs' values:** identical.
- **Three team labels** (one back, one receiver, one unit row) differ, most likely a tie between two teams now broken the same way on every run.

**2024 run defense, 100+ chances.** Rank within the position, old → new. Full list: [`voe_v3/run_d_2024_v2_v3.csv`](voe_v3/run_d_2024_v2_v3.csv).

| Position | Rank agreement | Old top 10 still top 10 | Biggest risers | Biggest fallers |
|---|---|---|---|---|
| Linemen (200) | 0.63 | 5 | DaVon Hamilton 138→33, Mazi Smith 161→57, John Jenkins 191→98 | Trey Hendrickson 3→130, Will Anderson 1→15, Danielle Hunter 4→29 |
| Linebackers (148) | 0.59 | 4 | Jack Campbell 108→36, Roquan Smith 119→58, Demario Davis 136→68 | Kyle Van Noy 1→100, Andrew Van Ginkel 4→52, Jonathan Greenard 3→27 |
| Defensive backs (220) | 0.71 | 6 | Tre'von Moehrig 45→12, Mike Jackson 144→67 | Chamarri Conner 16→162, Keisean Nixon 12→70 |

The fallers are pass rushers, as expected. The values also spread about half as much (standard deviation 0.0053 → 0.0030 points a chance).

**Who reads `voe/job_values`**

| Reader | Version |
|---|---|
| `war/data.py` (the only reader through the gateway) | 1 |
| `voe/next_range.py` (its default input) | 1 |
| `fantasy-projections/explore/02_frame.py`, `natural-experiments/explore/stars.py`, `retro/batches/n17_voe.py`, `n24_g4_i613.py`, `n30_common.py`, `team-strength/explore/voe_game.py`, `war/explore/common.py` | 1 (finished explorations and batches) |
| `player-or-team/new_ideas/common.py`, `player-or-team/ideas_rebuild.py` | 2 |
| Nothing | 3 |

**The failing test.** `test_published_values_use_no_later_plays` (2018, 2021) still fails on `run_d`, because it reads version 2 through `new_ideas/common.py`. Pointed at version 3 inside one test process, both seasons pass. Moving that pin fixes it.

**Recommendation: switch.** A number called run defense shouldn't be half sacks. Move `war/data.py` and `new_ideas/common.py` to 3, and rebuild WAR beside its current board to see what moves before adopting it. **Not checked:** WAR on version 3, and which findings lean on the old run-defense values.

## 2. I1251 and I1252: not shown
Rules committed before the runs ([`I1251_I1252_RULES.md`](I1251_I1252_RULES.md)). Both deciding numbers were rebuilt in separate code and agree.

| Idea | Result | What the test could see | Claude had said |
|---|---|---|---|
| **I1251:** a staying receiver's teammates' points a target improve next season's forecast | +1.43% less error (-0.60 to +3.36); 708 pairs | a 3.5% gain, 8 times in 10 | 45%, +0.8% |
| **I1252:** losing a top-third pass-rushing lineman costs points | -1.68 points a game (-6.14 to +3.16): no cost seen; 58 lineman-seasons | a cost of about 7 points | 45%, +1.0 |

- **I1251** beats all 19 shuffles but its range includes zero, and it swings by season (-7.6% in 2015, +6.5% in 2016). Too small to see, not shown to be absent.
- **I1252** could only use 2013-2015 (the 2012 snap counts are empty), and could only have seen a very large effect.

## 3. The team's part on WAR's board
[`../war/build/board_2024_v2.csv`](../war/build/board_2024_v2.csv) (the board plus five columns) and [`../war/build/team_part_2024.csv`](../war/build/team_part_2024.csv) (every measured share). Code: `pcf.experts.war.team_part`; decision 0117. `board_2024.csv` is unchanged.

| Position | Beside each player (team's share, 90% range) | From |
|---|---|---|
| QB | points added a play 0.39 (0.21 to 0.60) | F1142 |
| WR / TE | points a target 0.91 (0.71 to 1.22) / 0.55 (0.25 to 0.99) | F1143 |
| RB | points a carry 0.43 (0.18 to 0.72) | F1143 |
| OL / DL / LB / DB | lineup value 0.60 / 0.15 / 0.23 / 0.38 | F753 |

- **WAR itself reads "not measured" at every position.** No share was measured on it, and none is multiplied into a value.
- **A choice to check:** for defenders the board shows lineup value, the closest thing to what WAR rates them on. F1144's per-stat shares (near zero) are in the companion table. LB and DB shares are one season's, while WAR pools seasons for them.
- A rerun of WAR doesn't refresh version 2; rerun the module after it.

## 4. Stuffed runs (H370, H371)
[`../truth-data/STUFF_RULES.md`](../truth-data/STUFF_RULES.md), `stuff_rules.py` and `made_up_2.py`, on made-up plays only.

**After the strategy chat's review:** shortest pair first; each share also reported net of its false alarms; "unblocked above beaten" reads unclear, not failed; all three causes kept. Then a second set of six new plays, committed before it was scored once.

| Planted: beaten, unblocked, wrong hole | Read on the second set, raw | Read net of false alarms |
|---|---|---|
| 45, 35, 20 (the hunch) | 51, 39, 22 | 27, 28, -18 |
| 35, 45, 20 | 45, 47, 25 | 22, 37, -15 |

- **The order still comes out wrong net of false alarms,** so the verdict reads unclear.
- **Found when planted:** unblocked defender 0.94, beaten lineman 0.82 (0.24 on the toss), wrong hole 0.55.
- **Fired with nothing planted:** unblocked 0.10, beaten 0.25 (0.76 on the draw), wrong hole 0.40.
- **One frame can't separate** a block lost long ago from no block, or a designed free man from a missed one.
- **H371's estimator works** on made-up backs for a 4-point difference; a 2-point one usually reads unclear. The model that describes the picture at the handoff isn't built.
- Column names, team codes and angle conventions are from memory and unchecked. `standardise` has never run.

## Tests
VOE: 22 pass, 2 fail (the pinned-version test above). WAR: 20 pass. Core, layout and config: 96 pass.

## Noticed, not fixed
- `CREDIT_DEEPER_RULES.md`'s "what a unit loses" joins snap counts (OAK, SD) to plays (LV, LAC) by team code, which drops the Raiders 2016-2019 and Chargers 2016. The strategy chat reran it with the codes fixed: no conclusion changes.
- `rct.shuffled` isn't repeatable from its seed (an unordered `group_by`).
- `projects/voe/explore/first_look.py` and `games_missed.py` have the same play-number snap count (old explorations).

## For the CEO
1. **Switch readers to VOE version 3?** Claude says yes, with a WAR rebuild compared first.
2. **H370:** from one frame it will most likely read "unclear", because the wrong-hole flag can't be made reliable. Run it on the 2020 file anyway, or hold its verdict until a source shows the back's path? Claude suggests running it for the beaten and unblocked shares, and holding the verdict.
