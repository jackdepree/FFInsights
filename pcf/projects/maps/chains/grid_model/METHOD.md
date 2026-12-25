# The grid model: method, written before any cell is measured

2026-12-24, to [`../MODEL_RULES.md`](../MODEL_RULES.md). Files: [`stat_list.py`](stat_list.py) builds [`stats.csv`](stats.csv) (222 stats with spelled parts) and [`families.csv`](families.csv) (38 families, the split). Changes after this commit are listed at the bottom.

## Data
`play`, `player_game` and `player_play` tables, regular season only, 2006-2024 (the code filters `season <= 2024` on every read). Sources start later where they must: snaps 2013, participation and NGS 2016, PFR 2018, FTN 2022. Eras: 2006-2015 and 2016-2024, so a later source has no first-era cells.

## A cell
Stat x position x era x question. Positions: QB, RB, WR, TE, OL, DL, LB, DB, K, P (from the weekly roster), team offence, team defence. A rate is the sum of the numerator over the sum of the denominator across a season's games.

**Every cell's value is a correlation (r),** so all five questions are on one scale. Both sides have that season's average (within position) taken out, so league drift doesn't count as repeatability.

| Question | How it's measured | Unit resampled | Floor |
|---|---|---|---|
| within | Each unit-season's rate in odd weeks against even weeks | player or team | 50 unit-seasons |
| next | Season s against s+1, same main team (players); same head coach (teams) | player or team | 50 pairs |
| moved | Season s against s+1, new main team. Teams: no such cell | player | 30 pairs |
| inherit | Players: the seat is (team, position, depth rank). The old occupant's s against a **different** player's s+1 in the same seat. Teams: the pairs where the head coach changed | team | 30 pairs |
| forecast | The player's (team's) rate over his earlier games of the season (at least 3) against the yards he makes in his next game | player or team | 300 games, 30 units |

- A player-season counts when its denominator reaches the stat's floor (`floor` in `stats.csv`); for within, each half must also hold a fifth of it. Forecast needs a quarter of the floor in earlier games.
- Main team: most roster games, ties alphabetical (`pcf.validation.owners.main_team`).
- Seat rank: season volume within team and position (QB dropbacks; RB carries+targets; WR/TE targets; defenders tackles; OL snaps, else games; K kicks; P punts). Ranks kept: QB 1, RB 2, WR 3, TE 1, DL 4, LB 3, DB 4, K 1, P 1, OL 5.
- "Yards in the next game": QB passing+rushing; RB rushing+receiving; WR and TE receiving; DL, LB, DB the yards their team allows; OL and team offence the team's yards; team defence yards allowed; K kicking points; P net punt yards.

**Noise.** Each cell keeps its pair count and a standard error from 200 bootstrap draws of the units. Its weight is `1 / (se^2 + 0.05^2)`; the 0.05 floor stops a handful of huge cells deciding everything.

## The spellings
Each cell's words: position, side, count (what kind of number), event, per (the denominator), source, choices (how many other people's decisions sit between the player and the number, 0 to 3, my judgment), sign (good, bad, neutral), and the question and era. The family is **not** a part.

## The split
Families are events (a team stat sits with the player stats of the same event; receiving and passing yards are one family, `passyards`, as are catch rate and completion rate, `catching`). 60/20/20 by family count (22/8/8), assigned at random with seed 2026: 20,000 random assignments, keeping the closest to 60/20/20 within every position by *planned* cells. No value was used. K and P families happened to land in train and tune, so they have no final cells.

## Never-logged final cells, by name
Each stat lists search patterns (`aliases`). A cell is never logged when (a) `grid.csv` has no filled cell for that question whose stat or description matches, for this position or none, and (b) no line of `CONSISTENCY.md` or `FINDINGS.md` containing a digit matches the pattern together with this position (or with no position). Patterns are broad, so this errs toward "logged". Planned never-logged final cells: 356. The frozen forecasts file flags them; at least 30 must survive measurement.

## Sealing
One program measures every cell. It writes:
- `cells_open.csv`: train and tune cells, the only ones I look at;
- `sealed/final_values.parquet`: every final cell's value, se and n. Only its row count is printed;
- `sealed/final_easy.parquet`: the final cells' `within` and `next` values alone. The **warm** freeze step reads it as input (the rules' "easy answers are known"); the cold code never does.

## Forecasting and the models
Targets are r. Error: `sum w (forecast - r)^2 / sum w`. **Noise floor:** `sum w se^2 / sum w`, the score of a perfect forecaster.

**Cold** (only the spelling): targets are all five questions.
1. Rival and model 1: the weighted average for that question and position (with era pooled).
2. Ridge on the spelled parts (one-hot, plus question x position). The rules' "other answers" don't exist for an unseen stat, so this is its cold twin.
3. Matrix completion with side information: a low-rank map from the parts to the five questions, on top of model 1.
4. A small network over the parts, trained from scratch on model 1's errors.

**Warm** (the stat's `within` and `next` for that position and era are known): targets are `moved`, `inherit`, `forecast`.
- Rival: one straight line per question from the stat's `next` value (falls back to model 1 where `next` is missing).
1. Model 1 (the average, ignoring the easy answers).
2. Ridge on the other answers: `within`, `next`, their flags, per question.
3. Matrix completion: the stat-position-era by question matrix, with the easy answers filled in for target rows, plus the parts.
4. The network with the parts, `within`, `next` and their flags.

**Choosing.** Each model's settings are chosen by its error on tune. Then up the ladder: a bigger model replaces the current choice only if its gain on tune is clear of zero (95%, 2,000 resamples of tune families), the charter's tie rule. All four are frozen for the final part anyway, so the chosen one can be checked against the rest, but **only the chosen one counts**.

**Freezing.** The chosen settings are refit on train+tune, as are both rivals. Frozen: each final cell's forecast from all four models and the rival, cold and warm, and from the chosen models with the spellings shuffled (19 shuffles of whole stat spellings).

**The verdict (step 5, not run here).** Chosen model's error minus its rival's on the final cells, cold and warm; families resampled 2,000 times; 95% interval. It works if either is clear of zero in the model's favour and the shuffled-spelling copies lose the edge. Note for warm: its easy answers survive a shuffle, so only the part of its edge that comes from spellings can disappear.

**More computing?** Error on tune with 10%, 30% and 100% of the training cells (10 random draws each).

## Checks
- **Against logged numbers:** at least 10 training-side numbers from `CONSISTENCY.md` or `FINDINGS.md`, by name. Their samples and floors differ, so within about 0.1 is a match; anything further is explained.
- **Planted pattern:** +0.15 added to the r of every train and tune cell of stats with 2+ `choices`, -0.15 otherwise (a made-up fact about the spelling), then the same code. The chosen model must recover most of the 0.30 step on tune. With spellings shuffled it must find nothing.

## Changes after the first commit
All made before any final value was read; no final value has been read since.

1. **Source gaps blanked** (found from season totals, before cells were measured): 2006-08 target, air-yard and direction columns (blank on most incompletions until 2009); tackles for loss 2006-07; empty-backfield rate 2023 on. Team defence penalties were mirroring the offence's and now have their own columns.
2. **Matrix completion, warm:** the first modelling run filled the easy answers in for the forecast stats only, not the training stats. Stopped before its output was read, fixed, rerun.
3. **Planted pattern, warm:** added to the three harder questions only, so the easy answers don't carry it straight in.
4. **"Lose the edge" made exact** (in `score.py`, written before scoring): none of the 19 shuffled-spelling copies gains as much over the rival as the true spellings.
