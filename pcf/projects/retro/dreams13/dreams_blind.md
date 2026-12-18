# Retro 13: dreams to score (blind)
Each dream below is labelled D01 to D27. Ids and authors are removed.

---

## D01 (c): A tight end's targets drop when his opponent answers with more DBs

**The idea.** **The opponent's habit of adding a defensive back against pass-catching tight ends (F859, a team-level answer) lowers a tight end's next-game target share (F1, the player's).** It is added to his own forecast as the opponent's last-season response rate.

**Lens:** (c).

**The test.**
- **Data:** participation 2016-2024 (defense personnel by the offense's tight end count); player stats.
- **Target and yardstick:** a tight end's next-game target share, then receiving yards on the crude forecaster.
- **Pass rule (written now):** adding the opponent's last-season extra-DB response cuts the squared error, interval above zero, and beats 19 copies with opponents shuffled within the week.
- **W37:** plant a -2-point share effect per standard deviation of response. The test must recover about -2.

**Data wall:** observable. It uses the opponent's previous season, so it is known before kickoff.

**Odds:** 20%. F860 says the answer removes few mismatches. Middle +0.2% (80% -0.4% to +0.8%).

**Home:** `player-opportunity`'s next round.

**Not a repeat:** F859 and F860 describe the answer. No row puts it in a player's forecast.

---

## D02 ·  **Forecast misses come in quiet and wild stretches, so a range should widen after a wild week (finance's volatility clustering).**

*From:* I244 (the range leaves out his drift), I182 (a game's extra noise as a fixed amount), I116 (a count's spread isn't Poisson), F610 and F611 (backtest ranges and seasons), I42 (whole-season shifts).

**Lens:** (d) an analogy from another field: in markets, big moves follow big moves (GARCH). A team's yards misses may do the same: after a surprising game its next game's spread is wider, and a constant range hides it.

**The test**
- **Data:** the crude forecaster's walk-forward forecasts and actuals for team passing and rushing yards, 2016-2024 (the existing board outputs; no new data).
- **Target and yardstick:** the 80% range's **range score** (pinball loss: how far each actual lands outside its range, plus width) and coverage; the median forecast is left alone.
- **Pass rule:** setting each range's width from an exponentially weighted mean of the team's own last 4 games' absolute misses (half-life 3 games) improves the range score **by at least 0.5%** over the shipped constant width, 90% interval across seasons above zero, coverage within 75% to 85% in every season, and it beats 19 shuffled copies.
- **Null:** the misses shuffled across a team's games (which erases clustering but keeps the average size), and a placebo using another team's misses.
- **W37 planted check:** simulate the residuals with a planted ARCH(1) effect (coefficient 0.3) and recover it at 0.2 to 0.4; with no plant (equal-variance noise) the gain must be at or below zero.
- **Data wall (W26):** free data sees it (it is the model's own misses).
- **Odds:** 30% it holds. Middle +0.6% of the range score, 80% range −0.4% to +1.8% (a method on the same data).
- **Home (W24):** D13.
- **Not a repeat:** I244 (drift in a QB's rest-of-season range), I182 (noise as a fixed amount), I116 (count spread) change the range's *form* or season widths; none makes the width follow the last few games' absolute misses (searching "cluster" and "volatil" shows none).

---

## D03 (a): How many seasons a coach trait needs

**The idea.** **F751 found that skill in EPA shows only in sums, with the plays needed following Spearman-Brown. The same law should set how many seasons each coach trait needs before it carries.** That would let the coach card shrink each trait by its own reliability rather than one rule. From F751, F721, F722 (fourth-down value repeats weakly) and F847.

**Lens:** (a).

**The test.**
- **Data:** play-by-play 2006-2024; coaching-choices' situation models (earlier seasons only); coach careers from schedules.
- **Target:**
  - for each trait (pass rate over expected, readability, go rate over expected, fourth-down decision value), the split-half reliability within a season;
  - Spearman-Brown's forecast of the season-to-season carry from k seasons pooled (k = 1, 2, 3);
  - the carry actually seen.
- **Pass rule (written now):** for 3 of the 4 traits, Spearman-Brown's forecast is within 0.10 of the carry seen at k = 1 and k = 2.
- **Null:** the same on fake coaches (seasons shuffled among coaches), where the forecast and the carry should both be near zero.
- **W37:** plant a trait of known reliability (a coach effect with 30% of the season-level spread). The law must forecast its carry within 0.05.

**Data wall:** observable.

**Odds:** 60%. Middle: the forecast within 0.06 of the seen carry, on average (80% 0.02 to 0.15).

**Home:** D13.

**Not a repeat:** F751 is players' EPA. No row asks the law of coach traits (searched "Spearman").

---

## D04 ·  **A starting cornerback or safety being out costs his defense passing yards, read the way F500 read a missing lineman.**

*From:* F500 (a starting lineman's absence costs +0.49 points of pressure allowed a man), F510 (a defensive lineman's absence is a 2021 shift), F448 and F441 (coverage isn't in VOE's sums), I418 and I602 (a secondary is its average).

**Lens:** (a) a pattern that pays, taken to a level it hasn't reached (the matched-absence design has been run for linemen of both sides, never for the secondary).

**The test**
- **Data:** `load_snap_counts` (2013 on) to name starters (a top-3 defensive back by last season's snaps, 8+ starts), `load_injuries` and `load_rosters_weekly` `status` (INA is known an hour before kickoff), play-by-play 2016-2024 for the opponent's EPA a dropback and passing yards.
- **Target and yardstick:** the opponent's EPA a dropback against the team (per absent starter), then the crude forecaster's opponent passing yards next game.
- **Pass rule:** matched against the same team's games that season with him in, the cost is **at least +0.02 EPA a dropback per absent starter**, 90% interval above zero, larger than 19 fake-date placebos (the same count of absences moved to random games), holding in both 2016-2019 and 2020-2024; and the count as a column adds at least +0.2% on the passing yards board. (A team idea: the margin beside Elo is reported and expected to tie, P31.)
- **Null:** fake absence dates, the war placebo (I800's method).
- **W37 planted check:** plant +0.04 EPA a dropback on the opponent's passes in the real absence games; recovery must read +0.03 to +0.05, and the same plant at fake dates must be recovered as zero in the real games.
- **Data wall (W26):** free data sees who was out and what the opponent did, not coverage assignments or who replaced him. Stand-in: starter definition by snaps and the opponent's results.
- **Odds:** 25% it holds (F448 says coverage value tied in the sum, so I expect a smaller or noisier cost than the line's). Middle +0.02 EPA a dropback allowed per absent starter, 80% range −0.01 to +0.05.
- **Home (W24):** D13 (N8 and N8b already ran).
- **Not a repeat:** searching for "cornerback" and "secondary" finds only I418 and I602 (coverage values and the coach's man rate, not absences) and F632. I81, I502 and I611 cover linemen only.

---

## D05 (b): The offense's personnel follows its tight ends, not its coach

**The idea.** **A team's 12-personnel rate (two tight ends) changes with the tight ends it has, more than with a new play-caller.** I840 (a new play-caller changes the calls) was killed, and the play-caller exploration found mid-season changes move nothing. Flipped, those failures say the calls are tied to the roster. Personnel is where that should show most plainly. From I840, F720, F725, F859 (the defense answers a pass-catching tight end with more DBs) and the play-caller exploration.

**Lens:** (b).

**The test.**
- **Data:** participation's `offense_personnel` 2016-2024 (team-season 12-personnel rate); snap counts for each team's second tight end's snap share; the staff table for head-coach and OC changes.
- **Target:** the change in a team's 12-personnel rate from one season to the next.
- **Pass rule (written now):** the change in the second tight end's snap share (known after the season, a description) explains more of the change in 12-personnel rate than "a new head coach or OC" does. Its partial R² must exceed the coach change's, with the gap's interval above zero (teams resampled).
- **Null:** 19 copies with the TE change shuffled among team-seasons.
- **W37:** plant a +5-point 12-personnel rise on team-seasons with a coach change. The coach term must recover about +5, and the TE term must not move.

**Data wall:** observable (retrospective: participation arrives after the season).

**Odds:** 55%. Middle: the TE share's partial R² 0.15 against the coach change's 0.03 (gap 80% -0.02 to +0.25).

**Home:** D13.

**Not a repeat:** F859 and F860 are the defense's answer to a tight end. No row asks whether the offense's own personnel follows its roster or its coach (searched "12 personnel", "personnel follows").

---

## D06 **A rookie's jersey-number band (a role code) adds to the draft pick's snap prior, because the number is a usable role signal, not a null.**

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

---

## D07 **The new starter's own past time to throw helps explain the 4-game miss after an in-season QB change.**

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

---

## D08 **A defense's pick-six rate (interceptions returned for a touchdown) repeats from one season to the next, so it's a team trait, not luck.**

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

---

## D09 ·  **There may be a small clutch trait after all: F3 read it with a test that only a large one could pass.**

*From:* I44 and F3 (no clutch trait: QBs' high-stakes EPA minus ordinary repeats at 0.08 where the null's 95th percentile is 0.09, running backs 0.00, receivers −0.01), I809 (leverage-weighted WAR).

**Lens:** (e) a settled finding attacked, with the test that would break it. F3's QB figure sits *at* its own threshold, and a season-to-season correlation of a noisy difference has little power.

**The test**
- **Data:** play-by-play 2016-2024 (`wp`, `epa`, the pass flag), QBs with 150+ dropbacks and 40+ high-leverage dropbacks per season (leverage from win probability before the snap, as snap-leverage built it).
- **Target and yardstick:** the QB-by-leverage random slope in a mixed model (EPA a dropback = QB level + QB slope × high leverage + situation controls), the *standard deviation* of that slope across QBs. If real, a QB's pulled slope forecasts next season's high-leverage EPA, and added to the yardstick's passing board it moves yards.
- **Pass rule:** the slope's standard deviation is **at least 0.02 EPA a dropback**, its 90% interval (QBs resampled) above zero, above 19 copies where the high-leverage flag is shuffled within game, and the pulled slope forecasts next season's high-leverage EPA (r above 0.1, interval above zero); on the yards board it adds at least +0.02% (interval above zero).
- **Null:** leverage flag shuffled inside each game (19 copies).
- **W37 planted check:** plant a clutch slope with standard deviation 0.05 EPA a dropback on high-leverage plays for all QBs; the model must recover 0.04 to 0.06, and 0.00 (interval including zero) with nothing planted.
- **Data wall (W26):** free data sees leverage and outcomes; it can't see whether a clutch skill is the QB's or the offensive coordinator's. Stand-in: QBs who moved coaches.
- **Odds:** 10% it holds (baseball finds almost none; this is the longest shot here, listed as an attack on a settled finding, not as a hope). Middle +0.02% of the passing yards error, 80% range −0.15% to +0.2% (a method on the same data).
- **Home (W24):** D13.
- **Not a repeat:** I44 read only the year-to-year correlation against a shuffled null; I809 is a WAR weighting. No row estimates a clutch variance component.

---

## D10 ·  **Only the end of last season counts: a player's job value built from the last third of last season beats the whole season's, for next season's roster test.**

*From:* I481 (three seasons pooled hurt VOE's offense sum: +1.58 (−3.76 to +7.04), Claude's 40% for +1, failed), F440 (last season's pooled job values: +11.85% of the roster-change test's error), I794 (pooling seasons killed), F486 (last two seasons' rates help usage).

**Lens:** (b) a killed idea flipped. I481's failure says older information adds noise; if so, the *same decay inside a season* should hold.

**The test**
- **Data:** the VOE job values and snap shares from the shipped history (`voe` walk-forward, 2019-2024), by team-week, and the roster-change test's setup (F440).
- **Target and yardstick:** the roster-change test's error for next season's team offense (and defense) value; below the margin, the team's yards board; at the margin, the game margin beside Elo (expected to tie).
- **Pass rule:** summing job values from a recency-weighted last season (half-life 6 games, ties to weeks 12 to 18 if the season is 17 games) cuts the roster-change test's error by **at least 0.5% more than the flat season sum**, 90% interval across 2019-2024 above zero, and beats the same weights applied to *shuffled week order within the season*. No reversal on the earlier seasons (2016-2018).
- **Null:** week order shuffled inside each player-season (19 copies), so the weights are kept but which games carry them is random.
- **W37 planted check:** into the following season's values add a fake +0.1 standard deviation for every player whose last six games were above his season mean; the weighting must recover about that size, and recover nothing with no plant.
- **Data wall (W26):** free data sees it, except that late-season players have injuries and rested starters (seed-lock, F6) which contaminate. Stand-in: drop week 18 rows of seed-locked teams.
- **Odds:** 30% it holds. Middle +0.5% of the error, 80% range −1.0% to +2.0% (a method on the same data, so the low end is below zero).
- **Home (W24):** `voe`'s next build (also the home of I613), else D13.
- **Not a repeat:** I481 and I794 vary *how many seasons*; none weights games within the last season (searching for "late-season form", "second half of last" and "last eight weeks" finds nothing; I303 is a pressure term in the same season).

---

## D11 **A team's efficiency over expected earns it more plays next game, as a player's efficiency earns him more targets.**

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

---

## D12 (a): A quarterback's style splits between him and his play-caller

**The idea.** **When a quarterback stays and his offensive coordinator changes, the traits that belong to the play-caller (throw depth, pass rate over expected, shotgun) lose their season-to-season carry, and the traits that belong to him (sacks per dropback, scrambles) keep it.** From P1 (a unit's habits belong to its play-callers: F385, F391), F844 (pass rate over expected is mostly the coach's), F20 and F21 (sacks and depth as the QB's), and the play-caller exploration's defensive carry (+0.67 kept, +0.17 with a new DC). It takes the pattern from the team level down to each of a quarterback's traits.

**Lens:** (a).

**The test.**
- **Data:** play-by-play 2006-2024 (QB-seasons with 250+ dropbacks, the same main QB in both seasons); the staff table (`oc_open`) for the change.
- **Target:** for each trait, the season-to-season r for "OC kept" against "OC changed" (head coach kept in both groups, so the change is the coordinator's alone).
- **Pass rule (written now):**
  - throw depth's r drops by 0.15 or more with an OC change (interval above zero, QB-seasons resampled);
  - sacks per dropback's r drops by under 0.05.
  - Both must hold.
- **Null:** 19 copies with the OC-change label shuffled among QB-seasons of the same season.
- **W37:** plant a shift of half a standard deviation in throw depth on OC-change seasons, drawn fresh for each QB. The test must find an r drop of about 0.1 or more in 18 of 20 draws, and none on the unplanted copy.

**Data wall:** observable.

**Odds:** 45%. Middle: throw depth's r drop of 0.12 (80% -0.05 to +0.30).

**Home:** N21 (changes: a new QB or a new coach; unrun).

**Not a repeat:** I413 asked this of receivers' target share, and F844 of the team's pass rate with a QB change. No row splits a QB's own traits by a coordinator change (searched "OC change", "coordinator change" with QB).

---

## D13 **The pass-rusher pressure repeat is one charter's habit, not the rusher's skill, so a second free source should break it.**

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

---

## D14 **A starter's injury raises the next weeks' starter-out rate on the same team and position, fading like aftershocks after a quake.**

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

---

## D15 ·  **A team's next game's rushing yards fall with each starting lineman out and with a stuffing front, and the two just add.**

*From:* F500 (the lineman's absence costs the line), F317 (the front's stuff rate is the front's: +3.9% next game), F315, I510(b) (the absence as a column for pressure), F514.

**Lens:** (c) two findings from different levels joined in one plain additive test: a **player** (the starting lineman named out by Saturday) and a **unit** (the defense's front stuff rate, F317).

**The test**
- **Data:** `load_rosters_weekly` `status`, `load_injuries` for starters out (2018-2024 for the line's snaps), play-by-play for rushing yards and the opponent's stuff rate (carries for zero or negative yards over the front's previous 8 games, pulled), the crude forecaster's team rushing board.
- **Target and yardstick:** next game's team rushing yards on the yardstick's board. Margin beside Elo is also reported (expected to tie, P31); below the margin: team rushing EPA a carry.
- **Pass rule:** with the count of starting linemen out and the opposing front's stuff rate added as two plain columns (no interaction), the board's error falls **at least 0.3%** with the 90% interval across test seasons above zero, each column's partial gain above zero in at least 4 of 6 seasons, and it beats 19 shuffled-column copies.
- **Null:** each column shuffled across games within the week.
- **W37 planted check:** plant −4 rushing yards per lineman out and −3 yards per standard deviation of the front's stuff rate into the real rows; both must be recovered to within a third of their sizes, and none found when nothing is planted.
- **Data wall (W26):** free data sees who is out and what the front did, not the blocking scheme. Stand-in: the starter list from last season's snaps.
- **Odds:** 35% it holds. Middle +0.3% of the board's error, 80% range −0.3% to +0.9% (a method on the same data: the low end is below zero).
- **Home (W24):** D13.
- **Not a repeat:** I510(b) reads the absence for *pressure*; F317 forecasts the stuff rate itself; I521 and I563 are about backs and personnel. Searching for the absence beside the front's stuff rate on rushing yards finds none.

---

## D16 ·  **A rookie's last college season adds to his draft pick for his first NFL season's work.**

*From:* F533 (draft pick alone removes 43% of a rookie's opportunity error), F700 and F701 (draft-slot's prior), I676 and I732 (the combine sets a rookie's style: the only pre-NFL body data read so far), I828 (draft slot as a prior for thin histories, killed in WAR). The college *production* itself has never been read.

**Lens:** (g) a free source we haven't read: College Football Data (tier 3, key already in `pcf/.env`, listed "○ To explore" in `DATA_SOURCES.md`).

**The test**
- **Data:** a one-time pull of CFBD's player season stats for 2015-2023 (receiving and rushing: receptions, yards, touchdowns by player and school), plus team totals for the same school-season (to make shares). Join to nflverse `load_draft_picks` (`season`, `pick`, `position`, `college`, `pfr_player_name`) by name, school and draft year; unmatched rookies are listed and dropped. NFL side: first-season targets or carries per team game from `load_player_stats`, classes 2016-2024.
- **Target and yardstick:** first-season opportunities per team game, scored as squared error beside draft-slot's prior (pick, position, career year). Then the same input on the crude forecaster's rookie yards.
- **Pass rule (written now):** adding college final-season share of his team's yards from scrimmage and his share's change from the year before to draft-slot's prior cuts squared error by **at least 1.0%**, with the 90% interval of the per-class gains (walk-forward, each class forecast from earlier classes only, 2019-2024) above zero and above the best of 19 shuffled copies. A first-round-only read is reported, not the rule.
- **Null:** the college columns shuffled across rookies *within the same position and draft round* (19 copies), so the pick is kept and only the college information is destroyed.
- **W37 planted-effect check:** add a fake +3 points of target share per standard deviation of the college share to a rookie's first-season target share (on the real rows). The model must recover +2 to +4 points. With nothing planted the real column must score inside the copies.
- **Data wall (W26):** free data sees college stats for FBS players, not FCS, not transfers' fit with a scheme, and not college snap counts. Stand-in: share of team yards, which already says who the offense used.
- **Odds:** 30% it holds. Middle +2% of squared error, 80% range −0.5% to +6% (a new column of information: the high end is at least twice the middle).
- **Home (W24):** D13. It adds a data source, so it needs the CEO's sign-off before it runs ("Needs CEO sign-off first").
- **Not a repeat:** searching IDEAS, FINDINGS and HUNCHES for "college" and "CFBD" gives no row. I132, I676 and I732 read the combine's body and speed, never college production.

---

## D17 (g): College target share beside the draft-slot prior

**The idea.** **A rookie receiver's or back's last-college-season share of his team's receiving yards (a "dominator" share) adds to draft-slot's prior for his first-season target share.** College Football Data is a free source with a key already in `.env`, and nothing has read it. From F700-F704 (draft-slot's prior and what adds beside the pick) and F1 (target share is the player's: perhaps already in college).

**Lens:** (g).

**The test.**
- **Data:** College Football Data's player season stats (receiving yards by player and team) 2010-2023; draft picks and the id map to join; player stats for the rookie season.
- **Target and yardstick:** the rookie's season target share (WR, TE, RB drafted), the crude forecaster's receiving yards beside it.
- **Pass rule (written now):** draft-slot's prior plus the college share against the prior alone, walk-forward 2014-2024. The squared-error gain has an interval above zero, and the gain beats 19 copies with the college share shuffled within draft rounds.
- **W37:** plant a college-share effect (+2 points of target share per 10 points of college share). The test must recover it at about that size.

**Data wall:** observable, but **it is a new data source and needs the CEO's yes before it runs.** The join from college names to `gsis_id` is the main risk.

**Odds:** 40%. Middle +2% of the squared error on rookies' target share (80% -1% to +6%).

**Home:** D13 (waiting on the CEO's data-source yes).

**Not a repeat:** no row reads college data (searched "college", "CFBD").

---

## D18 **A defense's share of its outside linebackers who rush adds to its next game's stuff rate, beside the front's own stuff rate.**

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

---

## D19 (e): F844 attacked through forced quarterback changes

**The idea.** **F844 reads its "new QB" drop (+0.59 with the same QB against +0.35 with a new one) as the quarterback's part of pass rate over expected. But teams change QBs on purpose, often alongside a new plan.** If the drop is the QB's, it should hold when the change was forced: the starter hurt before or early in the season. If the plan did it, the drop shrinks on forced changes.

**Lens:** (e).

**The test.**
- **Data:** injuries (2009 on) and weekly rosters for the starter's absence; play-by-play neutral pass rate over expected; the staff table to drop coach changes.
- **Target:** season-to-season r of pass rate over expected for the same head coach, in three groups: same QB, forced new QB (the starter out 8+ games from injury), chosen new QB.
- **Pass rule for "F844 breaks":** the forced group's r is within 0.10 of the same-QB group's, and below the chosen group's r is not.
- **Null:** the forced label shuffled within new-QB seasons.
- **W37:** plant a QB-owned pass lean (+3 points of pass rate a QB, carried with him). The test must show it in both new-QB groups.

**Data wall:** observable. Forced changes are few (about 40 team-seasons); the report says how wide that leaves the interval.

**Odds:** 30% that it breaks (F844 kept 70%). Middle: the forced group's r +0.48 (80% +0.30 to +0.62).

**Home:** N21.

**Not a repeat:** F844 didn't split new QBs by cause. No row uses forced QB changes (searched "forced").

---

## D20 (c): The receiver's share times the coach's volume

**The idea.** **A receiver's next-season yards are his own target share (F1, the player's) times his team's pass volume from the head coach's card (F721, F844, the coach's), added as one input. It beats his share times the team's last-season pass volume when the head coach changes.** It joins two levels: the player owns the share and the coach owns the volume.

**Lens:** (c).

**The test.**
- **Data:** player stats 2006-2024 (targets, receiving yards); coaching-choices' walk-forward card (`history.parquet`: pass rate over expected for the coach); schedules for the new head coach.
- **Target and yardstick:** the crude forecaster's receiving yards for next season (WR and TE, 40+ targets), on seasons where the head coach changed.
- **Pass rule (written now):** share × coach-card volume against share × team-past volume. The squared-error gain has an interval above zero on coach-change seasons, and doesn't reverse on the earlier seasons.
- **Null:** 19 copies with coaches shuffled among the season's new head coaches.
- **W37:** plant a known pass-volume shift (+40 attempts a season) for new coaches with a high card. It must be recovered as a yards gain of about 40 × catch rate × yards per catch per target share.

**Data wall:** observable.

**Odds:** 25%. F725 says a new coach's own average forecasts worse than the team's past in his first season, and F848 that his pass lean adds nothing to rookies. Middle +0.3% of the squared error on coach-change seasons (80% -1.0% to +1.5%).

**Home:** `player-opportunity`'s next round.

**Not a repeat:** F848 tested rookies' snap share, and F725 the team's own pass-or-run. No row joins a veteran's own share with the new coach's volume on yards.

---

## D21 **A rookie's average draft position (ADP) adds to his draft pick for his first-season opportunities.**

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

---

## D22 ·  **A team with a weak kicker goes for it on fourth down in the 40 to 55 yard zone, and a team with a strong one kicks.**

*From:* F724 and I781 (the league's own level is most of the go-or-kick gain), I783 (the offense's own execution in the grade), F385 (a coach's fourth-down go rate is his), I264 (kickers' field goals over the make rate repeat 0.14 by team).

**Lens:** (f) a long shot, under 20%. Coaches are said to decide on the situation; the kicker's range is a known input to a real coach and may be missing in our model.

**The test**
- **Data:** play-by-play 2006-2024: fourth-down plays between the opponent's 33 and 45 yard line (a 50 to 62 yard kick), the kicker's make rate by distance bucket from *earlier* seasons and games (pulled toward the league by the stabilization constant), coaching-choices' situation model (`play-caller`/coaching-choices' rung 2).
- **Target and yardstick:** the go-or-kick call's log loss beside the shipped situation model, held out 2019-2024, with no reversal on 2010-2018.
- **Pass rule:** adding the kicker's pulled make probability at the distance cuts log loss **at least 0.3%**, with the 90% interval of the per-season gains above zero and above 19 copies, and the sign right (a weaker kicker means more going for it) in both eras.
- **Null:** kicker ratings shuffled among kickers in the same season (19 copies).
- **W37 planted check:** plant a +5 points of go chance per −10 points of make chance on real rows; recover +3 to +7. None planted: the copies read zero.
- **Data wall (W26):** free data sees the kicker's record, not the weather he hit in or his practice. Stand-in: the kicker's earlier-season rate only.
- **Odds:** 15% it holds. Middle +0.2% of log loss, 80% range −0.2% to +0.8% (a new column of information: the high end is at least twice the middle).
- **Home (W24):** D13 (I783's home is coaching-choices' next build, which doesn't read a kicker).
- **Not a repeat:** I783 prices the *offense's* conversion chance; I781 the league's level; I264 is kicking as a team input. No row puts the kicker's range into the call model.

---

## D23 (f): Coaches about to be fired go for it on fourth down

**The idea.** **In weeks 10-18, head coaches who will be fired at season's end go for it on fourth down more than the situation says. The extra over their own earlier rate forecasts the firing beyond the team's record.** It's the coach's version of the trailing team's Hail Mary, and it would be a coach-level signal free data can see.

**Lens:** (f).

**The test.**
- **Data:** play-by-play fourth downs 2006-2024; coaching-choices' go-rate-over-expected situation model (earlier seasons only); the staff table and schedules for the firing (head coach not back next season, retirements dropped where the table notes them).
- **Target:**
  1. go rate over expected, weeks 10-18 minus weeks 1-9, fired against kept;
  2. a firing logit with record and point margin, with and without that change.
- **Pass rule (written now):**
  - the fired coaches' late rise is +4 points of go rate or more above the kept coaches', interval above zero;
  - **and** it adds to the record's firing logit (log loss gain interval above zero).
- **Null:** the "fired" label shuffled among coaches with the same record band.
- **W37:** plant +5 points of late go rate on fired coaches. The test must recover about +5.

**Data wall:** observable. Retirements and resignations are noisy labels.

**Odds:** 12% that both parts hold. 30% for the rise alone. Middle +2 points (80% -2 to +6).

**Home:** D13.

**Not a repeat:** no row on hot-seat or firing behaviour (searched "hot seat", "fired at season").

---

## D24 (d): The new-coach bump is regression to the mean

**The idea.** **The bump a team gets after a mid-season firing is mostly regression to the mean, as in labour economics' "Ashenfelter dip".** Workers who enter training programs had just had a bad spell and would have recovered anyway. Teams fire coaches after bad stretches, so an interim coach looks like an improvement. From the play-caller exploration (mid-season changes move the calls by nothing measurable), F5 and F89 (what moves after changes), and N21's change frames.

**Lens:** (d).

**The test.**
- **Data:** schedules (head coach per game, 1999-2024: about 60 in-season changes); play-by-play EPA per play, offense and defense.
- **Target:** EPA per play over the games after the change, minus the games before, against matched control team-seasons with an equally bad stretch at the same point in the season and no firing (matched on the last 4 games' EPA margin and the record).
- **Pass rule (written now) for "it's regression":** the fired teams' after-minus-before gain is within 0.02 EPA a play of the matched controls' gain, and the controls' own gain is above zero (intervals by resampling the teams).
- **Second outcome (W32):** the same on the closing spread's error after the change. Does the market overrate the bump?
- **Null:** controls drawn from random 4-game stretches instead.
- **W37:** plant a +0.04 EPA-a-play true bump on the fired teams. The test must find about +0.04 beyond the controls.

**Data wall:** observable.

**Odds:** 65% that it's mostly regression. Middle: a true bump of +0.01 EPA a play (80% -0.03 to +0.05).

**Home:** N21.

**Not a repeat:** no row tests regression to the mean around firings (searched "interim", "firing", "Ashenfelter").

---

## D25 ·  **An offense is worse the second time a division rival's defense sees it (baseball's "times through the order").**

*From:* F131 (no team-by-condition term repeats), F385 and F391 (the coach and coordinator own how a team plays: familiarity could blunt it), P31 (no team input paid at the margin beside Elo), I594 (VOE interactions, which only mention division in passing).

**Lens:** (d) an analogy from another field: a baseball starter is hit harder the third time through the lineup, because the hitters have seen him. A defense that has seen an offense's plan two weeks earlier, or earlier that season, may do the same in a rematch.

**The test**
- **Data:** `load_schedules` (`div_game`, `week`, `home_team`, `away_team`, 2006-2024), play-by-play for the offense's EPA a play, our team-efficiency ratings and Elo as controls, the crude forecaster's team yards board.
- **Target and yardstick:** the offense's EPA a play in the second game of a division pair in a season, minus its pre-game rating and Elo's expectation, against the first game. At the margin: the game margin beside Elo (expected to tie). Below the margin: the offense's EPA a play, and team yards.
- **Pass rule:** the second meeting's offense EPA miss is **at least 0.02 EPA a play worse** than the first meeting's, 90% interval below zero, in both 2006-2015 and 2016-2024, and beyond 19 copies; on the team yards board it adds at least +0.1%.
- **Null:** a placebo: the same teams' non-division games two weeks apart, and 19 copies with the "second meeting" label shuffled between a team's two division games.
- **W37 planted check:** plant −0.05 EPA a play on the second meetings' offense; the test must recover −0.03 to −0.07. With none planted, the placebo reads zero.
- **Data wall (W26):** free data sees it; whether it's "familiarity" or just revenge-regression from a win is not seen. Stand-in: control for the first game's margin.
- **Odds:** 20% it holds. Middle −0.01 EPA a play for the offense in the second meeting, 80% range −0.04 to +0.02 (a method on the same data: low end crosses zero).
- **Home (W24):** D13.
- **Not a repeat:** searching IDEAS, FINDINGS and HUNCHES for "rematch", "second meeting" and "division game" finds only I594's passing mention. F131 tested home, opponent type and half-time state, not familiarity.

---

## D26 **The spread is priced too light on a backup starter, so the backup's team covers more than the line says.**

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

---

## D27 ·  **A player's prop line moving in the last days before kickoff tells us about his snaps before the injury report does.**

*From:* F133 (a Questionable listing adds a little beside participation), F72 to F75 (availability), F57 (the new slot adds beside his own past yards). The odds-collection archive is listed as a market input but is not read as a *sensor of his role*.

**Lens:** (f) a long shot, under 20%.

**The test**
- **Data:** the private `pcf-data` ESPN props archive (open and current line for a player's receiving or rushing yards; history 2022 on, deep from 2024; no prices) and our own Odds API snapshots since 2026-10-28. Snap counts from `load_snap_counts`, participation's next-game forecast from the shipped history.
- **Target and yardstick:** the snap-share miss (actual minus participation's forecast), and, on the crude forecaster, the player's next-game yards.
- **Pass rule:** the line's move from open to current, in standard deviations of the player's own lines, has a partial correlation with the snap-share miss whose 90% interval is above zero, a slope of **at least 0.5 points of share per standard deviation**, and it beats 19 shuffled-move copies; on the crude forecaster it adds at least +0.3% with the interval above zero.
- **Null:** the move shuffled across players in the same week, and a placebo move taken from the *previous* week's open-to-current gap (which can't know this week's news).
- **W37 planted check:** add 2 points of share to the snaps of players whose moves are in the top quartile. The model must recover 1 to 3 points. With nothing planted, the real move must sit inside the copies.
- **Data wall (W26):** partly. Only about two seasons of deep history, no prices, and a big line move may simply be a game script change. Stand-in: the move net of the game total's move for the same game.
- **Odds:** 12% it holds. Middle +0.3 points of snap share, 80% range −0.4 to +1.0 (a new column of information, so the high end is over twice the middle).
- **Home (W24):** D13.
- **Not a repeat:** searching the logs for "prop line" and "props line" finds nothing; props appear only as a product and the collection setup.
