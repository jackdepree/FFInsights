# Data dictionary

Built by the scorer's builder into `<data>/interim/loop_s2/<stage>/` (never in git). `search` stops after 2024 week 18 and holds no 2025 row. `gate` stops after 2025 week 13. Nothing from 2026 is read: every table read goes through `read_part`, which refuses a season from 2026 on (test: `test_vault_cut_off_in_code`), and the lines are filtered in the scan.

**One game-week number:** `gw = season * 100 + week` (202409 = 2024 week 9). A try is called once per `gw` with lines.

## `now` (the file `lines.parquet`): one row per real line, known before kickoff

| Column | What | Known when |
|---|---|---|
| `gsis_id, game_id, stat` | the key: `stat` is `passing_yards`, `rushing_yards`, `receiving_yards` or `receptions` | |
| `season week gw pos team opponent home rest years_exp kickoff_ts` | schedule and roster facts | schedule, weeks ahead |
| `open`, `close` | ESPN BET's real line: the (open, current) pair, see below. **`close` is the line the bet is settled against and the one the card beats; it is time-stamped only as ESPN's last update, which for 2024 median falls about 6.6 hours after kickoff. We cannot show it is a pre-kickoff number.** | `open`: unstamped; `close`: at kickoff, we believe |
| `moved` | `close - open` | with the close |
| `n_listed` | how many times the pair was listed (2 or 3) | |
| `spread`, `total_line`, `implied_total` | the game's closing spread (negative = this player's team is the favourite) and total; `implied_total` = total/2 - spread/2 | pregame table, `known_at` before kickoff |
| `<stat>_r8`, `<stat>_r3`, `<stat>_sd8` | his mean of that stat over his last 8 / 3 games played, and the standard deviation of the last 8 (all four stats as columns; `_r8` also for `targets`, `carries`, `attempts`, `snap_share`) | games strictly before this one (audit below) |
| `snap_last`, `games_played` | his offense snap share in his last game played; how many games he has played since 2016 | same |
| `team_att_r8`, `team_car_r8` | his team's pass attempts and carries per game over its last 8 games | same |
| `opp_allowed_att_r8`, `opp_allowed_car_r8` | the opponent's pass attempts and carries allowed per game over its last 8 | same |
| `report_status`, `practice_status` | the injury report as it stood a day before kickoff (empty = not on it); a later `known_at` is dropped | `known_at` at most kickoff minus 1 day |
| `shipped_targets`, `shipped_carries`, `p_active`, `p_snap`, `snap_hat`, `team_targets_fc`, `team_carries_fc` | the shipped player-opportunity forecast (run `3eb90c49...`, `rung2_saturday`) and participation's chance he plays, chance of a snap, expected snaps, and the team's forecast targets and carries | the Saturday run. **Empty for QBs and for every 2025 row**: the shipped histories end in 2024 |

**What is not here:** `qb-talent` (its histories end 2024 as well and are keyed by season, so a 2025 row would be a different column from a 2024 one; add it with a rebuild if a try needs it) and the `p_over` the card's other ideas ask for.

**Which version:** the scorer's builder takes the shipped forecast from the funnel's frozen file (`interim/funnel/final/rows.parquet`, 2016-2024) and refuses to build if that file's `shipped_run` is not `3eb90c49c3e6446b9cea9af222e5184b`, the run `registry.yaml` pins for `player-opportunity` (`history_runs: {1: ...}`) and the participation runs `trees_week 2abc96bc` and `active 1a540654`.

## `past` (the file `history.parquet`): every QB, RB, WR and TE player-game, 2016 on, before this week

`gsis_id game_id season week gw team opponent pos years_exp home rest kickoff spread total_line implied_total`; the results `attempts completions carries targets passing_yards rushing_yards receiving_yards receptions offense_snaps snap_share` (a zero when he played); `played` (an offense snap, or any attempt, carry or target); the same r8, r3, sd8 columns as above; and for each stat the line he had that game: `line_open_<stat>`, `line_close_<stat>` (empty where there was no line; lines exist from 2024). A try can therefore compute how a player did against his past lines. The week being forecast and every later week are not in `past`.

## The real line: what the raw ESPN rows say

Each (player, game, stat) lists many rows. The real line is listed once for each side (over, under), so its (open, current) pair is the one listed MORE THAN ONCE; an alternate line (one rung of a ladder) is listed once. The funnel-style rule "exactly twice" is wrong for 2025: ESPN BET lists the real line **three** times for receptions and for some yardage lines (1,676 of 2,083 receptions player-lines in 2025). So: keep a player-game with exactly one repeated pair; drop one with none or with two or more. No result is used.

Dropped (`line_audit.csv` in each stage folder): player-lines with no repeated pair (the book posted only a ladder: 2024 receiving yards 913 of 2,980, receptions 482 of 2,810, rushing 379 of 1,274; 2025 at most 33 per stat) and with two or more repeated pairs (2024: 125 in all, 2025: 28). **No recovery rule exists that uses no results:** of the 1,298 ladder-only player-games, 3 hold a pair whose open differs from its current (real lines move in 48% of cases, ladder rungs in 0.6%), so the real line is simply not in the file. Which players lose a line is probably not random (the 2024 gaps are mostly in receiving yards and receptions, the markets with many backups), so the kept lines may lean toward starters; we haven't measured it.

## Results and voids

`over` = result above the closing line; `push` = result equal to it (left out of every score); `void` = he didn't play (no offense snap, no attempt, no carry, no target): left out. A player who played and had no catch or carry has a result of 0 and **counts** (an under). `first_count.py` dropped those players, which raised the over rate (2024 receptions 48.4% there, 47.3% here).

## The opponent

Each stat's over rate from lines of earlier weeks (all earlier lines in the stage's file, so the gate's opponent has learned from 2024), shrunk toward 50% with 200 pseudo-lines at 50%.


## Who is out (columns added 2026-12-22; built in `context.py`)

All known before kickoff: "out" means listed Out or Doubtful on the injury report with `known_at` at least 1 day before kickoff (the `injuries()` cut-off). Nothing from the week's own results.

**Teammates out (his own team, himself left out).** `out_tgt_share`, `out_car_share`: the share of the team's last-8-game targets / carries that belongs to out teammates. Also `out_tgt_wr/te/rb`, `out_car_wr/te/rb` by the out player's position. A player's share is his targets (carries) over the team's total in the team's previous 8 games; **the window counts team games, not his own, so a player out for weeks fades as his games leave it: after 8 missed team games his share is 0.** A player listed out who himself has a line has his own share subtracted (floored at 0).

**Expected starting QB. Known at the close, not Saturday.** `qb_exp_id`: the QB who holds the team's passing-yards line for that game (`qb_exp_src = line`; if several, the one with the higher closing line); if the team has no such line, the fallback `qb_fb_id` (`qb_exp_src = fallback`): the last game's top passer if he is not listed out, else the not-out QB with the most attempts over the team's last 8 games. One rule for both years. This uses who has a line, which is known by the close, where the bet is struck, but **ESPN's lines carry no pre-kickoff time stamp, so a line listed late cannot be ruled out.** The depth chart is not used (it was stale: in 2024 it flagged 64 changes with 25 right, and in 2025 its `known_at` equals kickoff). Checked against who actually threw most (recomputed from the rebuilt files): right 95.2% in 2024 and 97.2% in 2025; changes flagged 40 (37 right, of 61 real) in 2024 and 41 (41 right, of 52 real) in 2025. `qb_diff_last` = 1 if the expected QB is not the last game's top passer; `qb_diff_r8` = 1 if not the top passer over the last 8 games. `qb_exp_att_r8`, `qb_exp_pyds_r8`, `qb_exp_games`: that QB's own last-8 attempts, passing yards and games (null for a rookie or new starter with no history; 99.1% filled).

**Opponent defenders out.** `opp_out_dl`, `opp_out_lb`, `opp_out_cb`, `opp_out_s`: sum over the opponent's out defenders of his mean defensive snap share in the team's previous (up to) 8 games; a fading window as above. DL/LB from the roster position; CB and safety (S/SS/FS/SAF) from `depth_chart_position`. Plain "DB" is ambiguous and goes in neither CB nor S.


## Added 2026-12-22 (second round): receiving profile, tenure, target rank, opponent allowed by position, Questionable shares

**`history` (results of earlier weeks only; the worker gives a try `gw` < the week):** `receiving_air_yards`, `receiving_yards_after_catch`, `passing_epa`, `receiving_epa`, `rushing_epa`, `sacks_suffered`, and `qb_top_id` (the QB with the most attempts for the player's team in that game). With `team`, `game_id` and `gsis_id` on every row, a try can build QB-with-teammate histories from `past` alone: join a receiver's rows to `qb_top_id` (or to the QB's own rows on `game_id`) to get his numbers with each QB, and count games together. Static facts also on history and `now`: `height`, `weight`, `age_days` (at kickoff), `entry_year`, `draft_number` (roster), `draft_round`, `draft_pick` (from the draft table; null for undrafted, 91-92% filled). **There is no combine table in `data/tables` or `data/interim`, so no combine facts (40 time and the like) were added.**

**`now`, his own past (from games strictly before this one; the last 8 PLAYED games, as for `*_r8`):** `catch_rate_r8` (receptions per target), `air_per_target_r8` (air yards per target), `yac_per_rec_r8` (yards after catch per reception); null when he has no targets/receptions (all QBs, 11-14% of rows). `team_games_before`: games he has played for this team before this one (0 = first). `joined_this_season`: 1 if he has no played game for this team before this season (rookies and signings included).

**Target-share rank.** `tgt_share_r8`: his share of the team's targets over the team's last 8 games (a game he missed counts as zero). `tgt_rank_in`: 1 + the number of teammates NOT listed Out/Doubtful whose share is higher (he is counted whatever his own status). `top_tgt_out`: 1 if the team's top target man over the last 8 games (ties to the lower id) is listed Out/Doubtful.

**Opponent allowed to his position.** `opp_allowed_pos_r8`, `opp_allowed_pos_r3`: per game, what the opponent's defense allowed to the players of his position (QB/RB/WR/TE) in the line's own stat (passing, rushing, receiving yards, or receptions), over its previous 8 and 3 games (at least 3 and 2 games); a game with no player of the position counts as zero.

**Questionable.** `q_tgt_share`, `q_car_share`, `q_tgt_wr/te/rb`, `q_car_wr/te/rb`: the same as the `out_` columns, for teammates listed Questionable on the same day-before report. His own share is left out as before.
