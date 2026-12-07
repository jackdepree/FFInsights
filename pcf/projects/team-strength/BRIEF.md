# Brief: Team strength (`team-strength`)

> **Status:** **reopened 2026-12-07** (the CEO: "Unpark team-strength too"; see "The reopened round" below). First kickoff, 2026-12-02 (the CEO: "Okay, let's start the team strength expert."). The CEO's scope and hunches H166-H171 came the same day, then the methods ("Yes, all three") and the benchmark (the market's closing spread). **Explored 2026-12-02** (`EXPLORATION.md`): GO by the rule; top-down wins at every horizon, bottom-up misses players, nothing adds to the market. Waiting for the CEO's direction; the brief is agreed after it. · **Layer:** composite · **Cadence:** in_season (and the preseason, if the CEO's hunches point there)

## The reopened round (2026-12-07)

> The CEO, 2026-12-07: "Unpark team-strength too." The unpark list's first trigger is met: **VOE reopened and shipped** player values for receivers, backs and coverage (`EXPLORATION.md`, "What would unpark it"). The CEO's hunches for this round come next. The data menu (W30) is below, as plain facts.

### What changed since the park (2026-12-02)

- **VOE shipped** (F440-F455). Every player has a value for each job: QB, back, receiver, pass rush, coverage, run defense, plus a line value and a unit plus-minus. Values are shrunk and pooled over three seasons. Defense's values are measured against the player's position group. Summed over a roster, they carry to a team's next season: offense +11.85%, defense +6.14% on the roster-change test. Defenders' values follow them when they move (pass rush keeps 94%, coverage 95%, run defense 77%). QBs' and backs' don't (2%, −9%), and receivers' do (91%).
- **dline-play v3 tied v2** (N13, F520). The run rating that hurt bottom-up wasn't fixed, so that unpark trigger isn't met. A front's run rating still hurts bottom-up (F418).
- **The next opponent's allowed yards a carry** graduated on rushing (I227, N5): +0.43% on the rushing board.
- **Coaches:** defensive calls follow the defensive coordinator; pace and tempo the offensive coordinator (F565). A known owner leaving adds nothing (F566).
- **referee-crews:** a game's crew moves nothing (F581).

### The data menu (W30)

**From VOE** (`outputs/voe/<run>/history.parquet`, retrospective):
- Keyed by player, season and job. Columns: team, position group, chances, value (shrunk, per chance), points (expected points a chance), sd, 80% range, and whether it's in the shipped roster sums.
- Covers 2016-2024 values. The roster-change test ran 2019-2024.
- **Known the day after the Super Bowl** for the whole season. So in season, a team's VOE view is **last season's values summed over this week's expected lineup** (participation-live's chances, availability's who-plays). This season's games can't enter until the season ends.

**Team-strength's existing parts** (all in season, walk-forward):
- Elo: rating, margin, total, win chance.
- team-efficiency: four unit ratings, opponent-adjusted.
- qb-talent: the QB's value in points against the average backup.
- line-play and dline-play: the line's pass and run ratings, the front's pressure and run ratings.
- availability: who plays and games lost. participation-live: each player's chances.
- pace, environment and game-replay's cone.

**The targets:** next game's margin (2016-2024), the rest of the season, and next season's win total. The benchmark is the market's closing spread. The 2025 vault stays closed.

**What free data can't see (W26):**
- Who covers whom on a play, and who blocks whom. VOE's coverage and line values are stand-ins: on-field credit, not matchups (P28).
- Special teams players.
- Practice reports beyond the injury designations.

### Already homed here (run in this round or its build)

- **I459:** VOE's roster sums in bottom-up, beside the unit ratings, on next game's margin. This is the unpark test itself.
- **The change shifts:** I380 (a smooth prior by how much we've seen of a backup), I381 (the scheme after a QB change), I382 (the new starter's time with the team and coach), I384 (a backup start lowers the pass rate), I411 (one shift table for every change).
- **Retro 7's dreams:** I419 (a head coach's efficiency arrives in his second season) and I420 (a roster's aging as a team shift).
- **H168's note** (the CEO, 2026-12-02): "with VOE, I would lean bottom-up". The first round's H168 held for top-down *without* VOE.

### The CEO's hunches for this round (2026-12-07, word for word)

> "I am 40% confident that bottom up will now beat top down on pure sums. I am 50% confident that vow helps defenders the most. I am 60% confident that known changes matter more now that voe is fixed and included. I am 70% confident that binning voe over different roles and charters will predict future outcomes better than a sum of a team's voe. I want to explore interaction effects within and between teams and situations for voe when predicting future team level outcomes, but I am not quite sure the most appropriate methods to do so."

| # | The claim | Kind | Data wall (W26) | The CEO | Claude (the exact claim first) |
|---|---|---|---|---|---|
| H189 | With VOE, bottom-up beats top-down on pure sums (read on next game's margin) | Claim | In season, last season's VOE over this week's lineup | 40% | 15%; about −3% against Elo (80% −6% to +1%), up from −6.5% |
| H190 | VOE helps defenders the most (defense's sums add more than offense's) | Claim | Observable | 50% | 40% |
| H191 | With VOE, known changes matter more (the value a change loses or gains, beside the change flags) | Claim | Who plays: availability's forecast stands in for the inactives | 60% | 35%; about +0.3% (80% −0.2% to +1.0%) |
| H192 | VOE binned over roles and "charters" (by down, by play type, by binned win chance; the CEO, 2026-12-07) beats a team's VOE sum | Method | Observable: each bin's job values come from that bin's plays | 70% | 30%; about +0.3% (80% −0.5% to +1.2%). Against it: dline-run's bins by down and seven other cuts didn't repeat (F417) |
| I594 | (the CEO's push, Claude's idea) VOE's interactions within and between teams and situations | Method, conditional | Observable; no matchup ids (who covers whom) | | 20%; about +0.2% (80% −0.6% to +0.8%) |

**I459** (VOE's sums beside the unit ratings) is the plain test under all of them, and I594's plain twin.

### What we expect (W16)

**A scouting report added to a scoreboard.** Elo is the scoreboard: it already knows how good a team has been. VOE is the scouting report: who is on the field this week and how good each is. A scouting report helps most when the roster changes (injuries, trades, a new season) and little when it doesn't. So VOE should narrow bottom-up's gap to top-down (−6.5%) without closing it, help most at **next season's** horizon and after **known changes**, and add little to the market at next game.

The results we expect, in plain units:
- Bottom-up with VOE about −3% against Elo on next game's margin (not a win).
- Next season's wins: VOE adds clearly (the roster-change test is that horizon).
- Defense and offense similar; coverage the newest piece.
- Interactions and bins tie the sums (the first round: interactions −1.9%, I433 0 of 3).

### How to test the interactions (I594): three ways (the CEO picked all three, 2026-12-07: "Use all three methods please")

1. **Simple: named matchups, written before the run.** A short list of terms, each the difference between one side's unit and the opponent's counter-unit:
   - passing (QB plus receivers) against coverage;
   - the line's pass value against the opponent's pass rush;
   - backs plus the run line against run defense.

   Each is also crossed with a few situations: home, rest, a dome or weather, divisional. Fit by ridge, walk-forward. **Assumes** we can name the pairs that matter. **Cost:** an hour.
2. **Structured: every pair, through a few shared factors** (a factorization machine). Each team's VOE job values get a small set of learned "styles", and every offense-job × defense-job pair interacts through them. That learns all pairs with few numbers, shrunk toward none. **Assumes** interactions are low-rank, a few styles explaining most. **Cost:** half a session.
3. **Exploratory: find on early seasons, confirm on later ones.** Boosted trees on all VOE jobs and situations, fit on 2016-2020. Their interaction scores (SHAP interaction values) name the top three pairs. Only those three are then tested as plain terms on 2021-2024, which the search never saw. **Assumes** a real interaction is stable across seasons. **Cost:** a session. It guards against the search's own luck: finding and testing happen on different seasons.

Whatever the way, every interaction is read beside the sums (I459), and the tie goes to the sums.

### Pass rules for the reopened round (committed 2026-12-07, before any run)

**The frame for every test:** regular-season games, next game's home margin. Walk-forward: each test season is fit on earlier seasons only (W27). Test seasons 2019-2024 (VOE's values start 2016, so last season's values reach games from 2017; 2017-2018 are training only). Intervals are 90%, from resampled season-weeks. A tie goes to the simpler side, named in each row.

**VOE on a game:** each player's VOE value from **last season** (the shipped jobs: QB, back, receiver, pass rush, run defense; coverage, line and unit too, for H190 and H192). It's weighted by his share of the team's snaps in its previous 3 games, and players listed Out or Doubtful on this week's report are dropped. Summed by job for each side, for the home team and for the away team.

**Bottom-up:** the first round's parts (qb-talent's value and backup flag, line-play, dline-play) plus VOE's sums. **Top-down:** Elo plus team-efficiency's four units. Both by ridge.

| # | Holds if | The simpler side |
|---|---|---|
| I459 | Bottom-up plus VOE's job sums beats bottom-up alone | bottom-up alone |
| H189 | Bottom-up plus VOE's sums (plain sums, no interactions) beats top-down | top-down |
| H190 | Defense's VOE sums add more to bottom-up than offense's: drop-one gains, the difference's interval above zero | — |
| H191 | The VOE value a team is missing this week (the summed last-season value of players Out or Doubtful who'd have played, less their usual backups'), beside Elo and the change flags (backup QB, new coach, line and secondary starters out), clearly adds | Elo and the flags |
| H192 | VOE job values computed within bins (down 1, 2, 3-4; pass, run; win chance under 25%, 25-75%, over 75%), each bin's sum weighted by how often the team plays in it, beat the plain job sums beside bottom-up | the plain sums |
| I594, way 1 | At least one named matchup (passing against the opponent's coverage, the line's pass value against the opponent's pass rush, backs plus the run line against run defense; each also crossed with home, rest, a dome and divisional games) clearly adds beside VOE's sums **and** beats its 19 shuffled copies | the sums |
| I594, way 2 | A factorization machine (rank 2-4, offense jobs × the opponent's defense jobs) beats the plain sums | the sums |
| I594, way 3 | The 3 strongest interaction pairs found by boosted trees on 2017-2020 (SHAP interaction values) clearly add as plain terms on 2021-2024, which the search never saw | the sums |

**Secondary horizon (reported, not a pass rule):** next season's win total, from VOE's season sums against last season's wins and Elo's end-of-season rating.

## Why now

- **Everything it reads is built:** Elo, team-efficiency, qb-talent, line-play, dline-play, pace, environment, availability and game-replay are all done.
- **The game simulator waits on it.** The CEO decided on 2026-12-02 that in-season VOE no longer blocks the simulator (decision 0071), so team-strength is now first in line for the simulator.
- **Ten open ideas are homed here:**
  - I41 (a new head coach's defense shift), I54 (the offense's flat shift after an in-season QB change), I247 (the backup-start offset by dropbacks seen): all three graduated from N4.
  - I380 (that offset as a smooth prior), I381 (the scheme shift after a QB change), I382 (the new starter's time on the team and with the coach), I384 (a backup start lowers the team's pass rate).
  - Retro 7's dreams: I411 (one shift table for every kind of change), I419 (a head coach's efficiency arrives in his second season) and I420 (a roster's aging as a team shift).
- **The next build starts retro 8.** game-replay was the first build since retro 7.

## The usual way

- **A power rating** is a team's worth in points against an average team on a neutral field. The well-known ones:
  - FiveThirtyEight's Elo, adjusted for the starting QB;
  - ESPN's FPI;
  - Sagarin's and Massey's ratings;
  - the bettors' own ratings.
- **They're built from three things:**
  - results (margins, and Elo's updates after each game);
  - efficiency adjusted for the opponent (EPA a play, success rate, DVOA);
  - a preseason prior: last season's rating pulled about a third of the way back to average, plus roster changes and the market's win totals.
- **On top of the rating, each game gets adjustments:**
  - home field;
  - rest and travel;
  - the starting QB, which is the biggest single adjustment;
  - injuries and weather.
- **The yardstick is the closing spread.** A good rating lands within a point or so of the market on most games. The market is the benchmark nobody beats by much.

## Two analogies

- **A conglomerate's sum of the parts** (equity analysis).
  - An analyst values a conglomerate two ways:
    - **Top-down:** what the whole company is worth from its earnings and its stock price.
    - **Bottom-up:** valuing each division on its own and adding them up.
  - The two rarely agree, and the gap (the "conglomerate discount") is itself information.
  - **For us:**
    - **Top-down** is Elo and team-efficiency, which read the team's results.
    - **Bottom-up** is the units: the QB (qb-talent's points to his team), the line (line-play), the front (dline-play), with pace and the coaches on top.
  - **The open questions:**
    - Do the units add up to the whole, or overlap? Elo and efficiency already agree at r 0.90.
    - When top-down and bottom-up disagree, which one is right next week?
    - Is the gap a signal of its own, like a team whose units are better than its results?
- **Sensor fusion in navigation** (a Kalman filter).
  - A ship's navigator keeps a running position from speed and heading ("dead reckoning"). Each new fix (a GPS reading, a star sight) corrects it, weighted by how noisy that fix is.
  - **When the captain changes course, the navigator moves the estimate at once.** He doesn't wait for the next fixes to show the turn.
  - **For us:**
    - The rating is the dead reckoning.
    - Each game's result and efficiency is a noisy fix.
    - A known change (a new starting QB, a new head coach, a backup start, a star out) is a course change, known before the next game shows it.
  - **The open questions:**
    - How much should one game move the rating, and does that differ by team or by season?
    - Which changes should move it before any game is played? Our change rows say flat shifts (F380-F382), and I411 asks for one table for all of them.

## What we already have

**Ratings and forecasts:**
- **Elo** (`elo`): each team's rating and pre-game win chance, and the margin and total it implies. It misses next game's margin by 10.18 points a game.
- **team-efficiency:** offense and defense EPA ratings, adjusted for the opponent.
  - Its margins correlate with Elo's at r 0.90.
  - Alone it misses by 10.26 points; with Elo, 10.15 (−0.26%, a tie; team-efficiency R18).
- **qb-talent:** the QB's next-game and next-season EPA a dropback, his designed runs, and his value in points against the average backup. The market moves about two-thirds of that value (F184, F185).
- **line-play and dline-play:** the line's pass and run ratings, the front's pressure and run defense, and the matchup.
- **pace and environment:** the play mix and the conditions' tax.
- **game-replay:** the shipped cone around Elo's centre, with 80% bands holding 80-83%. **The market's own cone beats every rung we have by 2-4%** (F406).
- **availability:** who plays, and games lost.

**What the findings say about team strength** (`FINDINGS.md`, Teams and Coaches and play-callers):
- **After a change, the forecasts miss by a flat shift:**
  - a new starting QB in season: the offense does worse for 4 games whoever comes in (F381);
  - a new head coach: his defense allows more in his first 4 games (F380, flagged small);
  - a backup start: a narrower game plan (F390).
- **How a team plays follows its play-callers; how well it plays doesn't follow the head coach** (F385). A defense's faced tendencies follow its defensive coordinator (F391).
- **Roster continuity on its own adds nothing** (F56). The snap-weighted games-lost forecast beside Elo gained in only one season (F75).
- **Betting against the line on change games alone doesn't pay** (F7, F50).

**VOE:** parked since 2026-11-20. It isn't needed for team-strength, and it no longer blocks the simulator (decision 0071). If this exploration finds a missing piece that VOE might hold, it says so, and the CEO decides whether to reopen it.

## What it predicts and how it's split (the CEO, 2026-12-02)

> "I think it should definitely predict, I would say, all three. So it should predict the next game margin, it should predict the rest of season, and it should predict the next season win total. I think it should definitely be an offensive rating and a defensive rating. I think it would be interesting to split it by both offensive passing, offensive rushing, defensive passing, defensive rushing. I think that would be smart."

- **Three horizons:** next game's margin, the rest of the season, and next season's win total.
- **Four unit ratings:** offensive passing, offensive rushing, defensive passing and defensive rushing. Together they make an offense rating and a defense rating, and those make the team's.

## CEO hunches (2026-12-02)

The full rows, with the usual way and Claude's side bets, are in `HUNCHES.md`. The CEO's words are recorded there in full.

| # | Hunch | The CEO's confidence | Claude, for the claim as worded |
|---|---|---|---|
| H166 | **Top-down and bottom-up together forecast next game's margin better than either alone** | 75% | 50%; about +0.5% of the margin's squared error (80% −0.1% to +1.5%) |
| H167 | **The parts add up to the whole** (Claude's reading: the four bottom-up unit ratings add up to the top-down rating, slope 0.8-1.2, with nothing left over that predicts) | 30% | 25% |
| H168 | **When the two views disagree, top-down is closer,** because we don't have VOE yet (with VOE, the CEO would lean bottom-up, for its player-by-player detail and matchups like receiver against cornerback) | 40% | 60% |
| H169 | **A game's noisiness can weight how much it moves the estimate** | 10% | 20% |
| H170 | **Known changes move the unit ratings:** a new QB or head coach, a backup starting, a good left tackle out (rushing worse), a safety out (pass defense worse, more big plays) | 90% | 70%; a non-QB starter beyond his unit's average, 25% |
| H171 | **One game moves the rating little, unless it was a convincing result:** its expected margin (replayed, shuffled, EPA, first downs) was large too | "Pretty confident" (number to come) | 30% (conditional, so P2 is against it); plain twin I432 |

**A method push from the CEO** (in H168's words): "a lot of previous expert outcomes should be fed into this to create interaction effects, especially when we're going from the bottom up perspective". That covers tendencies (pressure rate and run rate on first down), schemes and roles. It's in method 2 below.

## Methods (draft, the CEO takes part in the choice)

1. **Top-down (the usual way).**
   - Four unit ratings from opponent-adjusted EPA (team-efficiency already makes most of them), next to Elo.
   - A preseason starting point pulled toward average, converted to points.
   - **Assumes** results already hold most of what the parts know.
   - **Cost:** small. Most of it exists.
2. **Bottom-up, with the CEO's interactions.**
   - **Each unit from the experts that rate its parts:**
     - offensive passing from qb-talent, line-play's pass protection and the receivers' roles;
     - offensive rushing from line-play's run rating;
     - defensive passing from dline-play's pressure;
     - defensive rushing from dline-play's run defense.
   - **On top of the parts:** pace's tendencies, the schemes, the change shifts (I411; H170) and availability.
   - **Combined by a lasso inside the folds,** then a rung with chosen matchup interactions:
     - the offense's pass protection against the defense's pressure;
     - offensive passing against defensive passing.
   - **Then trees.**
   - **Assumes** the parts' outputs are walk-forward histories (rule e).
   - **Cost:** a session or two. P2 says interactions have usually tied, so the lasso without them is the simple side.
3. **Exploratory: a state-space model (the navigator, made literal).**
   - **Each unit rating is a hidden level that drifts.**
   - **Each game is a reading of it, with its own noise.** That noise is measured from the game itself (H169, H171), from game-replay's replayed games or from the play order shuffled.
   - **Known changes enter as course changes** (H170). Before any game is played, they move the level at once.
   - **It gives all three horizons from one model:**
     - next game is the level;
     - the rest of the season is the level carried forward with its drift;
     - next season is the level after an offseason pull.
   - **Assumes** normal noise and a smooth drift.
   - **Cost:** a session. A Kalman filter is standard in tracking, rare in football ratings.

**The CEO's picks (2026-12-02):**
- **All three methods:** "Yes, all three".
- **The benchmark:** "team strength should be measured against the market's closing spread."

H171's number and Claude's reading of H167 are still open with the CEO. The exploration tests them as written above.

## What we expect (W16, written before the exploration)

**Election forecasting.** A forecaster starts from fundamentals: the economy and incumbency, here the preseason prior and the parts (QB, line, front). As polls arrive, here the games, weighted by quality, the polls take over. The betting market is the prediction market that already reads both.

What that predicts, in plain units:
- **Top-down carries most of the forecast by mid-season.** The parts matter most early in the season and right after a known change.
- **The market stays ahead of everything** by about 2-3% of the margin's squared error, as it did for game-replay (F406).
- **The combination beats Elo alone** by about 0.5%, and closes a quarter or less of the gap to the market.
- **Beside the market,** only the change flags might add anything (about +0.2%).
- **The state-space model ties a well-tuned Elo** (P4: methods tie the simple version), unless the per-game noise is real.

## The exploration's pass rules (written 2026-12-02, before any test)

**Common to every test:**
- **Seasons:** regular seasons 2016-2024 for top-down (Elo's and team-efficiency's walk-forward histories). For bottom-up and the combination, 2019-2024, since line-play's history starts in 2019. The 2025 vault stays closed.
- **The target:** next game's home margin (home points less away points).
- **The score:** the percentage change in squared error. Fits are leave-one-season-out (discovery).
- **Intervals:** 90%, from 2,000 resamples of season-weeks. "Clear" means the interval excludes zero.
- **The market:** the closing spread (`spread_line`), read before kickoff. Each forecast is reported two ways:
  - its gap to the market alone;
  - its gain beside the market (the market plus the forecast, against the market alone), with 19 copies shuffled within season-week. A gain beside the market counts only if it also beats every copy.

**The noise ceiling, first:**
- the market's own error;
- how much of a game's margin its own EPA margin explains (hindsight);
- split-half repeatability of the four unit ratings (odd against even games in a season);
- fitting noise (trees over 5 seeds).

**Each hunch's pass rule:**

| Bet | Held if | Failed if |
|---|---|---|
| H166 | The combination clearly beats both top-down alone and bottom-up alone on next game's margin | Either interval includes zero or sits below it |
| H167 (Claude's reading) | Top-down's forecast on bottom-up's has a slope of 0.8-1.2 across team-games, **and** adding top-down to bottom-up is a tie | Either part fails |
| H168 | On games where the two differ by 3+ points, top-down's error is clearly smaller | Bottom-up's is clearly smaller. A tie is unclear |
| H169 | In the state-space model, a per-game noise (from the game's own plays) clearly beats one noise for every game | A tie or worse |
| H170 (as worded) | At least 3 of the 4 named changes clearly move their named unit the way the CEO said, and none clearly moves it the other way. The four: a backup QB starting (offensive passing); a new head coach (his side, F380); a starting left tackle or other offensive lineman out (offensive rushing); a starting safety or cornerback out (pass defense allowed) | Fewer than 3 clear. **Pays** if the flags clearly help next game's margin beside top-down |
| H171 | The update that is large only when the expected and actual margins agree (and are large) clearly beats the plain update **and** I432's twin | Otherwise |
| I432 | Updating on the expected margin beside the score margin clearly beats the score margin alone | A tie or worse |

**The horizons:** the rest of the season (mean margin from weeks 6 and 10) and next season's wins are reported for top-down, bottom-up and both. No free history of win-total lines exists, so next season has no market benchmark. This is a report, not a hunch's test.

## The limits look (pass rules written 2026-12-02, before it runs)

> The CEO, 2026-12-02 (after the exploration): "we need to figure out where the constraints are. So maybe one of our past experts that we've already built is actually hurting the model ... I want to explore a lot of interactions ... I want to look at mixed effects. I want to look at neural networks." Then "1a": the limits look first, then park.

**1. The power check (a report).**
- At three levels, the smallest gain our test can see: next game's margin (games), a unit's EPA a play in a game (team-games), and a play's EPA (plays).
- **How:** a synthetic input with a known true size is added to a base forecast, 20 times for each size. The smallest size whose 90% interval clears zero in 80% of the runs is reported, using the same leave-one-season-out fit and season-week resampling as the exploration.

**2. The drop-one check (a test of "an upstream expert is hurting").**
- Bottom-up, 2021-2024, is fit again with each part removed in turn: the QB's value, the backup flag, the line's pass rating, its run rating, the matchup pressure, the front's pass rating and its run rating.
- **A part hurts** if removing it clearly improves bottom-up (interval above zero).
- **Each unit's own forecast,** bottom-up's parts against team-efficiency's rating on that unit's EPA a play, shows which unit bottom-up misses.

**3. The play-level model (the CEO's mixed effects).**
- **The target:** each play's EPA. Runs and passes, 2016-2024.
- **The effects:** offense and defense, each split into pass and run, plus the passer. These are ridge-shrunk effects, the same as a mixed model's random effects at a fixed variance ratio.
- **The situation:** down, distance, field zone, score and home.
- **Refits:** weekly, on the season so far plus the two seasons before it, down-weighted.
- **Compressed to the game:** each side's expected EPA from its usual pass share and plays, then the margin through one slope fit on earlier seasons.
- **The CEO's interactions are added at the play level** (2021-2024, where every rating exists):
  - the line's pass rating × the front's pass rating, on passes;
  - the line's run rating × the front's run rating, on runs;
  - the QB's value × the front's pass rating, on passes.

**4. A small neural network beside it.**
- Team, unit and passer embeddings, plus the situation, predicting play EPA (torch).
- Refit every 4 weeks. The mixed model is also scored on the same 4-week schedule, so the comparison is fair.

| Bet | Claude's odds and size (before the test) | Held if |
|---|---|---|
| I433: the matchup interactions that failed at the game level are real at the play level | 55% | At least 2 of the 3 interactions have a clear coefficient with the football sign (90% interval from resampled season-weeks). **Pays:** they add to the play model's game margin, 15%, about +0.2% (80% −0.3% to +0.6%) |
| The play-level model beats Elo on next game's margin (2016-2024) | 30%; about +0.3% (80% −1.5% to +1.5%) | Clearly (interval above zero). Beats the market: 3% |
| The network beats the mixed model on next game's margin | 20%; about −0.5% (80% −3% to +1%) | Clearly, on the same 4-week refits |
| A part hurts bottom-up (drop-one) | 35% that at least one does | Its removal clearly helps |

**Then the build is parked** (the CEO, 2026-12-02), with a written list of what would unpark it.
