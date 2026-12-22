# The funnel pilot's data: every column, and when it's known

Files: `<data>/interim/funnel/<stage>/`, built once by `build_data.py` and checked against hashes on every score.

| Stage | Seasons in the file | Scored on |
|---|---|---|
| `haiku` | 2013-2020 | 2019, 2020 |
| `sonnet` | 2013-2022 | 2021, 2022 |
| `final` | 2013-2024 | 2023, 2024 |

2025 is never read. One row per regular-season game for each rostered running back (fullbacks included), wide receiver and tight end, whether or not they played (game-day inactives are rows too).

"The run" is participation's Saturday forecast run (the day before kickoff; Wednesday for a Thursday game), in `run_at`.

## `rows.parquet`: known before kickoff (a try's `now`)

| Column | What it is | Known |
|---|---|---|
| `gsis_id`, `game_id` | player and game ids | schedule, roster |
| `season`, `week` | | schedule |
| `gw` | the week's number counted across seasons (order by this) | schedule |
| `run_at` | the forecast's moment | |
| `team`, `opponent`, `pos` (`RB`, `WR`, `TE`) | | start of the week (roster) |
| `home`, `rest` | home flag; days since the team's last game | schedule release |
| `years_exp`, `rookie_year`, `draft_number`, `age`, `height`, `weight` | | before the season |
| `report_status`, `practice_status` | the injury report; empty if it reached the file after the run | by `run_at` |
| `shipped_targets`, `shipped_carries` | **the forecast to beat**, given they play: walk-forward, empty before 2017. 2017-2018 are the same method, not part of the saved history | the run |
| `p_active`, `p_snap`, `snap_hat`, `share_hat` | participation's chance they're active; chance of a snap; snap share if they play; unconditional snap share. Walk-forward, 2016 on | the run |
| `team_targets_fc`, `team_carries_fc` | the shipped forecast of the team's targets and carries (from the two teams' last 8, fit on earlier seasons), 2014 on | the run |
| `team_targets_r`, `team_carries_r` | the team's last-8 means | after its last game |
| `o_a_targets_r`, `o_a_carries_r` | what the opponent allowed, last-8 means | after its last game |
| `hist`, `games_played`, `season_last` | games they played before (capped at 8; uncapped); the season of their last one. **`hist` is empty, never 0, for a player with no earlier game** | after their last game |
| `targets_r8`, `carries_r8`, `snap_r8`, `t_sh_r8`, `c_sh_r8`, `snap_last` | their last-8 means of targets, carries, snap share, share of team targets, share of team carries; snap share in their last game. Games before this one only | after their last game |

## `outcomes.parquet`: what happened (a try sees these for earlier weeks only, in `past`)

| Column | What it is | Known |
|---|---|---|
| `played` | they took an offensive snap (only these rows are scored) | after the game |
| `targets`, `carries` | **the targets of the forecast** (two-point tries left out) | after the game |
| `offense_snaps`, `snap_share`, `team_snaps` | | after the game |
| `team_targets`, `team_carries` | the team's totals | after the game |
| `receptions`, `rec_yards`, `air_yards`, `rush_yards` | | after the game |
| `rz_targets`, `rz_carries`, `gl_carries` | inside the 20; inside the 20; inside the 5 | after the game |
| `inactive` | they were a game-day inactive. **Only marked from 2019: before that it is false for everyone.** For earlier seasons use `~played` (rostered, no snap), which is broader | 1 hour before kickoff (after the run) |
| `spread`, `total_line` | the betting line: the team's spread in betting sign (-3.5 = favoured by 3.5) and the total | at kickoff (after the run) |
| `team_score`, `opp_score` | final score | after the game |

`past` is `rows` and `outcomes` joined, for every week before the one being forecast.

## `folds.parquet`: the scorer's only

`raw_targets`, `raw_carries`, `nohist` per row and scored season: the shipped forecast's raw product as fit for that season. The scorer's baseline is a per-position line on these two inputs.
