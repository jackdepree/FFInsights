# Player opportunity: each player's volume and role for the coming games

> **Status:** kickoff, 2026-11-30 (the CEO: "We are going to kick off another project here right now while the build runs on its own in the other chat"). The usual way and two analogies are below, with what PCF already has. The CEO's hunches came the same day (H141-H146, below). The CEO's odds, H147 (the backcast) and the horizon (next game first) came the same day; methods, the expectation frame and pass rules are drafted below. Explored 2026-11-30 (the CEO: "Start now"; `EXPLORATION.md`, GO, with proposed verdicts). The CEO closed H141-H147 as proposed the same day ("Yes, as proposed"). The build section below is a draft for the CEO's agreement.

## Why now

- **It's the first composite (layer 2).** Ten experts each forecast one piece of a player's workload: whether he plays, his snap share, who takes an absent teammate's targets, his role, where his chances come from, the weather's tax, how his rates settle and age. Nothing yet puts them into one forecast of his volume.
- **The products need it.** Fantasy projections, start/sit and props all start from "how many targets, carries and snaps will he get".
- **The backlog points here.** 19 ideas and one hunch (H135) are homed in its build (`NIGHT_BATCHES.md`), more than any other project.

## The usual way

- **Top-down:** start from the team's game:
  - its expected plays, from the betting total and spread, plus pace;
  - its pass and run split, from the expected script;
  - each player's share of the targets and carries.

  Shares come from recent games, the depth chart and injuries.
- **Analysts' "opportunity":** targets plus carries, often weighted (a target worth about 1.5 to 2 carries in PPR). The better versions use expected fantasy points per chance (where on the field, how deep), as opportunity-quality does.
- **Injuries:** when a starter is out, his share is handed to the next man up, or spread by everyone's current share.
- **Bottom-up versions:** each player's rolling averages, then scaled so the team adds up. Professional projections (FantasyPros' consensus, ESPN, numberFire) mostly blend a top-down team model with analysts' hand adjustments for role news.

## Two analogies

- **A household budget, or retail's forecast hierarchy.** A family plans the month's total first, then splits it into rent, food and fun. Retailers forecast store totals and each item's sales, then make them agree (forecast reconciliation; I149's MinT rule).
  - **For us:** the team's plays and pass rate are the readable total (F54, F58). Players' targets and carries are its shares.
  - **The questions:** forecast the total and the shares apart, then reconcile them, or forecast each player and let the total fall out?
- **An ecological niche.** Species split a fixed resource. When one leaves, its niche is taken by whoever is closest, not by everyone equally (competitive release).
  - **For us:** the team's targets are the resource, and roles are the niches. Vacated-opportunity already found the "closest species": its pair-specific extra (F100).
  - **The open question:** does a player's niche (his role) predict how much of a vacated share he takes, beyond his current share?

## What we already have

**The experts it will read** (registry `depends_on`):
- **participation:** each player's snap share and chance of being active, next game, next 3 and rest of season.
- **availability:** games he'll play (the health chain).
- **vacated-opportunity and vacated-live:** teammates' share changes when a top player is likely out.
- **opportunity-quality:** expected points and yards per target and carry.
- **roles-archetypes:** the role table, six usage numbers per player.
- **stabilization:** pulls for small samples, in-season drift, trends.
- **aging:** next season's usage share.
- **environment:** the weather and schedule taxes on the play mix.
- **schemes-v2:** coaches' tendencies.

**Findings it builds on** (`FINDINGS.md`):
- Availability is most of a rest-of-season forecast's room (F53). A crude games-played forecast gets little.
- Target share and target depth travel with a receiver (F1). A back's carry share follows his new backfield (F2).
- Forecast opportunity in expected points, not raw yards (F39). Efficiency earns opportunity (F36).
- Usage rates drift within a season, and efficiency rates don't (F125). Usage momentum adds a little to rushing (F162).
- When a top player is likely out, teammates' shares rise by a league-wide rate plus a pair-specific extra (F100). Participation already holds the snap part (F102).
- The role table forecasts next season's usage better than position labels (F76).
- Participation misses off a bye: starters play more than it says, backups less (F163; the CEO's H135).
- Team totals are the more readable forecasts: the opening line adds 5% to a team's yards, and players' barely (F58).

**Homed here** (`NIGHT_BATCHES.md`):
- **Usage forecasts:**
  - I5, rookies improve in their first season;
  - I152, role drift;
  - I191, usage momentum;
  - I184, expected attempts from a forecaster;
  - I203, aging's share in the next-season ridge;
  - I250, the QB room's rotation.
- **The team total and its shares:**
  - I149, players add up to their team;
  - I145, distillation into the crude forecaster (a yardstick change, so it needs the CEO's yes first).
- **Who plays:**
  - I138, `active` recalibrated on listed rows;
  - I51, a probable starting QB;
  - I220, with H135: starters and backups off a bye.
- **N2's and N12's graduates:**
  - I183, the defense's faced rate;
  - I189, k by role;
  - I213, the runs baseline's trend;
  - I214, the tax's two parts;
  - I215, the tax on the passing and receiving boards (it ships only if 2022 on clears);
  - I252, I183 spot-checked again;
  - I253, dome, rest and prime time.

## The CEO's hunches

Given 2026-11-30, word for word:

> "I think it would be interesting to observe which types of opportunities repeat and which types are variable or inconsistent. Maybe under certain conditions an opportunity should be valued less because it was allocated randomly rather than designed. I think one confounder for opportunity would be the player's ability and efficiency. I player might be designed to get an opportunity on a given play, but on a random or undesigned play that player may obtain the target because they got open rather than they were the first read. I think it would be interesting to replication the participation expert idea but in the lens of mapping the chance that each skill player on the play was to get the opportunity. Then we can perform cumulative sums and variance on each play's chances for each player to get the opportunities to predict future real opportunities. Obviously to predict the chance that a player gets and opportunity we would need to observe roles, schemes, down, distance, and other charters as confounders. I think we should look at team first snap totals and then break down the team interactions (between the offense and defense of each team) to determine the total snaps for each offense. Then we can forecast the opportunity share for each player based on their forecasted snaps share and other covariates. When a starter is out I would expect that the closest player to his role (coordinates) will take his snap share but his efficiency will be a confounder to his opportunity (designed and random). Yes I would argue that some schemes are more likely to develop designed plays that spread the ball out between multiple players and that schemes will not affect random opportunity plays."

**Split into six rows** (`HUNCHES.md`, H141-H146), with the football claims apart from the methods:

| # | Kind | The bet | The CEO's odds | Claude, on the exact claim | Claude's side bets |
|---|---|---|---|---|---|
| H141 | Claim | **Designed opportunities repeat; undesigned ones are noise.** A player's designed targets and carries (the first read, designed throws, designed runs) repeat from game to game more than his undesigned ones (a later read, a checkdown, the scramble drill), so an undesigned opportunity should count for less in a forecast | 60% | 65% that designed targets repeat more, per player, than undesigned ones | 45% that counting undesigned targets for less beats plain targets on next game's targets: +0.4% of the squared error (80% −0.2% to +1.2%) |
| H142 | Claim | **Ability confounds opportunity.** On an undesigned play the target goes to whoever got open, so a player's undesigned share follows his skill more than his designed share does | 70% | 60% that undesigned share follows last season's efficiency more closely than designed share does: about 0.15 more correlation (80% 0.0 to 0.30) | 35% that efficiency then adds to next game's undesigned targets beside the role: +0.2% (80% −0.2% to +0.6%) |
| H143 | Method | **Opportunity chances, like participation's snaps.** A model gives each skill player on the field a chance of getting each play's target or carry, from his role, the scheme, down, distance and the rest. Summing the chances (and their variance) forecasts his future opportunities better than counting what he got | 30% | 45% that summed chances beat the plain counts on next game's targets and carries: +0.5% (80% −0.5% to +1.5%) | 50% that the summed variance gives better-calibrated ranges than a plain count model |
| H144 | Method | **Team first.** Forecast the game's total snaps, split them between the two offenses from the offense-defense matchup, then give each player his share from his forecast snap share and other inputs | 70% | 60% that the top-down chain beats each player's own recent counts on next game's targets and carries: +1% (80% −0.3% to +2.5%) | 30% that the game's total first, then the split, beats forecasting each offense's plays directly (the tie goes to the direct one, the simpler) |
| H145 | Claim | **The closest role takes a missing starter's snaps; efficiency decides the rest.** When a starter is out, the player nearest his role (roles' coordinates) takes his snap share, but that player's own efficiency confounds the opportunities he gets, designed and undesigned | 40% | 35% that the closest role takes the most of his snaps beyond the same position's next man up: +0.3% of next game's snap error (80% −0.3% to +1.0%) | 45% that, once in, the stand-in's undesigned targets follow his efficiency while his designed ones follow the role |
| H146 | Claim | **Schemes design the spread; they don't touch random opportunity.** Some schemes design plays that spread the ball among several players. Undesigned opportunity is spread the same way under every scheme | 70% | 35% that both halves hold | 60% that the designed spread repeats from season to season within a team (r about 0.4, 80% 0.2 to 0.6); 50% that the undesigned spread shows no difference between coaches beyond chance |

**Claude's reading (assumptions and limits, before any test):**
- **The designed / undesigned split exists in free data.** FTN charting's `read_thrown` (in `play.ftn`, 2022 on, known 14 days after a game) labels every throw: the first read, a designed throw, the second read, a checkdown, or the scramble drill.
  - On 2022-2024's targeted throws, about 65% were designed (the first read or a designed throw) and 35% undesigned (8,200 checkdowns, 6,600 second reads, 3,500 scramble drill).
  - FTN's charters infer the read from the film, so the label is a judgment, not the play call.
  - Only 2022-2024 are open (2025 is the vault), so these tests rest on three seasons. Coach moves within them are few, which makes H146's coach half thin.
- **Carries have no read label.** For runs, "undesigned" can only mean QB scrambles and broken plays. H141's run half is mostly a QB question.
- **A checkdown can be designed into a back's role.** A back's checkdowns may repeat as much as a receiver's first reads. That is H141's main way to fail.
- **Rule m for H143:** who was on the field on each play (participation) is known after the season only.
  - The play-level chance model is retrospective: it is fit on completed seasons.
  - In-season, a player's chances come from his forecast snaps and the team's forecast play mix, priced by last season's model.
  - That is a technical call, logged when the exploration runs.
- **H144 is the usual way's top-down chain,** with one extra step: the game's total first. The pace table and F58 (team totals are the more readable forecasts) already sit under it.
- **H145 sits beside two closed results:**
  - H111 failed: roles' coordinates didn't predict who took an absent player's targets.
  - F102 found that participation already holds the snap part.
  - H145 is about snaps and the stand-in's efficiency, so it is a new test, not a re-run.

### A seventh hunch: the backcast (H147)

Given 2026-11-30, word for word:

> "So I want to build a feature that is basically a model, and it can be like a linear regression or a tree model or an XGBoost or whatever, but it's a regression model that uses the current week or the most recent week or any given week, correct, right? And then it predicts the past instead of the future. So my reasoning is that maybe if we use our current knowledge and predict the past, we will get a new feature, a new variable, a new covariate that essentially explains expectation rather than what actually happened. And we can compare that with what actually happened, of course, to make another feature. So it basically be two features, because anytime, obviously, you make a new feature, you can compare it to your current features to make more interactions. But this is just a new hunch. I would give it probably a 25% chance of working, because it's obviously a method, and I'm historically not very good at predicting methods. But I think it would be interesting if we did a retroactive feature, and then that output can be compared to what we observed, and then those two new features will be essentially inputs into the forecast."

| # | Kind | The bet | The CEO's odds | Claude, on the exact claim | Claude's side bets |
|---|---|---|---|---|---|
| H147 | Method | **The backcast.** A model fit on the latest week predicts the past weeks. Its output (what the past "should" have been, given what we know now) and the gap to what actually happened are two new inputs to the forecast | 25% | 20% that the pair adds to next game's targets and carries beside the recent counts: +0.2% (80% −0.3% to +0.6%) | 40% that a player's gap (actual minus backcast) repeats from game to game, so it measures something about him |

**Claude's reading of H147:**
- **What it measures.** Fit today, the model knows the player's current role. Run back over his past games, it says what his past usage would have been in that role. The gap is how far his past usage was from his role now: role drift (I152) or luck. That makes it a cousin of usage momentum (I191, F162: small, rushing only) and of F125 (usage drifts within a season).
- **Timing is safe if it's walked.** Every input is known at forecast time, so rule c holds. But a training row at week t must use a backcast fit on weeks up to t only. One backcast fit on all weeks and reused for training rows would leak (rule e).
- **The simpler alternative:** the latest week's share minus the rolling share. If the backcast ties it, the simpler one wins (rule k).
- **An established cousin:** a smoother in a state-space model (the Kalman filter's backward pass). It re-estimates past states with today's data. That is the CEO's idea in its textbook form, and it's method 4 below.

### The CEO's answers (2026-11-30)

- **Odds:** H141 60%, H142 70%, H143 30%, H144 70%, H145 40%, H146 70%, H147 25%. No sizes yet.
- **Horizon:** "2; a": next game first, like line-play. Rest of season and next season come later.
- **The six-way split:** "3; yes, a": kept as it is.

## Methods (the CEO's methods and Claude's, one exploratory)

All on next game's targets and carries for running backs, wide receivers and tight ends, with 2025 closed (the vault).

1. **Counts by type (simple; H141, H142, H146).** Each player's targets are split by FTN's read: designed (the first read or a designed throw) and undesigned (the second read, a checkdown or the scramble drill), 2022-2024.
   - **Consistency:** game-to-game and split-half, per type, with `pcf.validation.consistency`.
   - **The forecast:** walk-forward linear models on next game's targets, with the types as separate inputs against plain targets.
   - **Efficiency:** last season's receiving value over expected (skill-over-expected), against each type's share.
   - **Spread:** a team's concentration of designed targets and of undesigned ones (the Herfindahl index, the sum of squared shares), season against season.
2. **Opportunity chances (the CEO's method, H143).** For each play from participation (2016-2024), every skill player on the field gets a chance of being the target or the ball carrier:
   - the model is a conditional logit over the players on the field, with the role's coordinates, down, distance, score, the formation and the scheme's traits as inputs;
   - a player's expected opportunities are the sum of his chances, and their variance is the sum of p(1−p);
   - it's compared with plain counts on next game's targets and carries.

   Rule m: the play-level fit is retrospective. In-season, it prices the forecast snaps.
3. **Team first (the CEO's method, H144).** The chain:
   - the game's total plays: pace, the betting total and spread;
   - split between the offenses by the matchup;
   - each offense's pass rate;
   - each player's share of his team's targets and carries, from his forecast snap share (participation) and his recent share.

   It's compared against each player's own rolling counts, and the game-total step against forecasting each offense's plays directly.
4. **The backcast and its smoother (H147, exploratory).**
   - **The CEO's backcast:** a linear model, refit each week on that week's shares and the player's role and snaps, run back over his last 8 games. Its two outputs are the backcast and actual minus backcast.
   - **Claude's exploratory cousin:** a local-level state-space model of each player's target share, fit with the Kalman filter and run back with its smoother. Its outputs are the smoothed past share and the gap to the actual share.
     - **It assumes** a share drifts as a random walk plus noise, and estimates how much is drift and how much is noise for each position.
     - **It costs** minutes, not hours.
     - **What it adds** is a principled version of "today's knowledge applied to the past", with its own uncertainty.
   - **The control:** the latest share minus the rolling share. Both methods must beat it.
5. **The missing starter (H145).** For every game where a starter is out (availability's labels), compare who takes his snaps:
   - the same position's next man up by snaps;
   - the player nearest his role coordinates;
   - everyone by current share.

   Then check whether the stand-in's designed and undesigned targets follow his role and his efficiency, respectively.

## What we expect (the frame)

**A restaurant's night.** The night's covers are the team's plays. The reservations book is the designed targets: the coach seats each guest at a table planned ahead (the role). Walk-ins are the undesigned targets: they go to whichever table is free (whoever got open).

- **Forecasting a table's guests** = the night's covers × the table's booked share, plus a smaller, noisier walk-in share that follows how fast its waiter clears tables (the player's skill).
- **How it sits with the other experts:**
  - **participation:** the tables open tonight (snaps);
  - **roles-archetypes:** the floor plan;
  - **vacated-opportunity:** who gets a closed table's bookings (F100);
  - **opportunity-quality:** what each cover spends;
  - **stabilization:** a new table's short history is pulled to the average.
- **It shouldn't redo** snaps, the vacated rate or the value per chance. It reads them.

**The few results we expect, in plain units:**
- **Designed targets repeat more than undesigned ones:** game-to-game r about 0.15 higher.
- **Team first beats each player's own counts:** about +1% of next game's target error.
- **The other methods tie the simple counts:**
  - the chance sums tie the counts;
  - the backcast ties the control, and so does the smoother.
- **The closest role adds little beyond the next man up.**
- **Total plays:** the matchup split adds little beyond each offense's own pace.

## Pass rules (written before any test)

Each gain is in percent of the simple baseline's squared error on next game's targets and carries, with team-season bootstrap intervals. "Above zero" means the interval's low end is above zero.

| # | Held if | Pays if |
|---|---|---|
| H141 | Designed targets' game-to-game r beats undesigned targets' r, with the difference's interval above zero, for wide receivers and tight ends; backs reported apart | Undesigned targets counted for less (the weight fit inside the folds) beat plain targets, interval above zero |
| H142 | Undesigned share's correlation with last season's efficiency beats designed share's, difference above zero | Efficiency beside the role adds to next game's undesigned targets, above zero |
| H143 | Summed chances beat plain counts on next game's targets and carries, above zero | The same gain, and the summed variance's ranges are no worse calibrated (80% ranges cover 75-85%) |
| H144 | The top-down chain beats players' rolling counts, above zero | The same; the game-total step held only if it beats each offense's own plays, above zero |
| H145 | Among absences, the closest-role player's snap gain beyond the next man up is above zero | It adds to next game's snaps beside participation, above zero |
| H146 | Designed concentration repeats season to season within a team (r's interval above zero), **and** undesigned concentration differs between teams no more than 19 shuffled copies | Designed concentration adds to next game's target shares, above zero |
| H147 | The backcast pair adds to next game's targets and carries beside the rolling counts and the control, above zero, and beats 19 shuffled copies | The same gain on the yardstick's receiving and rushing boards (`score_input`) |

**First, the noise ceiling:**
- what a hindsight oracle would remove;
- the split-half repeat of each target;
- the fits' own noise across seeds and row order.

**The obvious-input check:** each new input sits beside the player's recent target share, the input most likely to carry it already.

## The exploration's verdicts (closed by the CEO, 2026-11-30: "Yes, as proposed")

- **H141 held** for receivers and tight ends, not backs: designed targets repeat 0.61 game to game, undesigned 0.29. Keeping them apart adds +0.15% to +0.5% on next game's targets.
- **H142 failed:** undesigned targets don't follow efficiency.
- **H143 failed** as worded: summed chances lose 3.7% in place of the counts, and add +0.3% beside them.
- **H144 held in part:** the team-first chain counts on carries (+1.2%) and ties on targets. The game's total first failed.
- **H145 held in part:** the nearest role adds +0.6% beside the next man up, who matters about four times more. The efficiency half failed.
- **H146 failed** as worded: the designed spread is a team trait, and so is the undesigned spread.
- **H147 held, small:** the backcast is opportunities per snap in disguise. The plain ratio carries it (+0.77% receiving, +1.16% rushing beside participation), so the ratio ships (rule k).

## The build (a draft, for the CEO's agreement)

**The question:** how many targets and carries will each running back, wide receiver and tight end get in his team's next game, as a mean and a range? The answer has to be usable by every product above it.

**The terms:**
- **Opportunities per snap:** his last-8 share of the team's targets (or carries), over his last-8 snap share. Rung 1 pulls it toward his position's mean by a constant fit with `pcf.validation.stabilize`.
- **Designed and undesigned targets:** FTN's read, as in the exploration (2022 on).
- **The team's volume:** the team's targets and carries next game, from its last 8, the opponent's last 8 allowed, the spread and the total.

**Every rostered player-game gets a forecast,** made before kickoff, whether or not he then plays.
- Rows only for games he played are what leaked in the exploration's first yardstick run.
- `history_columns` lines the saved history up to the board. A row missing from the history would be filled with the median, which is the same leak.
- The forecast "given that he plays" is saved beside the unconditional one (× participation's chance he's active).

**Timing (rule m):**
- **Known live:** snap counts and the play-by-play, so opportunities per snap, the team's volume and the line all update weekly.
- **FTN's read** is known 14 days after a game. The designed and undesigned history therefore skips the latest two games, and the build checks what that lag costs.
- **The role table** (roles-archetypes) and participation's on-field lists are retrospective. They enter only from completed seasons, as priors.
- **The snap forecast** is participation-live's.

**The ladder** (rule k; the tie goes to the simpler rung, named first):
0. His last-8 counts (the exploration's baseline). On the yardstick, the crude forecast.
1. **Snaps × opportunities per snap × the team's plays:** participation-live's snap share, × his pulled opportunities per snap, × the team's own last-8 targets and carries.
2. Rung 1 with the team's volume from the line and the opponent (H144's chain). It should matter most for carries.
3. Rung 2 with designed and undesigned targets apart, for receivers and tight ends, 2022 on (H141). The undesigned weight is fit inside the folds.
4. Trees, only if rung 3 beats rung 2.

**Recency:** the exploration's smoother and recency-weighted share beat the last 8 on the own tests, but not on the yardstick, where the crude forecast already weights recent games.
- Rung 1 uses the recency weight the walk picks.
- I257 tests whether plain shrinkage toward the position mean ties the smoother.

**Targets and horizon** (the CEO, 2026-11-30: "2; a"): next game's targets, carries and opportunities. The rest of season and next season come in a second round, with the ideas listed below.

**The tests:**
- **The expert's bar:** each rung beats 19 shuffled copies (the input shuffled among players in the same week) on its own target, and adds no noise (range score).
- **Ranges:** 80% ranges cover 75-85% on the test seasons, per position. The exploration's Poisson on counts covered 81%.
- **Gains per season (W13)** are saved for every rung and input.
- **The earlier-seasons check (W14):** snap counts start in 2013, so rungs 1-2 are scored on 2013-2015 too. A reversal blocks shipping; a tie is reported.
- **Downstream:** each rung's output on the yardstick's receiving and rushing boards, next game, through `score_input` with 19 copies, beside crude and beside participation.
  - H144's chain is re-scored here: its only yardstick row in the exploration was the void one.
- **Leakage:** the stacked checks. Every input is known by its known-at rule, and FTN's two-game lag is enforced.
- **The vault (2025) stays closed.**

**Outputs:**
- per player-game: targets, carries and opportunities (mean, q10-q90), unconditional and given that he plays;
- opportunities per snap (targets and carries) with their ranges;
- the team's forecast targets and carries;
- for receivers and tight ends from 2022, the designed and undesigned forecast.

They're saved as walk-forward histories in the standard schema (rule e), keyed by player and game.

**It feeds:**
- fantasy projections and start/sit;
- td-expert (chances);
- the props products;
- vacated-live (shares when a teammate is out);
- the crude forecaster (I145, with the CEO's yes).

**The backlog in this build** (next game):
- I5 (rookies improve during their first season: the pull constant by experience);
- I138, I51, I220 with H135 (who plays: the unconditional forecast's chance);
- I183, I189, I213, I214, I215, I252 and I253 (the team's volume: rung 2's inputs);
- I257, I258 and I259 (below).

**Waiting for the second round** (rest of season and next season, the CEO's horizon call): I149, I152, I184, I191, I203 and I250. I145 needs the CEO's yes. Each keeps its home here.

## The build's odds (Claude, 2026-11-30, before any build result)

Sizes are a middle and an 80% range (W15, W19).

| # | Bet | Odds | Size |
|---|---|---|---|
| B1 | Rung 1 (snaps × opportunities per snap × team plays) beats his last-8 counts on next game's opportunities | 65% | +0.6% of the squared error (80% −0.2% to +1.5%) |
| B2 | Rung 1's opportunities per snap count on the receiving board beside participation | 80% | +0.7% (80% +0.2% to +1.4%) |
| B3 | The same on the rushing board | 80% | +1.1% (80% +0.3% to +2.2%) |
| B4 | Rung 2 (the line and the opponent) clears rung 1 on next game's carries | 60% | +0.8% (80% −0.2% to +1.8%) |
| B5 | H144's chain counts on the rushing board without the leak | 55% | +0.4% (80% −0.2% to +1.0%) |
| B6 | Rung 3 (designed and undesigned apart, with the two-game lag) clears rung 2 on receivers' and tight ends' targets | 40% | +0.15% (80% −0.15% to +0.5%) |
| B7 | The 80% ranges cover 75-85% for every position | 65% | |
| B8 | A rung reverses on 2013-2015 (W14's block) | 10% | |
