# PCF WAR: what every player is worth, in points and wins

> **Status: kickoff 2026-12-13** (retro 12's pick; the CEO: "the next thing that I want to work on is the wins above replacement model"). Pitch A of [`docs/COMPLEX_METHODS.md`](../../docs/COMPLEX_METHODS.md) (on `pcf/complex-methods`, unmerged). Next: the CEO's hunches, word for word, with odds.

## The usual way

Every public WAR model works the same way. It credits each play's value (EPA or win probability added) to the players on it, sets a replacement level (what a freely available player would produce), and turns points over replacement into wins at about 1 win per 30-40 points of margin. **nflWAR** (Yurko, Ventura and Horowitz, 2018) does this for skill players from play-by-play, with multilevel models splitting each play among the QB, the receiver or the rusher, and the defense. **PFF WAR** credits every player on every snap from its film grades; that's the only public version covering linemen and defenders. Professionals check it by asking whether WAR repeats from year to year and whether a team's summed WAR tracks its wins. They rarely check whether removing the player costs the team what his WAR says.

## Two analogies

- **Basketball's adjusted plus-minus, and its regularized version (RAPM):** every player who is on the floor shares the credit for each possession, and the shrinkage keeps lineups that always play together from blowing up. Football has 22 players and fewer, chunkier plays, so the shrinkage has to do much more work.
- **Gene knockouts:** you learn what a gene does by removing it and watching what breaks. A player's absence is the knockout. If WAR says a player is worth 3 points a game, the team should lose about 3 points without him. This is the validation the usual way skips.

## The data menu (plain facts; no ideas yet)

| Source | Level | Years | Main columns | Known when |
|---|---|---|---|---|
| Play-by-play (`load_pbp`) | play | 1999 on; about 874,000 pass and run plays through 2024 | EPA, win probability and its change, success, the passer, rusher and receiver, the tackler, sacks, pressure flags | The day after the game |
| Participation (`load_participation`) | play (who was on the field) | 2016-2025; about 434,000 plays | all 22 players' ids, formation, personnel, coverage, pressure, time to throw, the targeted receiver's route | After the season only |
| Snap counts (`load_snap_counts`) | player-game | 2013 on; about 298,000 rows | offensive, defensive and special-teams snaps and shares | The day after |
| FTN charting | play | 2022 on | play action, motion, blitz, drops, catchable ball | About two weeks after |
| Injuries and inactives | player-week | Reports 2009 on (84,700 rows; 18,000 Out or Doubtful); game-day inactives 2019 on | game status, practice status, the injury | The report's change time; inactives an hour before kickoff |
| Rosters, depth charts, trades | player-week, transaction | 2002 on, 2001 on, 2002 on (1,557 trades) | team, position, depth order, who moved | The start of the week |
| Contracts (OverTheCap) | player-contract | Signing years through 2026 | value, guarantees, cap share | Our snapshot date |
| Draft picks, combine | player | 1980 on, 2000 on | pick, round, measurables | After the draft and combine |
| NGS, PFR advanced | player-week | 2016 on, 2018 on | separation, cushion, air yards; pressures, drops, broken tackles | The day after; about a week behind |
| Closing lines (nflverse schedules) | game | 1999 on | spread, total, moneyline | Before kickoff |
| **Our own experts** (walk-forward histories) | player-season, unit-season | Each history's span | VOE job values by role over the position group; qb-talent's value in points (an average starter about +4.6 points a game); line-play's and dline-play's unit ratings; availability's games-played forecast; roles v2 codes; draft-slot's rookie prior | Each history's own known-at |
| **Findings already settled** | | | The roster-change test (F440: credited values carry to the next season +9.00%); defense follows the player, QBs and backs don't (F441, F442); a starting QB's matched absence costs 3.1 points (F633); replacement level only counts who is new (F445); unannounced lineman absences move pressure, announced ones don't (F590) | |

**What free data can't see:** tracking (who got open, which block won), film grades (PFF's whole edge on linemen and defenders), the defender in coverage on most plays (F450), why a player was out (rest, injury severity, benching), and live participation (who was on the field arrives after the season).
