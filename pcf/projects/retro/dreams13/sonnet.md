# Retro 13's dreams: Sonnet 5.5

> Written 2026-12-17 for retro 13's model comparison. Blind to the Haiku and Opus files. Read: `pcf/CLAUDE.md`, `IDEAS.md`, `FINDINGS.md`, `HUNCHES.md` (searched, not read line by line: the logs are about 1.1 MB), `NIGHT_BATCHES.md`, `DATA_SOURCES.md`. Nothing is written to `IDEAS.md`; the strategy chat does that. Odds are my gut, written before any test.

**Nine dreams, ids I940 to I948.** Every lens is covered at least once (b, d and f more than once).

| id | Lens | Odds it holds | Middle (80% range) | Home |
|---|---|---|---|---|
| I940 | g, a free source unread | 30% | +2% of a rookie's squared error (−0.5% to +6%) | D13 (needs the CEO's yes for a new source) |
| I941 | f, a long shot | 12% | +0.3 points of snap share (−0.4 to +1.0) | D13 |
| I942 | a, a pattern that pays, taken to a new level | 25% | +0.02 EPA a dropback allowed per absent starter (−0.01 to +0.05) | D13 |
| I943 | b, a killed idea flipped | 30% | +0.5% of the roster-change test's error (−1.0% to +2.0%) | `voe`'s next build, else D13 |
| I944 | c, two levels joined | 35% | +0.3% of next game's team rushing yards error (−0.3% to +0.9%) | D13 |
| I945 | d, an analogy (finance) | 30% | +0.6% of the range score (−0.4% to +1.8%) | D13 |
| I946 | e, a settled finding attacked | 10% | +0.02% of next game's passing yards error (−0.15% to +0.2%) | D13 |
| I947 | d, an analogy (baseball) | 20% | −0.01 EPA a play for the offense in the second meeting (−0.04 to +0.02) | D13 |
| I948 | f, a long shot | 15% | +0.2% of log loss on the go-or-kick call (−0.2% to +0.8%) | D13 |

---

## I940 · `dream, retro 13` **A rookie's last college season adds to his draft pick for his first NFL season's work.**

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

## I941 · `dream, retro 13` **A player's prop line moving in the last days before kickoff tells us about his snaps before the injury report does.**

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

## I942 · `dream, retro 13` **A starting cornerback or safety being out costs his defense passing yards, read the way F500 read a missing lineman.**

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

## I943 · `dream, retro 13` **Only the end of last season counts: a player's job value built from the last third of last season beats the whole season's, for next season's roster test.**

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

## I944 · `dream, retro 13` **A team's next game's rushing yards fall with each starting lineman out and with a stuffing front, and the two just add.**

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

## I945 · `dream, retro 13` **Forecast misses come in quiet and wild stretches, so a range should widen after a wild week (finance's volatility clustering).**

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

## I946 · `dream, retro 13` **There may be a small clutch trait after all: F3 read it with a test that only a large one could pass.**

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

## I947 · `dream, retro 13` **An offense is worse the second time a division rival's defense sees it (baseball's "times through the order").**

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

## I948 · `dream, retro 13` **A team with a weak kicker goes for it on fourth down in the 40 to 55 yard zone, and a team with a strong one kicks.**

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
