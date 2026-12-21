# Retro 13 dreams: Haiku 5.5

Written 2026-12-17 from `IDEAS.md`, `FINDINGS.md` and `HUNCHES.md`, with homes checked in `NIGHT_BATCHES.md` and sources in `docs/DATA_SOURCES.md`. Nine dreams, I920 to I928, one per row below, covering all seven lenses (a) to (g). Odds are Claude's own gut call, in plain units. Ranges are 80%.

| id | The idea (short) | Lens | Odds it holds | Middle (80% range) |
|---|---|---|---|---|
| I920 | A team's efficiency over expected earns it more plays next game | (a) | 35% | +0.3% of the plays forecast's squared error (−0.2% to +0.9%) |
| I921 | A backup starter's spread is priced too light, so the backup's team covers | (b) | 15% | +1 point of cover rate (−1 to +3) |
| I922 | The new starter's own time to throw cuts the 4-game post-change miss | (c) | 25% | +2% of the 4-game shift's squared error (−1% to +5%) |
| I923 | A starter's injury raises the next weeks' starter-out rate, fading like aftershocks | (d) | 25% | +2% of the starters-out count's squared error (−1% to +6%) |
| I924 | Pressure repeats are one charter's habit, not the rusher's skill | (e) | 30% | a cross-source correlation of 0.65 (0.45 to 0.80) |
| I925 | Defenses' pick-six rates repeat season to season | (f) | 12% | a repeat of 0.15 (0.00 to 0.30) |
| I926 | A rookie's ADP adds to his draft pick for first-season opportunities | (g) | 25% | +3% of the squared error beyond the pick (−1% to +7%) |
| I927 | A defense's share of rushing OLBs adds to its next game's stuff rate, beside the front | (c) | 25% | +1.0% of the stuff-rate forecast's squared error (−0.3% to +2.5%) |
| I928 | A rookie's jersey-number band (a role code) adds to the draft-slot prior | (b) | 25% | +2% of the snap-share squared error beside the pick (−1% to +5%) |

---

## I920

**A team's efficiency over expected earns it more plays next game, as a player's efficiency earns him more targets.**

- **Logs:** FINDINGS F36 (efficiency earns opportunity, a player-level pattern that pays, +1.1% of the squared error of next game's expected points); FINDINGS F39 (forecast opportunity in expected points); IDEAS I591 (job values as player-opportunity's efficiency term, player level).
- **Lens:** (a) a pattern that pays, taken to a level it hasn't reached (the team, not the player).
- **Test:**
  - *Data:* nflverse play-by-play (`load_pbp`, 2016-2024 regular seasons) and team stats (`load_team_stats`), team-games; the plays forecast is pace's walk-forward runs-plus-dropbacks forecast.
  - *Target:* next game's plays from scrimmage per team (a count).
  - *Yardstick:* the crude forecaster's team yards board, next game (W32's second outcome: the team yards board's next-game error, read beside the plays target).
  - *Pass rule (written now):* the efficiency term (the team's offense EPA over expected over its last 4 games, shrunk to the league) cuts the plays forecast's squared error by at least 0.5%, its 90% interval sits above zero, it beats the best of 19 copies, and it doesn't reverse on 2010-2015 (W14).
  - *Null:* 19 copies with each team's efficiency series shuffled within its season.
  - *W37 planted effect:* plant +4% plays for the teams in the top fifth of prior 4-game efficiency in a fake league; the test must recover at least +2% and find nothing when nothing is planted.
- **Data wall (W26):** free data sees it (plays and EPA are both in play-by-play).
- **Odds:** 35% it holds. Middle +0.3% of the plays forecast's squared error, 80% range −0.2% to +0.9%. The low end sits below zero because the term is a method on the same data.
- **Home:** the `game-simulator` build (unrun; it reads pace, so plays volume fits there). If that build doesn't take it, D13.
- **Not a repeat:** F36 and F39 are player-level, and I591 is a receiver's job value, also player-level. I found no row that tests a team's efficiency as a plays-volume driver. F125 and F28 are about play style, not volume.

## I921

**The spread is priced too light on a backup starter, so the backup's team covers more than the line says.**

- **Logs:** IDEAS I839 (killed: the spread moves −1.18 points on 1,756 backup starts, against our matched absence cost of −3.1; the two intervals don't touch). I839's failure says one of two things is true: the spread under-reacts, or our cost is too big. This dream bets the first. FINDINGS F7 (the closing spread can't be beaten on change games: 50.9% after an in-season QB change, games 1-4).
- **Lens:** (b) a failed bet flipped: the kill says the market moved less than our cost, so the flip is that the market under-moves, and a bet on the backup's team should pay.
- **Test:**
  - *Data:* nflverse schedules (`load_schedules`, closing spread and total, 2006-2024) and injuries (`load_injuries`, game-day status) for the starter; the backup start is a team-game where the regular starter is listed out.
  - *Target:* the backup's team covers the closing spread.
  - *Yardstick:* 52.4% cover (the −110 price), and W32's second outcome: the backup team's margin residual against its closing spread, read beside the cover rate.
  - *Pass rule (written now):* cover of at least 54.5% over 300+ backup-start games, with the 80% interval above 52.4%, beating the best of 19 copies, and the residual's second outcome below the margin.
  - *Null:* 19 copies with the start flag shuffled within team-season.
  - *W37 planted effect:* plant a 1-point cover edge on home backup starts in a fake league; the test must recover at least 0.5 points and find nothing when nothing is planted.
- **Data wall (W26):** free data sees the starter's status (the game-day injury status is in the free injury file, and the probable starter is known by Saturday from the depth chart, I51). The stand-in for the bettor's view is the closing spread itself.
- **Odds:** 15% it holds. Middle +1 point of cover rate, 80% range −1 to +3. Low end below zero, since it can lose.
- **Home:** I848's night batch N21 (it looks at the same Out games; re-homed there on 2026-12-15).
- **Not a repeat:** F7 covers games after an in-season QB change, not the backup starts themselves. The dream's bar is the 52.4% break-even on the backup starts, which F7 didn't test. I848 checks the market's move against our cost, not the cover, so it's a separate question.

## I922

**The new starter's own past time to throw helps explain the 4-game miss after an in-season QB change.**

- **Logs:** FINDINGS F5 (after an in-season QB change teams do worse than forecast for 4 games: the offense rating 0.039 EPA a play too high; the fix is untested). FINDINGS F21 (time to throw is partly the QB's, not the line's: QB repeat 0.61, kept 36% on a move).
- **Lens:** (c) two findings from different levels (the team's miss after a change, and the QB's own time to throw) joined in one plain additive test.
- **Test:**
  - *Data:* nflverse play-by-play and participation (time to throw, 2016-2024), team-games; change events from the starter's games.
  - *Target:* the offense's EPA a play in games 1-4 after the change, residual to the team-efficiency forecast.
  - *Yardstick:* team-efficiency's offense rating (the flat shift from I54 alone).
  - *Pass rule (written now):* the new starter's past time to throw (his own, shrunk to the league), added to the flat shift, cuts the 4-game residual's squared error by at least 5% of the shift's, its 90% interval above zero, beating the best of 19 copies; W32's second outcome (the completion rate over expected, same rows) must move the same way.
  - *Null:* 19 copies with the new starter's time to throw swapped across change events.
  - *W37 planted effect:* plant −0.3 seconds on the new starter's time to throw in games 1-4 of a fake league; the test must recover at least 0.2 seconds and find nothing when none is planted.
- **Data wall (W26):** free data sees time to throw (participation, 2016 on).
- **Odds:** 25% it holds. Middle +2% of the 4-game shift's squared error, 80% range −1% to +5%.
- **Home:** D13. `team-strength` is parked, so I54's home isn't open.
- **Not a repeat:** F5 and I54 settled the flat shift, and F384 lists six fixes for misses after a change. Its row doesn't name a time-to-throw one, but I haven't checked its full table, so check it before the build. F21 has never been read with F5.

## I923

**A starter's injury raises the next weeks' starter-out rate on the same team and position, fading like aftershocks after a quake.**

- **Logs:** NIGHT_BATCHES N8 (FINDINGS F500 and its case against: "injuries cluster" is named but not tested). FINDINGS F53 and F73 (availability's games). FINDINGS F500 (a lineman's absence costs +0.49 points of pressure a man).
- **Lens:** (d) an analogy from another field: seismology's aftershocks (Omori's law: the rate after a big event falls off roughly as 1 over time since it). A starter's injury may be a shock that lifts the team's injury rate for a few weeks.
- **Test:**
  - *Data:* nflverse injuries (`load_injuries`, 2009-2024), game-day status by team and position; participation for starts.
  - *Target:* the count of starters out in the next game, per team-position.
  - *Yardstick:* the count from availability's baseline (a team-position's usual starters out), and W32's second outcome: the team's next-game yards board from the crude forecaster, with the cluster term added beside it.
  - *Pass rule (written now):* the decay exponent on weeks since the starter's injury has an 80% interval above zero, the cluster term cuts the starters-out error by at least 2%, beats the best of 19 copies, and the sign holds on 2009-2016 and 2017-2024 separately.
  - *Null:* 19 copies with the injury weeks shuffled within each team-season.
  - *W37 planted effect:* plant a 5% extra chance of a starter out in the week after a starter's injury; the test must recover at least 3% and find nothing when none is planted.
- **Data wall (W26):** the practice reports aren't free (DATA_SOURCES, gaps). The stand-in is the game-day status from the free injury file, which is known before kickoff for the next game only at the injury-report deadline, so the test uses that deadline as the cut.
- **Odds:** 25% it holds. Middle +2% of the starters-out count's squared error, 80% range −1% to +6%.
- **Home:** D13.
- **Not a repeat:** N8 names the clustering only as a case against F500, and F500 is about linemen's pressure, not the next game's injury rate. I searched the logs for "cluster" and "decay" and found no test of the injury rate itself.

## I924

**The pass-rusher pressure repeat is one charter's habit, not the rusher's skill, so a second free source should break it.**

- **Logs:** FINDINGS F9 (pressures are the player's skill: DL repeat 0.63, OLB 0.72; movers keep 81% and 97%; the one held finding on PFR's charting). FINDINGS F34 and F44 (the 2023 change in the pressure flag, which the test must avoid).
- **Lens:** (e) a settled finding attacked, with the test that would break it.
- **Test:**
  - *Data:* nflverse participation (the pressure flag on non-sack dropbacks, 2016-2024) and PFR advanced stats (`load_pfr_advstats`, 2018-2024), dropback-level, for defensive linemen and outside linebackers.
  - *Target:* each rusher's pressures per dropback under source A, against the same dropbacks under source B.
  - *Yardstick:* F9's own repeat (0.63 and 0.72), and the cross-source correlation of rushers' pressure rates on the same dropbacks.
  - *Pass rule (written now):* if the cross-source correlation is at least 0.6 and each source repeats at 0.5 or more season to season, F9 holds. If the correlation is under 0.6, F9's "skill" claim is marked unclear, with the charter as the cause.
  - *Null:* source labels shuffled at the dropback level within each game, giving the floor.
  - *W37 planted effect:* plant +4% pressure on dropbacks of 20 rushers in one source only; the cross-source test must show the disagreement at about 3 points or more, and find nothing when nothing is planted.
- **Data wall (W26):** both sources are free and both are known at kickoff plus one day (participation) or the Tuesday after (PFR).
- **Odds:** 30% it holds (correlation at least 0.6). Middle cross-source correlation 0.65, 80% range 0.45 to 0.80.
- **Home:** D13.
- **Not a repeat:** F9 was tested on PFR's charting alone. I searched for a second-source repeat in FINDINGS and HUNCHES and found none; F34 and F44 are about the 2023 provider change, not a cross-source test.

## I925

**A defense's pick-six rate (interceptions returned for a touchdown) repeats from one season to the next, so it's a team trait, not luck.**

- **Logs:** FINDINGS F60 and F65 (touchdowns over expected: a player's trait, a weak one, and a QB's thrown touchdowns). FINDINGS F68 (near misses as an input, not useful). No row I read tests a defense's returns.
- **Lens:** (f) a long shot, under 20%.
- **Test:**
  - *Data:* nflverse play-by-play (2016-2024 regular seasons), interceptions returned for touchdowns per team-season.
  - *Target:* the defense's pick-six count per 100 interceptions, next season.
  - *Yardstick:* a season's pick-six count against the copies' best; W32's second outcome: the team's next-season margin residual against Elo.
  - *Pass rule (written now):* the season-to-season repeat is at least 0.2 with its 90% interval above zero and above the best of 19 copies, and the margin residual's sign holds.
  - *Null:* 19 copies with the pick-six counts shuffled across teams within each season.
  - *W37 planted effect:* plant a fake +1.5% pick-six rate for 8 teams in a fake league; the test must recover at least +1% and find nothing when none is planted.
- **Data wall (W26):** free data sees returns in play-by-play.
- **Odds:** 12% it holds. Middle repeat 0.15, 80% range 0.00 to 0.30.
- **Home:** D13.
- **Not a repeat:** I found no pick-six or defensive-return row in the three logs or the findings table.

## I926

**A rookie's average draft position (ADP) adds to his draft pick for his first-season opportunities.**

- **Logs:** FINDINGS F533 (draft pick alone removes 43% of the squared error of a position-mean forecast of a rookie's first-season opportunities, "not tested against ADP or ECR"). NIGHT_BATCHES N14 (the batch that found F533). `draft-slot`'s RESULTS (the pick's 39.9% gain "was not compared with ADP or ECR").
- **Lens:** (g) a free source we haven't read yet: Fantasy Football Calculator's ADP by format (DATA_SOURCES: Tier 2, "To explore", known at fetch time).
- **Test:**
  - *Data:* Fantasy Football Calculator ADP snapshots (2027 preseason, forward-collected; their history isn't free, so this can only run on the 2027 rookies) and nflverse draft picks (`load_draft_picks`) for the same players, with first-season opportunities per team game from `player_game`.
  - *Target:* a rookie's first-season opportunities per team game.
  - *Yardstick:* the pick alone (F533's 43%); W32's second outcome: the position-mean forecast's error on the rookies' own team games.
  - *Pass rule (written now):* ADP adds at least 3% of the squared error beyond the pick, with its 80% interval above zero, beating the best of 19 copies with the ADP values shuffled within position-year.
  - *Null:* 19 copies with ADP shuffled across rookies within position and draft class.
  - *W37 planted effect:* plant a fixed extra +1 opportunity per team game for ADP's top tenth of each class in a fake league; the test must recover at least +0.5 and find nothing when none is planted.
- **Data wall (W26):** ADP before the draft isn't free as history, only as forward snapshots. The stand-in is the pick, which is known at the draft (F533), so the dream stays on the pick until the snapshots exist.
- **Odds:** 25% it adds at least 3%. Middle +3% of the squared error beyond the pick, 80% range −1% to +7%.
- **Home:** D13, with the collection to start now so the 2027 rookies have a sample.
- **Not a repeat:** F533 says "not tested against ADP or ECR", and `draft-slot`'s RESULTS says the same. The baselines brief lists ADP as a later use, not a test. Fantasy Football Calculator is "To explore" in DATA_SOURCES, so no test has read it.

## I927

**A defense's share of its outside linebackers who rush adds to its next game's stuff rate, beside the front's own stuff rate.**

- **Logs:** FINDINGS F18 (outside linebackers come in two roles, rushers and droppers; the rush share repeats 0.86 and is the player's). FINDINGS F317 (the front's stuff rate, +3.9% of next game's error). FINDINGS F49 (within rushers, pressures add nothing beyond the role).
- **Lens:** (c) two findings from different levels (the player's role and the team's front) joined in one plain additive test.
- **Test:**
  - *Data:* nflverse play-by-play (`load_pbp`, 2018-2024) for stuff rates (rushes gaining 0 yards or less on the line) and coverage targets for the role (the same source F18 used), team-games.
  - *Target:* the defense's next game stuff rate.
  - *Yardstick:* F317's front-only forecast; W32's second outcome: the team rush-yards allowed board from the crude forecaster.
  - *Pass rule (written now):* the summed OLB rush shares, added to F317's forecast, cut the stuff-rate error by at least 2% of its squared error, with the 90% interval above zero, beating the best of 19 copies with the OLB shares shuffled across defenses within season.
  - *Null:* 19 copies with the OLB rush shares shuffled across defenses within each season.
  - *W37 planted effect:* give one fake defense's OLBs +20 points of rush share; the test must recover at least +10 points of rush share's effect, and find nothing when none is planted.
- **Data wall (W26):** free data sees coverage targets and stuffs (play-by-play).
- **Odds:** 25% it holds. Middle +1.0% of the stuff-rate forecast's squared error, 80% range −0.3% to +2.5%.
- **Home:** D13 (`dline-play` is built and closed its front adjustment; this is a different term).
- **Not a repeat:** F317 uses the front, F18 uses the role, and F49 uses the role within rushers for sacks. No row joins the role to run stops.

## I928

**A rookie's jersey-number band (a role code) adds to the draft pick's snap prior, because the number is a usable role signal, not a null.**

- **Logs:** IDEAS I843 (killed: "the control wasn't a zero": a player's jersey number predicts next season's EPA beside his rate, r +0.185; with position held +0.165; the planted check found the effect). I843's failure says the number carries something real, so this dream flips the kill into a feature. FINDINGS F533 (the pick alone). FINDINGS F756 (jersey number as a zero control: the wrong use of it).
- **Lens:** (b) a failed bet flipped: the kill's failure says the number carries role, so a number band should help where the pick doesn't.
- **Test:**
  - *Data:* nflverse rosters (`load_rosters_weekly`, jersey numbers, 2002-2024) and draft picks (`load_draft_picks`), for drafted rookies; the target is their first-season snap share from `load_snap_counts`.
  - *Target:* a rookie's snap share (`draft-slot`'s prior's target).
  - *Yardstick:* draft-slot's prior from the pick alone; W32 doesn't apply (it's a player idea).
  - *Pass rule (written now):* the number bands (1-19, 20-49, 50-79, 80-99) add at least 3% of the squared error beside the pick, with the 80% interval above zero, beating the best of 19 copies with the bands shuffled within position-year, and the gain holds with position held.
  - *Null:* 19 copies with bands shuffled within position and draft class.
  - *W37 planted effect:* plant +0.05 snap share for rookies in the 50-79 band in a fake league; the test must recover at least +0.03 and find nothing when none is planted.
- **Data wall (W26):** the number is on the roster snapshot, known at the snapshot date, so free data sees it.
- **Odds:** 25% it holds. Middle +2% of the snap-share squared error beside the pick, 80% range −1% to +5%.
- **Home:** the `player-opportunity` next round (I760, the prior's first reader, where the rookie rows go).
- **Not a repeat:** I843 killed the number only as a zero control, and F756 rules it out as one. I found no test of the number as a rookie's input in the logs.
