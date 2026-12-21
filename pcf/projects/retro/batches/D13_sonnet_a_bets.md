# D13, Sonnet part A (I940, I941, I942, I944): odds and pass rules, committed before any run

Written 2026-12-18 by the part-A session, before any script ran. **Each dream's own test in [`../dreams13/sonnet.md`](../dreams13/sonnet.md) is the pre-registered test and its odds stand.** Where I change a detail, it's listed here with why. Every script starts with `seal()` and stops at 2024 at the read (2025 vault and 2026 stay closed). Numbers: findings F925-F931, ideas I980-I982. 19 shuffled copies, 90% intervals, fixed seeds. Discovery loop: nothing here ships.

| Idea | Odds it holds (dream's) | Middle (80% range) | Pass rule (from the dream, unchanged except where noted) |
|---|---|---|---|
| I940 college share beside the pick | 30% | +2% squared error (-0.5 to +6) | Adding final-season share of team yards from scrimmage and its change to the pick prior cuts squared error **>= 1.0%**, interval above zero and above the best of 19 copies (college columns shuffled within position and round) |
| I941 prop line's late move | 12% | +0.3 points of snap share (-0.4 to +1.0) | Partial slope of the snap-share miss on the move (per sd of the player's own lines) **>= 0.5 points**, 90% interval above zero, beats 19 shuffled moves (same week) and the previous-week placebo |
| I942 a missing cornerback or safety | 25% | +0.02 EPA a dropback per absent starter (-0.01 to +0.05) | Matched within team-season: cost **>= +0.02**, interval above zero, above 19 fake-date placebos, in both 2016-2019 and 2020-2024; and the count adds >= +0.2% on the passing board |
| I944 linemen out plus a stuffing front | 35% | +0.3% board error (-0.3 to +0.9) | Both columns together cut the board's error **>= 0.3%**, interval above zero, each column's partial gain above zero in >= 4 of 6 seasons, beats 19 copies |

Odds for the extra readings I add (written now): I940 first-round only reported, no rule. I941 net-of-game-total move keeps the sign: 60% given the main passes. I942 the matched count design holds in 2016-2019 and 2020-2024 separately: 70% given it passes. I944 planted recoveries within a third: 85%.

## Design calls (and why they differ from the dream text)

**I940.**
- **Key:** `CFBD_API_KEY` exists in the main checkout's `pcf/.env` (read only, never printed or committed), and the CEO approved the source (2026-12-18), so I940 runs. A new source module `src/pcf/data/sources/cfbd.py` (the only code allowed to download) pulls 2014-2023 player season stats (receiving, rushing) and team season stats, about 30 calls, saved to this worktree's gitignored `data/raw/cfbd/` (never the main checkout's data folder).
- **Join:** NFL side from `player_game` (full_name, college, rookie_year, draft_number, position), not `load_draft_picks` names alone, because the draft table here has no names. Key: normalised name + school + draft year; unmatched rookies are counted and dropped, with a match-rate check by position and round printed first. A match rate under 70% of RB/WR/TE rookies from FBS schools makes the result "can't be tested".
- **Draft-slot's prior replaced by a small stand-in:** least squares on log pick, pick, position dummies and their interactions with log pick, fit on earlier classes only (walk-forward, classes 2019-2024, trained on 2016 onward). The shipped draft-slot prior has a different target; the stand-in is the simpler side of a tie (rule k). Target: first-season (targets + carries) per team game, QBs excluded.
- **Interval:** six classes are too few for an interval of per-class gains. The interval is a bootstrap over rookies within the pooled walk-forward errors; per-class signs are reported beside it.
- **Planted check:** +1.0 targets-plus-carries per team game per sd of the college share (about 3 points of target share on a 34-target offence) added to the real rookies' outcome; must be recovered at 0.67 to 1.33; with nothing planted the real column must sit inside the copies.
- **Not run:** the crude forecaster's rookie yards (the boards have no draftee-prior rows); I say so in the write-up.

**I941.**
- **Data reality:** the ESPN props archive has receiving-yard lines only for 2024 inside the sealed window (2022-23 hold other markets; 2025-26 are closed). So the test is **one season (2024), about 21,600 player-lines of which about 2,950 moved**; there is no "both halves of history" claim, only the first and second half of 2024. The Odds API snapshots since 2026-10-28 are 2026 and stay closed.
- **Own-line sd:** a player's sd of his lines across 2024 games, 5+ lines needed. The move is current minus open; the snap-share miss is actual snap share minus the participation champion's next-game q50 (`outputs/participation/lasso`, snap_share).
- **Timing caveat I can't remove:** the archive gives no timestamp for when the line moved, so "before the injury report" can't be checked; only "before kickoff".
- **Stand-in for game-script confound:** the move net of the same game's total move (from `game_lines`). The crude-board part (receiving, next game) is scored on rows that have a line, 2024 only.

**I942.**
- **Starter:** top-3 defensive backs (DB, CB, S) of a team's season by the previous season's snaps among those on this season's roster that week, 8+ games at 50%+ of the team's top snap count the year before (point in time). Absent in a game: on the roster that week and under 5 defensive snaps.
- **Design:** the N8b matched design (team-season fixed effect, absence count per game, weighted by dropbacks, cluster bootstrap by team-season; the placebo shuffles the counts within team-season). Outcome: opponent EPA a dropback (`epa` on `qb_dropback` plays, sacks and scrambles included).
- **Board:** `passing` board (next game), the count of absent starters by the pre-game status table (INA or reserve) for the opposing defense as the input.

**I944.**
- **Starters:** top-5 offensive linemen by last season's snaps on this season's roster; out = INA/RES that week by the roster status table (point in time) for the board, and snaps under 5 for the matched reading.
- **Stuff rate:** the opposing defense's carries for 0 or fewer yards over its previous 8 games (across season boundaries, at least 4 games), from play-by-play.
- **Board:** `rushing` next game (the yardstick's rushing board; team-level columns on the opponent-and-team key as in C2) is primary; the `team` board and beside-Elo are reported with their own pass-rule readings (Elo expected to tie, P31).
- **Planted check:** -4 yards per lineman out and -3 per sd of stuff rate on the team's rushing yards in a team-game fit; recovered to within a third of each.

## What the result means for each case

Kill: fails the pass rule or beats no copy. Graduate (flagged small): passes the rule with a gain under the middle odds, or real but inconsistent across seasons (rule: one-season gains stay graduated). Can't test: the data wall above stops the planted check.

## I941: corrections from looking at the data, before its test ran (2026-12-21)

Found while checking the archive for leaks. No snap-share miss had been computed yet. The pass rule, odds and thresholds don't change.
- **One line per player-game, not 21,600.** The receiving-yards market holds a ladder of alternate thresholds (whole numbers, which never move) and the main over/under line (ends in .5, listed once per side). Only the main line is read (median of its rows): 2,168 player-games, 1,451 of them moved, mean move 7.7 yards.
- **Leak check:** ESPN's `last_updated` is after kickoff on 94% of rows, so the file can't prove `current_line` is the pre-kickoff close. It behaves like one: among moved lines the over rate is .53 after a move up and .50 after a move down, and error falls only 24.9 to 23.7 yards. An in-game line would be far closer. Kept as a flag on any positive result. This check did read move against receiving yards.
- **The crude-board part as written can't work:** the walk-forward board fits once a season on earlier seasons, where this column doesn't exist, so it would get a zero weight. Replacement: the miss of the crude receiving forecast (actual minus its walk-forward mean), a one-slope fit on the move from 2024 weeks 1-9, scored on weeks 10 on; the same +0.3% bar with the interval (bootstrap by game) above zero.
- **Planted check:** the +2 points go to rows in the top quartile of z *among moved lines* (most lines' z is near zero otherwise), and recovery is read as the change in the top-quartile-against-rest difference and as whether the planted slope beats the copies.
- **Participation forecast:** the champion's walk-forward history (`trees_week`, run 5a1155ea).
