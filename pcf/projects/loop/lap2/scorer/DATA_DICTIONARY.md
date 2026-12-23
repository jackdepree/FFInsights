# What a try may read

A try gets `data`, and asks for tables by name: `data["snaps"]`. Each is a polars frame. Nothing else
is readable: no files, no network. The opponent's own inputs and the outcomes are not in `data`.

**Ids.** `gsis_id` is the player, `game_id` the game, `team`/`posteam` the club. `gw` is
`season * 100 + week` (week 19 and up are playoffs).

**Return** one row per player-game you have a value for, keyed `gsis_id, game_id`, from `data["rows"]`.

## When each table is known

The column **When** decides what your column may use for a row in week W:

- **before kickoff**: the row of week W itself may be used.
- **after the game**: only weeks before W. Shift it: a row in week W never uses its own game.
- **after the season**: only seasons before W's. This season's participation or season totals don't exist yet.

The scorer checks by cutting every table at a week and running your try again. Any change to an
earlier row is refused.

Years are what the **gate** files hold (to 2024). The **search** files stop at 2022, and their
after-season tables at 2021. The **line** files run to week 13 of 2025 (after-season tables to 2024;
`pressure`, `qb_talent` and `line_ratings` end with 2024, so a column built only on them is blank for 2025).

## The tables

### rows: the player-games to fill (before kickoff, 2016-2024)
`gsis_id, game_id, season, week, gw, team, opponent, position` (WR, TE, RB).

### schedule: the games (before kickoff, 2013-2024)
`game_id, season, week, gw, game_type` (REG or a playoff round), `home_team, away_team`,
`home_rest, away_rest` (days), `roof, surface, div_game` (1 = division game), `location` (Home or Neutral).

### pregame: each team's market and staff (before kickoff, 2013-2024)
`spread` (this team's line), `total_line` (the game total), `moneyline`, `qb_id` (the starter),
`coach` (head coach). Lines are nflverse's closing figures and `qb_id` the actual starter, both settled only shortly before kickoff.

### injuries: the report (before kickoff, 2013-2024)
`report_primary_injury, report_status` (Out, Doubtful, Questionable), `practice_primary_injury,
practice_status`. Only players who are listed have a row.

### depth: the depth chart (before kickoff, 2013-2024)
`depth` (1 = first string), `depth_position`, `weeks_listed`.

### roster: the weekly roster (before kickoff, 2013-2024)
`week, team, opponent, position, birth_date, height` (inches), `weight` (pounds), `years_exp,
entry_year, rookie_year, draft_number` (empty = undrafted).

### line_ratings: the line-play expert's ratings (before kickoff, 2018-2024)
One row a team-game: `line_pass_next_game`, `line_run_next_game`, `line_pass_rest_of_season`,
`line_run_rest_of_season`, `pressure_next_game`. Walk-forward: made from earlier games only.

### qb_talent: the quarterback expert's ratings (after the game, 2013-2024)
Per quarterback and game, expected points added a dropback: `talent_epa_per_dropback`,
`next_game_epa_per_dropback`, `next_game_epa_per_dropback_rung2`, `rest_epa_per_dropback`.
Walk-forward, but **held back until after the game**: a row exists only for quarterbacks who played,
so reading this week's row would tell you who played. Use last week's.

### plays: play-by-play (after the game, 2013-2024)
`play_id, season_type, week, posteam, defteam, home_team, away_team, drive, qtr, down, ydstogo,
yardline_100` (yards from the end zone), `game_seconds_remaining, half_seconds_remaining,
score_differential` (offense's view), `wp` (offense's win probability), `play_type, yards_gained,
shotgun, no_huddle, qb_dropback, qb_scramble, qb_kneel, qb_spike, pass_attempt, rush_attempt,
complete_pass, incomplete_pass, interception, sack, qb_hit, touchdown, pass_touchdown,
rush_touchdown, fumble_lost, first_down, penalty, two_point_attempt, air_yards, yards_after_catch,
pass_length, pass_location, run_location, run_gap, epa, qb_epa, success, cp` (completion chance),
`cpoe, xyac_mean_yardage` (expected yards after catch), `xpass, pass_oe, passer_player_id,
receiver_player_id, rusher_player_id, receiving_yards, rushing_yards, passing_yards`.

### stats: each player's box score (after the game, 2013-2024)
`completions, attempts, passing_yards, passing_tds, passing_interceptions, sacks_suffered,
passing_air_yards, passing_epa, passing_cpoe, carries, rushing_yards, rushing_tds, rushing_epa,
receptions, targets, receiving_yards, receiving_tds, receiving_air_yards,
receiving_yards_after_catch, receiving_epa, target_share, air_yards_share, wopr` (a blend of the two
shares), `racr` (yards per air yard).

### snaps: on-field snaps (after the game, 2013-2024)
`offense_snaps, offense_pct, defense_snaps, defense_pct, st_snaps, st_pct` (special teams).

### qb_games: quarterback dropbacks, counted from the plays (after the game, 2013-2024)
`team, dropbacks, sacks, scrambles, hits, attempts, air_yards, adot` (average depth of throw),
`deep_attempts` (20+ air yards). Sack rate is `sacks / dropbacks`.

### pressure: expected pressure and friends per play (after the game, 2017-2024)
`play_id`, `pressure_prob, sack_prob, completion_prob, time_to_throw_exp, air_yards_exp,
rush_yards_exp`: what the situation predicts, from a model trained on earlier data only.

### ngs: Next Gen Stats, weekly (after the game, 2016-2024)
Receiving (`ngs_rec_`): `avg_cushion` (yards off at the snap), `avg_separation` (yards open at the
catch), `avg_intended_air_yards, percent_share_of_intended_air_yards, receptions, targets,
catch_percentage, yards, avg_yac, avg_expected_yac, avg_yac_above_expectation`.
Passing (`ngs_pass_`): `avg_time_to_throw, avg_completed_air_yards, avg_intended_air_yards,
avg_air_yards_to_sticks, aggressiveness, attempts, completion_percentage_above_expectation`.
**A receiving row needs five targets**, so a missing row mostly means a quiet game.

### ngs_season: Next Gen receiving season totals (after the season, 2016-2023)
`avg_cushion, avg_separation, avg_intended_air_yards, share_of_intended_air_yards, targets,
receptions, yards, avg_yac_above_expectation`. (nflverse's "week 0" rows.)

### participation: who was on the field, routes and coverage (after the season, 2016-2023)
Per play: `possession_team, offense_formation, offense_personnel, defenders_in_box,
defense_personnel, number_of_pass_rushers, offense_players, defense_players` (gsis ids,
`;`-separated), `time_to_throw, was_pressure, route` (the targeted receiver's),
`defense_man_zone_type, defense_coverage_type` (2018 on).

## What none of these can say
Who covered whom, the routes of players who weren't thrown to, motion, or anything from a paid charting service.
