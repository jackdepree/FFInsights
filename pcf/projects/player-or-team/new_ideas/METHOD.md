# Method: ranking and testing I1222 to I1236

The rules are [`../NEW_IDEAS.md`](../NEW_IDEAS.md). This note says how they were carried out, and every choice or change, each dated and written **before any result it affects**.

## Run it
```
$env:PYTHONPATH = "src"                       # from pcf/
$env:PCF_DATA_DIR = "<main checkout>/pcf/data"
$env:LINK_RULE_DIR = "<temp>/pcf/projects/maps/chains/link_model"
python -X utf8 projects/player-or-team/new_ideas/build.py    # once; new files under interim/voe_new_ideas/
python -X utf8 projects/player-or-team/new_ideas/checks.py
python -X utf8 projects/player-or-team/new_ideas/rank.py
python -X utf8 projects/player-or-team/new_ideas/test.py
python -X utf8 projects/player-or-team/new_ideas/team.py
python -X utf8 projects/player-or-team/new_ideas/after.py   # exploratory, after the results
```
`LINK_RULE_DIR` is a copy of the simple rule taken with `git archive claude/link-grid-347837 pcf/projects/maps/chains/link_model pcf/projects/maps/chains/grid_model`, without `sealed/` or `check_values.parquet`. None of its code is committed here. Its fitted coefficients are in [`coefficients.json`](coefficients.json).

## Choices and changes (all 2026-12-25, before the ranking and before any real link)
| # | What | Why |
|---|---|---|
| 1 | **The published defense values are one season, shrunk**, not three (`voe/ladder.py`, `DEF_CFG`). The test holds the published value as it is | The rules file says "three seasons"; that is true of the offense only. "Published" is what counts |
| 2 | **I1222's pressures are per pass play he was on the field for** (dropbacks). The grid's "pressures per snap" divides by all defensive snaps | The idea's own words |
| 3 | A run play "short of success" is one with EPA of zero or less (nflverse's `success`), on VOE's run plays, with all eight tackle columns | So the stop and the job use the same plays |
| 4 | Ingredient floors are the grid's where the stat is in `stats.csv`. New ones: run stops 150 run-play snaps, pressures 150 pass plays. I1225's ingredient is the published rush value at 300 pass snaps | Floors weren't named |
| 5 | **Linemen's floor: 300 plays on the field** each season | `FLOOR` has none for linemen |
| 6 | Linemen have no published job value: only the one-season plus-minus is held | As the rules say |
| 7 | A player's position is VOE's on-field group in the ingredient season | One position a row |
| 8 | A draw of whole players gives each player a Poisson(1) count, the same count in every idea | So ideas are compared on the same draws |
| 9 | False discovery: two-sided p from link / bootstrap sd, Benjamini-Hochberg at 10% over the 15 pooled links | As the grid did it |
| 10 | The rule's inputs for an ingredient follow the grid: both stats filtered to the position in each season; `r_ab` uses only whether a player has a job rate next season, never its size | The ranking must not see the link |
| 11 | Claude's ranking breaks tied odds as ties (average ranks). Its top five is I1222, I1224, I1225, I1227, I1234 | No ties straddle fifth place |
| 12 | **Walk-forward:** to forecast season t (2020-2024), fit on rows whose next season is before t, one fit per position and job (published value alone, or with the ingredient; ordinary least squares, no season centring). Gain = the drop in summed squared error, in %; two jobs are averaged by pairs. Linemen's "published value" is the one-season plus-minus | Ingredient scales differ by position |
| 13 | **Movers:** main team (most plays on the field) differs between s and s+1. The split's links are centred on their own rows | |
| 14 | **Ranking's score:** Spearman of each ranking against the measured sizes in the stated direction; its 90% range, and the top five against the other ten, use the same 1,000 player draws as the links. Random orders: 1,000 shuffles against the measured sizes | |
| 15 | **The new value** (team test; written after the main test, before any team result). For each top-five idea that held: new value of season s = published value + b x (A - position mean), with b per position from least squares of next-season rate on the published value and A, both centred on position and season, on pairs that ended by season s only (30+ pairs, else b = 0). A snap-rate ingredient is shrunk toward its position mean by n/(n + floor) first; the published rush value (I1225) is shrunk already. A player without the ingredient keeps his value. Only DL and LB change. The published value's own weight stays 1, which underweights b if anything | "Weights fit on earlier seasons only, shrunk". One design, no search |
| 16 | **The two gains.** VOE: `rct.versus(new, published)` on the defense sum, 2019-2024. WAR: the share of walk-forward squared error that gate WAR (unit's last value, season to date, VOE's projection, gate WAR) with the new VOE projection removes from the same with the old; 90% from teams. The gate's partial r is shown with both | "Either gain", and WAR reads VOE's value in its projection (`Pv`), not in its own ratings |

## The test, exactly
- A row: player, season s (2016-2023; PFR ideas 2018 on). Job rate at its floor in s and s+1. Positions with under 60 pairs are left out.
- The link: partial correlation of the ingredient (s) with the job rate (s+1), the published value (s) and the one-season rate (s) held, centred on position and season. Positions pooled by adding their centred sums. I1226: the pairs-weighted average of its two jobs' links.
- 90% range: 5th and 95th percentiles of 1,000 draws of whole players.

## Checks (step 1)
| Check | Result | File |
|---|---|---|
| The rule's copy gives its 7,661 frozen `smart` forecasts | largest gap 0.000000 | `checks.py` |
| This player-week table gives the grid's own rule inputs (four links) | largest gap 0.00000 | `checks.py` |
| Weekly job sums equal VOE's job tables | gap under 1e-13 | `checks_rebuild.csv` |
| Published value of season s rebuilt from plays up to s only, every job and season, joined one to one | no row missing; gaps in the csv | `checks_rebuild.csv` |
| Linemen's plus-minus against WAR's saved rate | r 0.9998, largest gap 0.002 | `checks_rebuild.csv` |
| Shuffled: ingredients swapped within position and season, 200 times | means within 0.01 of zero | `checks_shuffled.csv` |
| Planted: fake links of 0, 0.05, 0.10, 0.20 | come back within the range's noise (one draw each) | `checks_planted.csv` |
| Smallest link found 80% of the time (90% range clear of zero) | 0.06 to 0.20 by idea | `checks_smallest.csv` |
| Pair counts | | `checks_counts.csv` |

**One thing that went wrong in the build.** The first job-week cache dropped run-defense credits earned in weeks with no run snap (a tackle for loss on a pass play). The rebuild check caught it. That cache was this task's own new file; it was deleted and rebuilt before anything read it for a result. No file that existed before was touched.

**Limits of the leak check.** The offense's outcome (`sresid`) is read from VOE's cache, which its build fits on earlier seasons only; that fit wasn't redone here.
