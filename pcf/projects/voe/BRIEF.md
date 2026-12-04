# Brief: VOE, value over expected (`voe`)

> The CEO's pick, 2026-11-19, in the strategy chat. This file gets the kickoff, the hunches, the exploration's changes and the agreed brief; the build happens in its own session, from this file.

**Status:** draft (2026-11-19: kickoff written; the CEO's direction and hunches H69-H74 recorded with odds; explored the same day, verdict GO: see EXPLORATION.md; the CEO chose directions (a) and (b) together, H75 recorded; second look done 2026-11-20: H75 held in part; the CEO picked (c), games missed; third look done 2026-11-20: absences measurable by position, the ratings can't be sized from them; **paused** by the CEO 2026-11-20, limitations L1-L8 listed for a later workaround brainstorm) · **Layer:** expert · **Cadence:** open (see "Open")

**The name.** The CEO, 2026-11-19: "I don't want to call it version 2, I just want to call it VOE." So the project is `voe`. The registry's two older entries, `voe-live` and `voe-retro`, stay as the two cadences VOE may come in (rule m); the brief decides which one this project builds first.

## What the CEO asked for
*Word for word, 2026-11-19.*

"Okay, well, I would like to start working on the value over expectation model. And I think we can start by working on basically like a version 2. I don't want to call it version 2, I just want to call it VOE. But we can basically start by just trying to recreate responsibly recreate what I did in the past. Kind of go along the same assumptions, the same constraints, same limitations, same advantages. Build that out, or at least explore it. Start the brief. Obviously, this is the strategy and vision. So we're just going to be looking at the brief and exploration. But I think what we could also do is we could also brainstorm the gaps that this specific model has. Like what are the constraints when we use just a simple MLP or a simple neural net to predict everything? What are the constraints when we use historical EPA for every position? What are the constraints when we use either maybe we're looking at every single possible position on the field, or we're just clumping everything into like a latent space and then predicting it? So like if we first kind of do a brief, kind of do an exploration, and then we're also like thinking about it in like a machine learning perspective and a data science perspective and a causal perspective, like how how does each thing that we decide, each tool we decide to utilize, each technique we deploy, how does that change the output? Plus, if we change that, coupled with maybe a couple other like multiple other changes, how can we make a a sister model or like a cousin model that kind of does the same thing but in a slightly different way, and hopefully captures different signal, captures like a different variable, a different feature, and has a different output, but maybe it might be interpreted in the same family, in the same genus of like idea, like trying to measure, okay, if we account for as many things as we want to account for, and then we make a prediction, and then we also maybe we even do some propensity modeling, maybe we even do some double machine learning, maybe we even do blah blah blah blah blah, like a ton of other things. If we account for all these things, we make an expectation and an estimate, and then if we measure that estimate against every single person's participation and their own outcomes, does that give us a reliable measure of player value? Does that give us like an advanced metric of plus minus? Does that give us an estimation of wins above replacement? Does that give us like this causal estimate of this person is contributing this amount? That's just how I want to start off. What do you think?"

**What the ask contains, in four parts:**
1. **Recreate the old VOE responsibly**: its assumptions, constraints, limitations and advantages, under PCF's rules.
2. **Map its gaps** from three angles (machine learning, data science, causal): what each decision does to the output, alone and in combination.
3. **Design a family of sister and cousin models** that measure the same idea differently and catch different signal.
4. **The football claim underneath:** an expectation that accounts for enough, measured against each player's own participation and outcomes, gives a reliable player value: a plus-minus, a wins above replacement, a causal "this player contributes this much".

## The usual way
*Claude, before any research.*

Most public football player value gives credit only to the players who touch the ball: a QB's EPA per dropback or completion over expected, a back's rushing yards over expected, a receiver's yards per route run. Linemen and defenders are left to film grades, which come from people charting every snap. The few attempts to cover all 22 players come from academic work, such as nflWAR (Yurko, Ventura and Horowitz, 2018), and from plus-minus borrowed from basketball and hockey. nflWAR fits expected points and win chance per play, then splits each play's EPA among the passer, the receiver, the rusher and the offensive line (through the run gap) with a mixed model, then subtracts a replacement level and converts points to wins. Plus-minus regresses each play's result on who was on the field. In football it struggles more than in basketball, because 22 players share every play and starters rarely sit, so their effects are hard to tell apart.

## Analogies
*Claude. Ways to look at it, not answers.*

1. **Regularized plus-minus in basketball (RAPM).** Ten players share every possession, so the outcome is regressed on all ten at once, and ridge shrinkage pulls everyone toward average until the data says otherwise. Two lessons came out of it.
   - Players who always share the floor can't be separated, however clever the model.
   - The best versions add a prior from box-score stats, which settles them years sooner.
   - What it suggests looking at: which of PCF's 22 slots are ever apart, such as the left tackle and the left guard or the QB and his WR1. Also how much a stats prior steadies the ratings.
2. **Gene knockouts in biology.** To learn what a gene does, you switch it off and watch what changes. Two catches have to be designed around.
   - Redundancy: switch off one gene and a backup covers for it, so a gene that matters can look useless.
   - Epistasis: a gene's effect depends on which other genes are present, so its effect can't be stated without the background.
   - Your old VOE is a knockout experiment. It switches a slot off by setting it to the average and measures the change.
   - What it suggests looking at: what the knocked-out player is replaced by (the average, his actual backup, or a replacement-level player), and whether a receiver's value depends on his QB.

## What the old VOE did
*Claude's close read of `old/code/VOE_Model_Training.ipynb` and `VOE_Model_Prod.ipynb`, 2026-11-19. `old/` is read-only; nothing there was changed.*

**The pipeline, in five steps:**

1. **The context model's leftover.** Every play's EPA, less what the old context model expected from the situation: `residual_epa`. The context model's inputs included predicted pressure, time to throw, rushing yards and yards after catch. The play's own variance encoder was computed on all the data (a leak noted in `docs/OLD_INVENTORY.md`).
2. **A rating for each player, on each play** (`plyr_epa_forecaster`).
   - **Inputs:** his last 50 snaps up to the play. These cover the average and spread of the residual EPA of plays he was on, yards, pressure and the context model's predictions, plus his career residual EPA per snap.
   - **Target:** the summed residual EPA of his next 6 snaps (the function's default is 3).
   - **Model:** XGBoost.
   - **The catch:** the play's residual EPA is the same number for all 22 players on it. So a player's rating is a running on-field plus-minus, which he shares with every teammate on those snaps.
3. **Slots.** Each player gets a depth-chart label (QB1, WR2, CB3, LT1, …; about 90 slots), ranked by his average depth. The ratings are pivoted so each play is one row with about 90 columns, 0 when a slot is empty.
4. **The VOE model.** It predicts the play's residual EPA from the slot ratings. Pass and run plays had separate models: ridge by default, with an MLP (two layers of 200) and XGBoost also tried. Some versions added the context model's predictions as inputs.
5. **The knockout.** Groups of slots are set to their average rating, and the model predicts again (`voe_y0`). Two outputs were summed per player and game:
   - **expected VOE** = the prediction with him − the prediction with his slot at average. It never uses what happened on the play. It's his rating times how much his slot matters. With ridge it is exactly the slot's coefficient × (his rating − the slot average).
   - **realized VOE** = what happened (residual EPA) − the prediction with his slot at average. Every player on the play gets nearly the whole play's leftover, so the credit adds up to about 22 times the play.

**What it found** (the notebooks' own outputs; random splits, so optimistic):
- **Week to week:** realized VOE repeats 0.24 and expected VOE 0.32. Fantasy points repeat 0.49.
- **Against the next week's fantasy points:** realized VOE −0.06 and expected VOE 0.02. In the training notebook, the summed short version had 0.32, which is mostly volume (more snaps, larger sums).
- **How much of the play the slot ratings explain:** an early random split reported 0.80 (pass) and 0.62 (run). That is far too high for ratings known before the snap, so something leaked. The later 5-fold version reported 0.03 to 0.06.
- **The top and bottom of the career list:** the top is the 2016–2018 Patriots' offense (Thuney, Cooks, Brady, Andrews, Mason) and the bottom is the Vikings' defenders (Harrison Smith, Kendricks, Barr). The list measures team on-field results, and defenders carry the offense's sign. The line that would flip it is commented out, so a negative number for a defender means good.

**Its assumptions, constraints, limitations and advantages**, as the CEO asked:

| | |
|---|---|
| **Assumptions** | <ul><li>A play's result, less the situation, belongs to the players on the field.</li><li>A player's recent on-field results say how good he is.</li><li>A depth-chart slot stands for a role.</li><li>Setting a slot to the average is a fair "without him".</li><li>A player's value is the same across plays of one kind (pass or run).</li></ul> |
| **Constraints** | <ul><li>Needs participation (who was on the field), which is post-season only (2016–2025).</li><li>Depth charts are weekly, and daily from 2025.</li><li>EPA is the only outcome.</li></ul> |
| **Limitations** | <ul><li>Teammates share one number per play, so their ratings are nearly alike (collinearity built in).</li><li>The 50-snap windows overlap, so the ratings repeat week to week partly by construction.</li><li>Defense has the wrong sign.</li><li>The knockout's "average player" puts lineups in front of the model that it never saw.</li><li>Expected VOE ignores the play's result, and realized VOE hands everyone the whole play.</li><li>Random splits everywhere, and hyperparameters chosen on the test rows.</li><li>The scale is sums per game, so it rewards volume.</li></ul> |
| **Advantages** | <ul><li>All 22 positions, linemen and defenders included, where public metrics stop at the ball.</li><li>Uses who was actually on the field.</li><li>The situation is taken out first.</li><li>Asks the right causal question ("what would this play be without him?").</li><li>Pass and run apart.</li><li>Its own note already proposes the two VOEs PCF later split into cadences: a prospective one from tendencies, and a retrospective one that splits each play's leftover by who did what (sacks, catches, blocks).</li></ul> |

## What PCF already knows
*From finished work and explorations; the exploration and build must use these.*

- **The expectation now exists as context-live** (done 2026-11-19).
  - For every play, it gives 17 expected outcomes from the situation and both sides' calls, knowing nothing about who the players are, "so later experts credit players only with the difference" (its brief). Pressure, sack, time to throw, completion, depth of target, run yards, success, first down and touchdown are among them.
  - It has no expected EPA; the old VOE's base was EPA less expected EPA. A recreation either builds expected EPA from the situation (nflverse's EPA already takes out down, distance, field position and time), or uses context-live's outcomes.
  - It's known 14 days after kickoff.
- **Players' context differs** by about 0.7 points of success rate (context-live, the CEO's H66). Some players are sent on for worse situations, so an on/off split without context blames them for it.
- **Who was on the field:**
  - True participation covers 2016–2025, after each season.
  - participation-live and participation-late give an in-season map with a chance per player per play.
  - A season plus-minus built from the in-season map correlates only 0.42 to 0.50 with the true one (participation-live#R6). An in-season VOE would be a blurred copy.
- **Plus-minus has been tried in PCF, on pass rate** (player-pace).
  - It repeats for tight ends, receivers and backs (0.42 to 0.62 week to week) and follows tight ends and receivers to new teams.
  - QB and OL plus-minus is weak (0.09 to 0.13), because starters rarely sit. The same will bite VOE.
- **Causal methods have been tried on teams** (team-efficiency, the CEO's H41 to H44). Double machine learning with game state added +0.2% to +0.4% to team ratings. Plain ridge on EPA was close behind.
- **Retro 1's pattern P4:** cleverer weighting, cleaning or methods mostly tie the simple version; they rarely hurt. A pattern, not a finding, but it sets expectations for the propensity and double machine learning cousins.
- **The old outputs exist** (`old/data/voe_weekly_data.xlsx`): a benchmark for where a new VOE agrees and differs (`docs/OLD_INVENTORY.md`).
- **The ported cleaning code exists:** `pcf.data.clean.players` (who was on each play, every listed player), `pcf.data.clean.depth_charts` (time-ordered depth), and `pcf.data.clean.slots` (slot labels and position groups).

## The gap map: each decision, and what it does to the output
*Claude, 2026-11-19, for the CEO's second question. Every row is a fork the old VOE took one way. Changing a row changes what VOE means, not only how accurate it is.*

| # | Decision | The old VOE | Alternatives | What changes in the output |
|---|---|---|---|---|
| D1 | **What "expected" accounts for** | The situation, plus predicted pressure and time to throw | <ul><li>The situation only</li><li>Plus both sides' calls (context-live)</li><li>Plus the teammates</li><li>Plus the opponent's players</li></ul> | <ul><li>Each thing taken out stops being credited. Take out the calls, and a QB isn't credited for a good call made for him.</li><li>Take out pressure, and a tackle's pass blocking and a QB's pocket skill vanish. Pressure is caused by them, so it's a mediator, and controlling for it is a bad control.</li></ul> |
| D2 | **The outcome** | EPA | <ul><li>Success</li><li>WPA (win chance added)</li><li>One context-live outcome per skill (pressure over expected, completion over expected, run yards over expected)</li></ul> | <ul><li>EPA has a long tail: one 80-yard touchdown outweighs ten good plays.</li><li>Success is steadier but blind to size.</li><li>WPA ties to wins but swings with the score.</li><li>Per-skill outcomes give a profile instead of one number.</li></ul> |
| D3 | **Who shares a play's credit** | Expected: knockout of a fitted model. Realized: everyone gets the whole leftover | <ul><li>Only the ball's touchers</li><li>A joint regression on all 22 (plus-minus)</li><li>Shapley values (the fair split of a shared payoff, every order of arrival averaged)</li><li>A split by who did what (targets, carries, tackles, pressures)</li></ul> | <ul><li>How credit adds up: to the play, to 22 times the play, or to nothing fixed.</li><li>Whether linemen and defenders can show up at all.</li><li>How noisy each player's number is.</li></ul> |
| D4 | **How a player enters the model** | A depth-chart slot (QB1, WR2, …) holding his rating | <ul><li>His identity: one column per player, as in plus-minus</li><li>His role on that play (slot, wide or in-line, box or deep)</li><li>A position group's sum</li><li>A learned embedding: a "latent space" where players are points</li></ul> | <ul><li>Slots tie value to the depth chart, which is noisy and is a list rather than a role.</li><li>Identities give a rating per player but need him apart from his teammates.</li><li>Embeddings handle any lineup and find similar players, but only distances mean anything. The axes rotate freely, and a player needs many snaps to get a stable point.</li></ul> |
| D5 | **The model class** | Ridge, an MLP, XGBoost | <ul><li>Linear and additive</li><li>Trees</li><li>An MLP</li><li>A set or graph network over the 22 players (attention)</li></ul> | <ul><li>Additive means a player adds the same with any teammates: no fit, no complements, but stable credit.</li><li>Non-linear models allow fit (a WR better with this QB). Their knockouts then depend on the background (epistasis), and setting one slot to the average creates lineups the model never saw, so the credit can swing.</li></ul> |
| D6 | **"Without him" means** | His slot at the average rating | <ul><li>His actual backup that week</li><li>A replacement-level player (the kind a team can sign off the street)</li><li>Zero</li></ul> | <ul><li>The level and sign of every number.</li><li>Against the average, half the league is negative.</li><li>Against replacement, almost every starter is positive, and that is wins above replacement by definition.</li><li>Against his backup, a star with a good backup looks smaller (redundancy).</li></ul> |
| D7 | **The player's rating going in** | Running 50-snap average of the shared on-field leftover | <ul><li>A career-to-date rating</li><li>A stats prior (his own catches, pressures, tackles over expected)</li><li>None: the model learns each player from scratch</li></ul> | <ul><li>A shared input makes teammates alike, so the model can't split them (collinearity).</li><li>Overlapping windows make it repeat week to week whether or not the skill is real.</li></ul> |
| D8 | **Sides and sign** | One model; defenders take the offense's sign | <ul><li>Offense and defense apart</li><li>One model with defense flipped</li></ul> | Defenders' numbers flip sign. The old career list is upside down for defense. |
| D9 | **The scale** | Sums per player-game | <ul><li>Per snap</li><li>Per snap shrunk toward his position (a credibility weight)</li><li>Converted to points, wins (WAR), or dollars</li></ul> | <ul><li>Sums mix skill and playing time, and the old link to fantasy points is mostly this.</li><li>A rate with shrinkage is a skill, and its uncertainty can be stated per player.</li></ul> |
| D10 | **How it's checked** | Random splits; next week's fantasy points | <ul><li>Walk-forward seasons</li><li>Consistency (split halves, season to season)</li><li>The roster-change test (do players' VOE predict a team's next season when players move?)</li><li>Agreement among cousins</li></ul> | Whether we believe any of the above. Random splits put the future in training, and fantasy points reward volume. |
| D11 | **Which participation** | True participation | <ul><li>The in-season map (participation-live, participation-late)</li><li>Both, as two editions</li></ul> | <ul><li>True participation: after the season only.</li><li>The in-season map: during the season, at about 0.45 of the true plus-minus's agreement.</li><li>This decides the cadence (rule m).</li></ul> |

**Seen from each of the CEO's three angles:**

- **Machine learning: what can be learned from the rows.**
  - **The size of the problem:** about 1,700 players a season against about 33,000 scrimmage plays, so every player-level number needs shrinkage. The shrinkage is the prior, chosen or not.
  - **Identifiability:** if two players are always on the field together, no model can split them. D3, D4 and D5 only decide how the split is guessed.
  - **An MLP on everything:**
    - It fits interactions, but its credit is unstable: retrain with a new seed and the knockouts move.
    - Its fit can't be told apart from leakage on random splits. The old 0.80 is the warning.
  - **A latent space:** it compresses 22 players into a few numbers per player.
    - It's good for "who is like whom" and for lineups it has never seen.
    - It's poor for "how much is he worth", because the axes have no units until something pins them.
    - It's a cousin, not a replacement.
- **Data science: what the number means and how sure we are.**
  - **Units:** points per snap, per game or per season.
  - **The baseline:** average or replacement.
  - **Volume:** kept apart from skill.
  - **Uncertainty per player:** a range, not a point.
  - **Selection inside the folds,** never a grid picked on the test rows.
  - **The tail:** EPA's long tail means a handful of plays decide a season's VOE, so the exploration reports how much one play moves it.
  - **Historical EPA for every position:** EPA measures the ball's result. A cornerback's EPA is mostly the plays thrown away from him, and a guard's is the team's. It works for positions that touch the ball, and for the rest only through plus-minus.
- **Causal: is it "this player contributes this much"?**
  - **The question is a potential outcome:** the play with him, against the same play with someone else. Football never shows both, so every method is a way of guessing the missing one.
  - **The threats:**
    - **Confounding by selection:** coaches choose when he plays (H66). His snap counts follow game script, and his teammates come in packages.
    - **Overlap:** QBs and linemen rarely sit, so there are almost no "without him" plays (player-pace: QB and OL plus-minus weak).
    - **Interference:** a receiver's effect depends on his QB, so "his effect" exists only given a background. This is the knockout's epistasis.
    - **Bad controls:** see D1.
  - **The tools the CEO named, and what each needs:**
    - **A propensity model:** the chance he's on the field given the situation. participation-live already estimates a chance per player per play, which is close to a propensity score.
    - **Double machine learning:** take the situation out of both his presence and the play's result, then relate what's left. It needs overlap.
    - **Natural experiments:** in-game injuries and the backups who replace them, for an unplanned "without him".

## A family of models: sisters and cousins
*Claude's sketches for the CEO's third question. Methods, not hunches: the CEO picks which to chase. Each one changes several decisions above at once, so it should catch different signal and still read as "value over expected".*

| Model | Decisions it changes | What it should catch that the others miss | What it assumes | Cost |
|---|---|---|---|---|
| **The recreation** (the CEO's first ask) | Keeps the design. Fixes D8's sign, D10's splits, D9's per-snap scale and the leak in step 1 | The old idea, honestly scored: the reference every cousin is read against | The old assumptions above | Small: the cleaning is ported |
| **Plus-minus on the leftover** (RAPM) | <ul><li>D3: a joint regression</li><li>D4: identity</li><li>D7: a stats prior</li></ul> | A per-player value with honest uncertainty that splits teammates as far as the data allows | Additive effects, and enough plays apart | Small |
| **Who did what** (the old note's retrospective VOE) | <ul><li>D3: splits each play's leftover by involvement (target, carry, pressure, tackle, pass broken up)</li></ul> | Credit tied to visible actions. Linemen through pressures and sacks allowed, defenders through tackles and passes broken up | The box score marks the right players | Medium |
| **Knockout with the real backup** | <ul><li>D6: his actual backup, or replacement level</li><li>D9: converted to wins</li></ul> | Wins above replacement in the strict sense. The value of a star depends on how deep his team is | The backup's rating is known, and the model can score a lineup with him in it | Medium |
| **A latent-space VOE** (embeddings, or attention over the 22) | <ul><li>D4: embeddings</li><li>D5: a set network</li></ul> | Fit and complements: which receiver is worth more with which QB, and which players are alike | Enough snaps per player; distances mean something | Large; the exploratory one |
| **Skill VOE** (one per context-live outcome) | <ul><li>D2: per-skill outcomes such as pressure over expected (OL, DL), completion over expected (QB, WR), run yards over expected (RB, OL)</li></ul> | A profile per player instead of one number; feeds roles and archetypes | Each skill's outcome is his to own | Medium; context-live has the expectations |
| **Natural-experiment VOE** | <ul><li>D3 and D6: only plays around unplanned changes (in-game injuries)</li></ul> | The cleanest "without him", for the few players who get one | Injuries are as good as random within a game | Small to check, few players |

**A way to compare them, from outside the usual toolbox: the multiverse** (specification-curve analysis, from psychology's response to results that hinge on the analyst's choices). It answers the CEO's "how does each decision change the output, and in combination?" directly.
- **How it works:** run every combination of a few decisions (D1, D2, D3, D6, D9 at two or three settings each) on the same seasons, and report for each decision:
  - how far it moves players' ranks;
  - how far it moves the consistency (does the value repeat?);
  - how far it moves the roster-change test (does it predict a team's next season?).
- **What it assumes:** the decisions can be varied independently.
- **What it costs:** compute, plus the discipline to read it as a map, not a contest. Picking the best cell after the fact is the forking-paths trap it exists to expose.

## What "reliable player value" would have to pass
*Claude's draft tests for the CEO's fourth question; the CEO decides which one is the no-noise target.*

1. **It repeats:** split halves and season to season, per position, measured with `pcf.validation.consistency`. A number that doesn't repeat is noise, however causal its method.
2. **It travels:** when players change teams, the sum of each team's players' VOE predicts its next-season EPA per play beyond last season's team rating. This is the plus-minus world's gold standard, and it is where a real player value and a team effect split apart.
3. **It agrees with its cousins** (convergent validity) where they should agree, and differs where they measure different things.
4. **It passes the football sanity check:**
   - Known great players rank high.
   - Defense has the right sign.
   - Positions sit in a believable order.
   - A team's VOE adds up to roughly its own result over expected.
5. **Against the old outputs:** where it agrees and differs with `voe_weekly_data.xlsx`, and why.

## The CEO's direction
*Word for word, 2026-11-19, after the kickoff.*

"Okay, well, I would personally like to hold off on the retro analysis number 2. I know you just said it's due. I know we should do it, but I want to do VOE and maybe one other cousin, or maybe even some explorations first, because I think this is the first really important model. And so I want to get it done. And then after we get this model and maybe one other cousin, maybe two other cousins, then we can go look back, do retroactive analysis, look at our ideas, look at our hunches, and try and apply those to make more predictions and work on another cousin, or maybe two or three cousins, so that we have like some base value measurements, some causal estimates, and some really cool models. And then we do a retro analysis, and then we work on some more and see if we can get these new ones better. Because I think what we're going to learn by making this VOE model and maybe a war model and maybe a plus minus model, but what we learn by making these is going to be really important. So let's start. Well, I shouldn't say what. Let's start. I think the cousin models that you talked about are all really good. I think all 7 are great. I think we can explore all of them. Because if it turns out that there's nothing there, then we simply just don't do it. I don't think it hurts at all with exploring them. I think you could rank them by how much you think they will help, or how much you think we will learn from trying it, and then we can prioritize the highly ranked ones first. I think the plus and minus shrinkage is really good because it's pretty simple, and I think it would be pretty strong, and it would be pretty fast to do. I think doing like a natural wins above replacement, like you said, like comparing a player with another player. Not even, it doesn't have to be their backup. It could just be just someone else who is taking their position on that field on a certain play. I think that would be a really good natural, like almost a natural experiment that can create a model, an expert. Um, I think a latent space model of 22 players would be super interesting. I think we could create a really powerful latent space that we can apply to a bunch of different downfield models and can really help with machine learning because, of course, computers, machine learning algorithms suffer from the curse of high dimensionality. Um, I think uh, plays or like a natural experiment looking at outcomes within a game when there's an injury within the game. I think that's also super interesting to see if there is any change. We can attribute those changes. And then what we can do with these natural experiments is we can, because really what a natural experiment is we're just measuring the data in a very robust way. And so once we have that measurement, what we can do, I think would be interesting is we can take that robust measurement and then we can start bootstrapping it or trying to predict it on to other situations. So we can say like, hey, we found that we're fairly certain that this measurement is true because we saw the differences in difference, you know, or the difference in differences, or however you say it, the DID, or we did this double machine learning and we're pretty confident about this measurement, but it doesn't apply to everything, and we don't have examples of it everywhere. So what we're going to do is we're going to take all the confounders and we're going to regress those confounders on the outcome, on the measurement, on that feature that we just discovered, and then we're going to apply that to everything, and then we have now a new estimate, which is really cool, a new feature, a new really strong causal output, or maybe not causal, but a really strong, above expectation. I don't know what the best way to say that because it's not technically causal, but it is like it's almost like causal because we're measuring something and we're taking confounders and we're measuring the two expectations against each other. We're trying to find the difference between them. So I think all of those 7 are really good. I think what we can do right now is let's do the VOE. Let's try and recreate it. See how it goes. Let's do the exploration. And then let's also do some of the natural experiments. Let's see if we can use up differences and differences, or a propensity model, or causal inference. Obviously, those are all causal inference. I don't know why I'm saying that, but I meant to say double machine learning. I think these are some really strong techniques that we can use with, because we have so many samples. I know we don't have every single example. And I know that it is good to convert everything to a latent space because we can compare more things together, hopefully. And that's why I kind of wanted to also to build all of those other models like schemes, context, participation, like all those models are almost, they're not exactly latent space, but they're almost like it. We can use those as confounders to say, hey, this play was actually pretty similar to this play over here. They might not look similar in some ways or from one perspective, but from the second perspective, they actually look very similar. So I would like to push out retro number 2. We can do that later after we learn a lot from VOE and some experiments. So let's kick off the brief for value over replacement, please."

**What it settles:**
1. **Retro 2 waits** until VOE and one or two cousins are done (RETRO.md, "Next retro").
2. **All seven cousins get explored,** ranked by how much each should help or teach, highest first (below).
3. **This exploration:** the recreation, plus the natural experiments (in-game injuries, a player against whoever else takes his spot), plus plus-minus with shrinkage, which the CEO rates simple, strong and fast.
4. "Value over replacement" in the last line is read as this project, VOE; wins above replacement is one of its cousins.

## The cousins, ranked
*Claude, 2026-11-19, as the CEO asked: by how much each should help or teach, against its cost.*

| Rank | Model | Why here |
|---|---|---|
| 1 | **Plus-minus with shrinkage** | Cheap, standard, and the bar every other cousin has to clear. It also shows directly which players can be split from their teammates at all |
| 2 | **The recreation** | The CEO's first ask and the reference. It mostly teaches what the old design measured |
| 3 | **A player against whoever else takes his spot** (the CEO's natural wins above replacement) | Cheap, and the most direct view of the overlap problem: where there are plays without him, and where there aren't |
| 4 | **In-game injuries** | The cleanest "without him", for a few hundred players. It tells us whether the plus-minus numbers are believable, and it is the base for H73's extension |
| 5 | **Who did what** | Brings linemen and defenders in through visible actions (pressures, sacks, tackles, passes broken up) |
| 6 | **Skill VOE** (per context-live outcome) | Likely the steadiest numbers, but context-live's walk-forward history covers only 2023-2025, so season-to-season tests are thin until earlier seasons are scored |
| 7 | **Knockout with a replacement player, in wins** | Builds on ranks 1, 3 and 4: it needs a value per player and a replacement level first |
| 8 | **The latent space of the 22** | The largest and most exploratory. Best done once ranks 1 to 5 show what a player's value looks like, so the space can be checked against it |

## CEO hunches
*The CEO's words, 2026-11-19. Confidences given by the CEO the same day, before any run (multiple choice: low about 60%, medium about 75%, high about 90%); no sizes given. Claude's expectations written before the first run.*

| # | Hunch (the CEO's words) | The claim tested | CEO's confidence | Claude expects | How the exploration tests it |
|---|---|---|---|---|---|
| H69 | "I think the plus and minus shrinkage is really good because it's pretty simple, and I think it would be pretty strong, and it would be pretty fast to do." | A plus-minus with shrinkage gives a player value that repeats season to season and is strong | medium (75%) | 60% that it repeats at 0.2 or more, season to season, averaged over position groups: QBs highest (0.4 to 0.6), linemen and defenders lowest (0.05 to 0.2). 40% that it predicts a team's next season, when players move, beyond last season's team rating, by more than 1% of the error | Ridge on each play's EPA over expected (all 22 players, defense signed), a season at a time; split halves within a season, season to season; the roster-change test |
| H70 | "I think doing like a natural wins above replacement, like you said, like comparing a player with another player. Not even, it doesn't have to be their backup. It could just be just someone else who is taking their position on that field on a certain play. I think that would be a really good natural, like almost a natural experiment that can create a model, an expert." | Comparing a player with whoever else plays his spot, inside the same team-game, gives a real player value | low (60%) | 45% that it repeats at 0.15 or more season to season for at least two position groups (rotating spots: RB, DL, LB, WR3). Near 0 for QBs and linemen, who almost never share their spot. 30% that it agrees with plus-minus at 0.5 or more | On minus off, at his position group, inside each team-game, plays weighted; split halves, season to season, agreement with H69 |
| H71 | "I think a latent space model of 22 players would be super interesting. I think we could create a really powerful latent space that we can apply to a bunch of different downfield models and can really help with machine learning because, of course, computers, machine learning algorithms suffer from the curse of high dimensionality." | A latent space of the 22 players helps downstream models | not asked yet | Not tested in this exploration (rank 8) | Later: an embedding against raw inputs, on a downstream target |
| H72 | "plays or like a natural experiment looking at outcomes within a game when there's an injury within the game. I think that's also super interesting to see if there is any change. We can attribute those changes." | When a player leaves a game injured, his team's results over expected change measurably, and the change can be credited to him | high (90%) | 85% that a QB leaving shows a clear drop (0.1 to 0.2 EPA a play). 35% that any other position group's change clears zero. 30% that the size of the change follows the player's earlier value | Plays after an injury note against the same team's plays before it in that game, against non-injury games at the same point (difference in differences); by position group; then against the player's earlier plus-minus |
| H73 | "once we have that measurement ... we're going to take all the confounders and we're going to regress those confounders on the outcome, on the measurement, on that feature that we just discovered, and then we're going to apply that to everything, and then we have now a new estimate" | A measurement trusted from a natural experiment or double machine learning can be extended to every player by modelling it from what is known about him | low (60%) | 20% in this first look: few injury events per player, and each one is noisy, so a model of them should barely beat their average on held-out events | The injury changes as labels, modelled from what was known before the event (position, earlier plus-minus, snaps, the backup's earlier value); held-out seasons |
| H74 | "all those models are almost, they're not exactly latent space, but they're almost like it. We can use those as confounders to say, hey, this play was actually pretty similar to this play over here." | PCF's other experts (schemes, context, participation) work as confounders that find similar plays | not asked yet | Not tested in this exploration | Later, with context-live's plays like this one |

**Claude's expectations for the CEO's ask (not hunches):**
- **The noise ceiling:** a team's EPA per play over expected repeats about 0.4 to 0.5 between the halves of a season for offense and 0.2 to 0.3 for defense. Single players' numbers repeat far less.
- **The recreation, fixed:**
  - Its expected VOE repeats week to week by construction (overlapping windows).
  - Season to season it is mostly the team: 70% that it repeats less than plus-minus once teammates are taken out.
  - 70% that plus-minus beats it on the roster-change test.

## What the exploration found
*2026-11-19; details, numbers and the case against in [EXPLORATION.md](EXPLORATION.md).*

- **Most of any on-field value is the team.** A player's number repeats 0.27 season to season if he stays and 0.03 if he moves. Plus-minus pulls out a little more of the player: 0.07 for movers, and OL and WR about 0.11.
- **Quarterbacks are the exception.** Their values carry a team's next offense (+13.9%). A whole game without the main QB costs 0.070 EPA a play.
- **The old design repeats mostly by construction.** Its slot model explains 0.0–0.2% of a held-out play. The old notebook's 0.80 was a leak or a bug.
- **Hunches:**
  - H69 held in part.
  - H70 failed.
  - H72 failed within a game, though the whole-game version finds the QB.
  - H73 failed in this first look.
- **New ideas** (Claude's, with odds):
  - I73: whole games missed as the natural experiment.
  - I74: plus-minus with a prior from the player's own stats.

## Open after the exploration
*For the CEO, simple to detailed. Taste calls: the CEO's instinct first, Claude's view after.*

1. **Which direction should VOE take from here?**
   - **Why it matters:** the first look shows the problem is separating a player from his team, not the choice of model. The next step should give each player information his teammates don't share.
   - **Options:**
     - **(a) Plus-minus with a prior from his own stats (I74).** The standard fix, cheap, all 22 positions.
     - **(b) Skill VOE.** Value over expected on the context expert's per-skill outcomes (pressure, completion, run yards), where a player's own actions are measured. It needs expected values for 2016–2022, which context-live hasn't scored yet.
     - **(c) Whole games missed (I73)** as the natural experiment, then your H73 extension from it.
     - **(d) QBs first:** a QB VOE now, since that's where the signal is clearest; the rest later.
     - These can be combined.
2. **Cadence: after the season, during it, or both.**
   - **Why it matters:** this exploration used true participation, which arrives after the Super Bowl (2016–2025). In-season VOE would read the in-season map, which agrees with true plus-minus only about 0.45.
   - **Options:**
     - **After the season (`voe-retro`):** the cleanest, a player-value stat and a prior for next season.
     - **In season (`voe-live`):** weekly, blurrier.
     - **Both:** the same design run on two maps.
3. **The no-noise target.** The draft is the roster-change test (a team's next season, players weighted by who actually plays), read on movers.
4. **Odds for H71 (the latent space) and H74 (other experts as confounders)** before their cousins are explored.

## The CEO's direction after the exploration
*Word for word, 2026-11-19 ("vow" is the voice transcription of VOE).*

"Ok let's overlap directions a and b. I give it a 90% confidence if we incorporate the plus minus sum into the vow model. Can you also fit a small mlp onto the data to compare against the lasso?"

Before that, the CEO asked: "What if we experimented with different ratings for each player on the field?"

**What it settles:**
1. **Directions (a) and (b) together.** Each player gets ratings from information his teammates don't share, and the old design's slot model and knockout run on top of them. Questions 2–4 above (cadence, the no-noise target, odds for H71 and H74) stay open.
2. **H75** (HUNCHES.md) is the CEO's bet: the VOE model holds once the plus-minus sum is inside it. 90% confidence; no size given.
3. **A small MLP** is fit beside the lasso on the same inputs, so the ladder's linear rung and a nonlinear rung are compared directly.

**Claude's technical calls for this second look** (the CEO can veto any of them):
- **Direction (b) is approximated with free over-expected stats.** Skill VOE proper needs context-live's expected outcomes for 2016–2022, and they aren't scored yet. In their place:
  - NGS: completion over expected, run yards over expected, separation, YAC over expected.
  - PFR: pressures, drops, targets allowed, missed tackles.
  - nflverse player stats: EPA a dropback, a carry or a target; sacks, hits, tackles for loss, passes defended.
- **"The plus-minus sum" is read two ways, and both are run:**
  - each slot carries the player's plus-minus rating;
  - the play's offense-minus-defense sum of ratings is also an input to the same model.
- **Ratings:**
  - **The plus-minus rating (a):** each season's plus-minus starts from a prior, which is what his own stats and last season's plus-minus say about this season. It is fit only on pairs of earlier seasons.
  - **The own-stats rating (b):** his season's stats mapped to next season's plain plus-minus, fit per position group only on earlier pairs of seasons. It contains no on-field team outcome.
  - New players get their group's learned new-player rating instead of 0.
- **Walk-forward throughout:**
  - The play model for season T is fit on 2018 to T−1, with each play's ratings taken from the end of the season before it.
  - Held-out plays are scored 2019–2024, and the roster-change test 2020–2024. The roster-change test needs an earlier season to fit on.
  - The recreation and plain plus-minus are rescored on the same seasons.

**How H75 is judged** (written before the run):
- **Real?** In games the main QB missed whole, the knockout's predicted change in the offense has a 90% interval below 0, and is at least a third of the actual change measured on the same games.
- **Pays?** On the roster-change test for offense, the VOE lasso's gain has a 90% interval above 0, and its estimate beats the recreation's on the same seasons.
- **Held** if both pass, **held in part** if one does, **failed** if neither.
- **Also reported:** whether the slot model adds anything over the plain sum of ratings, on held-out plays and on the roster-change test.

**Claude's expectations for the second look** (before the run):
- **H75:** 65% that it holds on both counts. Real 50% (shrunk values undersize the QB, F2). Pays 85%, at about +7% on offense (+4 to +10).
- **The slot model against the plain sum:** 30% that the slots add 1 point or more on the roster-change test.
- **Own stats:**
  - 45% that they add 1 point or more over plus-minus alone on offense.
  - 25% that any version helps defense, with its interval above 0.
  - 55% that the own-stats rating repeats 0.2 or more season to season for players who moved. It is built from separate seasons' stats, so its repeat isn't by construction.
- **The MLP against the lasso, on held-out plays:**
  - 80% that the MLP is no better than the lasso by more than 0.05 points of a play's explained share.
  - 60% that it is worse.
  - 60% that the spread across three MLP seeds is larger than the gap between the MLP and the lasso.
- **The ceiling:** 90% that the best model explains 0.3% of a held-out play or less (an oracle that knew each team's true quality explains about 0.4%).

## What the second look found
*2026-11-20; details, numbers and the case against in [EXPLORATION.md](EXPLORATION.md), "Second look" (F12–F18).*

- **H75 held in part:**
  - **Pays:** by its rule, +7.8% on a team's next offense.
  - **Real: no.** The knockout predicts a ninth of the drop when the main QB misses a game.
- **The plus-minus sum carries the VOE model.** Without it the design adds nothing. With it, the slots add nothing over the plain sum (F12, F13).
- **Nothing beats the first look's plain plus-minus sum on offense** (+7.2% on the same seasons).
- **A count of new players explains much of every rating's gain** (+4.6% offense, +6.6% defense on its own), because the test uses who actually played (F14).
- **The own-stats rating is a steady trait** (0.42 season to season), but it doesn't follow a player to a new team (F16). Starting plus-minus from it changes little (F17).
- **The small MLP:**
  - The first fit failed from a scaling mistake: rare slots blew up after standardizing.
  - The fair refit barely leaves "predict the average", and it does worse than a linear fit on the same inputs (F18).

## Open after the second look
*For the CEO, simple to detailed. Taste calls: the CEO's instinct first, Claude's view after.*

1. **Which way next?**
   - **Why it matters:** the ratings can rank players but not size them. What travels is mostly quarterbacks plus "who had to play".
   - **Options:**
     - **(c) Games missed (I73):** size every rating against real absences, at every position.
     - **(d) QBs first:** a QB VOE now.
     - **Skill VOE proper:** context-live scores 2016–2022 first, which is a build of its own.
     - **Call VOE's first version done:** the first look's plus-minus sum, plus the new-player share as a team feature (I75). Then move to the next cousin.
2. **The no-noise target.** Draft: the roster-change test with the new-player share in the baseline, so a rating gets no credit for counting rookies and backups.
3. **Still open from before:** cadence (question 2 above), and the odds for H71 and H74.

## The CEO's direction after the second look
*Word for word, 2026-11-20.*

"C, use missed games to size ratings"

**What it settles:** the third look is direction (c), Claude's idea I73. Games a regular missed are the natural experiment. They're used to measure what each position's absence costs, and then to size the ratings, which rank players but are shrunk too far to size them (F15). Questions 2 and 3 above stay open.

**Claude's technical calls for the third look** (the CEO can veto any of them):
- **A regular:** a player who was on the field for at least half his side's plays in his typical game for that team that season (the median of his games), in 4 or more games.
- **How much of a game he missed:** 1 minus his share of the side's plays in that game over his typical share, from 0 to 1. Leaving a game hurt counts as a partial absence.
- **The games counted:**
  - Only games between his first game for the team that season and its last game.
  - Games after his last appearance count only if he didn't play for another team later that season, so trades and releases are left out.
  - The final week of each regular season is dropped, because teams rest starters.
- **The outcome:** a team-game's EPA over expected a play for that side, less its opponent's season rate for the other side (leaving out this game).
- **The design:**
  - Each team-season is compared only with itself (a fixed effect).
  - All of a game's absences go in at once, so two players out together aren't double counted.
  - Plays-weighted.
  - Intervals come from resampling team-seasons.
- **The checks:**
  - **The null:** absences shuffled across the games of the same team-season.
  - **The placebo:** absences of non-regulars.
- **Sizing:** a team-game's change is modelled as a factor k, times the missing share, times his usual play share, times his rating less his replacement's. The replacement is the group-mates whose plays rose in that game, weighted by how much they rose. k is fit per rating, for QBs and for everyone else.
  - **k = 1** means the rating is already the right size. **k = 9** means the rating is a ninth of the real size.
- **The extension test (H73's idea, the CEO's):**
  - k is fit on 2018–2021 and scored on 2022–2024.
  - Each team-game's within-season error is predicted three ways: from each group's average absence cost; from sized ratings; and from both.
  - 2016–2017 count for the group averages only, because the ratings start in 2018.

**How the third look is judged** (written before the run):
- **Absence costs:** a group counts as measurable if its cost per full absence has a 90% interval below 0, and the shuffled null sits near 0.
- **Sizing works** if the sized ratings remove error from held-out team-games: more than predicting no change, and more than each group's average cost.

**Claude's expectations for the third look** (before the run):
- **Absence costs:**
  - 95% that QBs show a clear drop, at 0.05 to 0.09 EPA a play per full game missed.
  - 70% (I73's odds) that at least one other group is clear of 0. Most likely OL or edge rushers (DL), at 0.005 to 0.02 each.
  - 40% that two or more other groups are.
- **k:**
  - 85% that k for QBs is above 3 for every rating, which is what "shrunk too far" means.
  - 50% that the own-stats rating (b) needs a smaller k than plus-minus (a).
- **The extension, held out:**
  - 60% that sized ratings remove error over predicting no change.
  - 35% (I73's odds) that they beat each group's average cost.
  - 25% that adding them to the group averages helps by more than their intervals.

## What the third look found
*2026-11-20; details, numbers and the case against in [EXPLORATION.md](EXPLORATION.md), "Third look" (F19–F24).*

- **Absences are measurable by position** (each team-season's main starters, whole games missed). Cost per full game, in EPA over expected a play:
  - QB −0.049.
  - WR −0.014; OL −0.013 per lineman.
  - LB −0.021; DB −0.016; DL −0.011.
  - RB and TE unclear.
- **These positional averages predict held-out games** (+0.76% of the error inside a season, about a sixth of the room there is).
- **The ratings can't be sized from absences.**
  - Plus-minus doesn't tell which absences hurt more.
  - The own-stats rating does, but for QBs only.
  - Sized ratings never beat the positional averages, and sizing makes the roster-change test worse.
- **The pre-registered definition had two flaws, so two labelled checks were added** (F21):
  - Partial games pick up game script.
  - A midseason replacement counted as a regular cancels the starter's absences.
- **I73 held in part:** QBs and five other groups clear 0, but the player-level version failed.

## Open after the third look
*For the CEO, simple to detailed. Taste calls: the CEO's instinct first, Claude's view after.*

1. **What should VOE's first version be?**
   - **Why it matters:** three looks agree. Value can be measured by position, and for QBs by player. For everyone else, a player's number is mostly his team's.
   - **Options:**
     - **Positional value plus a QB value:** each position's measured replacement cost, with QBs sized by the own-stats rating. The ratings rank players within a position. This goes into a brief and a build.
     - **Skill VOE first:** context-live scores 2016–2022, then per-skill value (pressure, completion, run yards), where a player's own actions are measured.
     - **Pause VOE and explore the next cousin:** who did what, or the latent space (H71).
2. **The no-noise target:** the roster-change test with the new-player share in the baseline (question 2 after the second look).
3. **Still open:** cadence, and odds for H71 and H74.

## The CEO's decision: pause VOE
*Word for word, 2026-11-20.*

"i think we can pause voe right now. It kind of seems like the VoE that I envisioned is just isn't picking up any signal because EPA is too noisy per play, I guess. I just assumed that if you know, basically if you just took the average EPA of an offense and the average EPA of a defense, that you would be able to at least predict more variance. You'd explain more variance from play to play, but I guess that's not true. I think one way we could get around this in the future is to make it to where, like, okay, because play by play is really tough. What if we group all plays based on um, how like similar the players are within each play? So like, maybe there's first down and second down on the first drive of the game. Every single player is the same for both of those plays, for first down and second down. And then, like, well, now we can average those plays. We can just sum up the points added, and we can divide it by two because there's two plays, and now we have hopefully a more stable baseline to work with, or more stable like granularity or to work with. So I think we can do that in the future. Right now, it kind of seems like we should just pause VoE right now unless we can figure out a better way to get around these flaws. I think if we do pause it, we need to like briefly list the limitations, and later we can brainstorm like, okay, here's limitation number one. What's something we can try to get around it, or here's limitation number two. What's something we can try to work as a workaround? Here's the limitation number three. What's something we can try as a workaround? And then hopefully we can get to a spot where VoE is actually finding signal and producing something stable between seasons and between teams. Um, so that being said, what are your thoughts? What are your questions for me? Always, please ask me questions. Always, always, always ask me questions. And then, should should we start one of the other cousins? I don't know how you want to call them. Because it's like a value model or a causal model. So I'm curious if there's opportunity that you see that we can add propensity models or difference in differences, which we kind of have already done because we were doing like the plus minus. That's kind of differences and differences. But I'm hoping that you can see some opportunity for some more causal inference that we can utilize in these models to make like an expert that is really trying to pick apart value between players. So what are your thoughts?"

**What it settles:**
- VOE is paused: `parked` in the registry, with the limitations below.
- The CEO's grouping idea is H76. A quick check ran the same day, below.
- The workarounds get brainstormed later, one limitation at a time: the CEO's hunches first, then Claude's options.

**The quick check of H76** ([`explore/stints.py`](explore/stints.py), [`stints.txt`](explore/stints.txt); 2017):
- **The groups are tiny:** lineups change almost every play.
  - Consecutive plays with the same 22 average 1.19 plays a group. 28% of plays share a group of 2 or more, and 1% a group of 5 or more.
  - Same 22 anywhere in the season: 1.36 plays a group, 7% of plays in groups of 5+.
- **Plus-minus fit on group averages gives the same player values as on plays** (they agree 1.000000). Weighting each group by its plays makes the two fits the same calculation.
- **The share explained rises a little** (0.080% a play, 0.089% a consecutive group, 0.106% a same-22 group), but only because a group's average carries less luck. The players' part is the same 0.037 spread either way.
- **The reading:** grouping makes each row steadier, but it doesn't add information about the players. What adds information is more plays per player, more variety in who plays with whom, or an outcome with less luck in it.

## Why VOE is paused: its limitations
*Claude, 2026-11-20, from the three looks. Each one gets a workaround brainstorm later.*

| # | Limitation | The evidence | Workaround (to brainstorm) |
|---|---|---|---|
| L1 | **One play is almost all luck.** Knowing every team's true quality would explain about 0.4% of a play. A whole game is still 96% luck | Leftover sd 1.38 a play; plus-minus explains +0.08% (F2), the best model 0.16% (F12); a game 0.179 against luck's 0.175 (F19) | |
| L2 | **Teammates move together.** Starters share almost every snap, so their credit can't be split; most of any value is the team | Repeats 0.27 if he stays, 0.03 to 0.08 if he moves (F1, F16, F17); QBs and linemen are almost never off while their group plays (F9) | |
| L3 | **The shrinkage flattens players.** The amount chosen for predicting plays leaves values about a ninth of their real size at QB, and sizing them back from absences failed | QB knockout −0.008 against −0.067 actual (F15); starter-to-replacement gaps 0.001 against 0.05 (F22) | |
| L4 | **One outcome shared by all 22.** EPA over the situation can't tell the guard from the receiver on a play | Every method so far; per-skill outcomes (context-live) exist only for 2023–2025 | |
| L5 | **Defense is half as measurable** | Team defense halves 0.29 against offense 0.57; no method helps defense beyond the new-player share (F4, F14) | |
| L6 | **Testing used who actually played.** The roster-change test knows the season's lineups, so counting new players scores almost as well as any rating | The new-player share alone +4.6% offense, +6.6% defense (F14) | |
| L7 | **Natural experiments are rare and tangled.** In-game injuries follow bad stretches. Whole-game absences mix injuries, benchings, rest and releases, and depend on how an absence is defined | F10, F11, F21 | |
| L8 | **No free per-player numbers for linemen,** and the free stats for others are noisy or lean on teammates | NGS and PFR stats; OL has none (F16) | |

---

# The reopened brief (2026-12-03): VOE as credited jobs plus the unit

The CEO reopened VOE on 2026-12-03 ("lets reopen the voe model expert ... what is the philosophy required to progress voe?"), asked for a dossier before any tests ([`DOSSIER.md`](DOSSIER.md)), then for the three outcomes cheapest first, and for this brief ("Can you please write the brief for voe?"). The sixth look's results are in [`EXPLORATION.md`](EXPLORATION.md), "Sixth look". **Status: agreed** (the CEO, 2026-12-04: "yes, the brief is ready"). The CEO starts the build chat when ready.

## The usual way

WAR in football credits value to the players involved in a play (nflWAR: passer, target, rusher), or judges each player's own job (PFF's film grades), then shrinks small samples and sets replacement level by position. Basketball and hockey use plus-minus over everyone on the floor, made usable by ridge shrinkage, box-score priors and several seasons. Nobody makes plus-minus work for all 22 football players on EPA alone.

## Analogies

- **A relay team's split times** (the sixth look's lesson): you can time each leg (the credited job), but the handoffs (the unit) only show in the team's total. Offense needs both; defense is mostly legs.
- **Grading on a curve within a class:** a corner's sack rate means little against the league's, a lot against other corners' (I454).

## CEO hunches

From the reopening: H178 (smoothing EPA with credited parts), **failed** (closed by the CEO, 2026-12-03, after I453 showed its gain was the smoothing model's look-ahead). Earlier VOE hunches and their verdicts are in the dossier. New hunches are welcome before the build.

## What we expect

**The frame:** VOE is a relay team's split sheet. Each player gets a time for his own leg, measured against others who run his leg; offense also keeps a unit term for the handoffs. It feeds team-strength's missing parts (receivers, backs, coverage; decision 0071's update), player opportunity and fantasy. It overlaps skill-over-expected (done), which already shrinks per-position traits; VOE should reuse those traits where they match, not rebuild them (I457).

Expected: the roster-change test around +8% on both sides together (the sixth look's best parts, combined), defense positive and above zero; job values repeating 0.4 to 0.75 season to season; a small gain to team-strength's next-game margin (I459).

## The noise ceiling

From the first look: a team's EPA over expected repeats 0.57 (offense) and 0.29 (defense) between halves of a season; a player-season's raw on-field number is mostly dice. The build re-measures it on the new values.

## The question

Can VOE give each player a value, credited to his own job and measured against his position, that carries to his next team-season and adds to the team forecasts that need it?

## Why it matters

The CEO's golden star (decision 0071): one broad model of every player. Practically, team-strength's bottom-up view lost to top-down because it lacks receivers, backs and coverage; VOE's job values are those parts.

## Terms

- **Job value:** a player's rate on the outcome credited to his job (sacks and hits, passes defended, tackles for loss, completion over expected, yards after the catch over expected, yards over expected a carry), over his position group's rate, shrunk.
- **Unit term:** smoothed plus-minus on offense, for what job credit can't reach (linemen, the handoffs).
- **The roster-change test:** last season's values, summed over this season's roster by snap share, beside last season's team rate, forecasting this season's team EPA over expected (the first look's yardstick).

## Builds on

The dossier; the sixth look (I447, I449, I450, I452, I454 graduated; I445, I446, I448, I451 killed; H178 failed); F10, F20, F35, F46-F48; skill-over-expected's trait table; roles-archetypes; team-strength's bottom-up gap.

## Assumptions

- Box-score credit (sacks, hits, deflections, tackles for loss) names the right player most of the time. Coverage credit is the weakest: a deflection credits a defender only when the ball arrives.
- Offensive linemen get no job value of their own (F10: their pressure numbers are the line's).
- Participation data is post-season only, so this is `voe-retro` first; its values reach the season as priors.

## Goals

1. A player-season table: each player's job values with intervals, and the offense's unit term.
2. Team roster sums that clear the roster-change test on both sides.
3. A feature set for team-strength's bottom-up model and player opportunity.

## Tests

- **Ships if:** the roster-change test beats last season's rate on both sides together, with defense's interval above zero, on 2019-2024 and on the earlier-seasons check (2017-2018), and the job values beat a shuffled null.
- **The tie rule:** a tie goes to the simpler version (jobs only, without the unit term or pooling).
- **The vault (2025)** opens once, at the end.
- **Downstream (I459):** the roster sums beside team-strength's unit ratings, on next game's margin; reported, not a ship gate.

## Inputs and outputs

In: play-by-play's credited ids, participation, roles-archetypes' groups, skill-over-expected's traits, the earlier-seasons smoothing (I453). Out: `voe-retro` player-season values with intervals; team roster sums per side.

## How it will be used

Team-strength's missing units; player opportunity and fantasy (who is good at his job, beyond volume); player rankings for the CEO's story-telling.

## Plan

1. Rebuild the sixth look's best parts in the package (I455: nearer offensive jobs, plus-minus with the earlier-seasons smoothing, defense over the position group, pooled), climbing the ladder: jobs only, then each addition.
2. Run the backlog that fits: I455-I460.
3. The earlier-seasons check, then the vault.
4. RESULTS.md, findings, registry.

## The CEO's answers (2026-12-04)

- **What VOE is for: everything.** "I would want VOE to be like our internal benchmark for almost everything ... our North Star, our foundation ... the center of our connectome." A strong feature for team forecasts, player rankings that tell a story, and fantasy and betting inputs, unless it proves inconsistent, unreliable or weak. So the build reports VOE on every downstream board it can reach (team-strength, player opportunity, the yardstick), not one ship gate.
- **Each lineman, not just the unit.** "I still want to attempt to do it for each lineman. And if there's constraints, I want you to tell me." The method the CEO describes (H180): the learned play model, each player simulated on and off the field, on both the realized and the expected outcome (the old VOE's four cells). The unit value is split among the five, allocated by roles (more to a run-blocking lineman on runs), and a stand-in gets the value of the plays he plays, not the starter.
- **Units: expected points.** Every job metric (a pressure, a deflection, yards after the catch over expected) is converted to its expected-points value a play. Win probability added (or its sign) is acceptable; wins are not used now: "football is a game of points".
- **Both cadences.** Between seasons from participation (who was on the field); within the season, the same values spread over each player's on-field probability from participation-live: noisier and smoother, but live.
- **Roles and archetypes throughout:** job metrics are chosen per role, not per position label ("the roles and archetypes describe individual players better than a standard position label").
- **Defense is the weakest link, coverage most of all.** The CEO's hunches on coverage: H179 (targets against a defender, against the receiver's usual share), H181 (the ball's destination as the defense's error).
- **The brief as drafted:** "I think you did a great job with the agreement/brief."

**More from the CEO (2026-12-04):**
- **How every metric is discovered:** "we have to look at from game to game and from team to team and from season to season and say, okay, well, if it follows the lineman and not the line, then that's good." Each candidate credit is kept by how much it follows the player across games, teams and seasons (movers).
- **Linemen on runs:** both the lineman's run role and the run's gap and direction, with allocation splits tested (even, 50-50, 80-20): H182.
- **Credit in proportion to ownership:** an outcome is split among the roles on the field by how much it follows each role's players (I461); a box safety's run stops by box safeties' kept share.
- **Different job metrics within a position, chosen by role.** Roles and archetypes first; position labels second, as a check.

## Constraints the CEO asked to hear

1. **Free data doesn't name the covering defender.** Play-by-play names the targeted receiver and, on a deflection or pick, the defender; participation names who was on the field, not who covered whom. H179 needs a stand-in: the receiver's target share while each defender is on the field against his share otherwise (a plus-minus on target share), with roles for alignment (slot or outside, box or deep safety).
2. **Linemen play together about 95% of snaps** (L2, L3). On-off comparisons for a lineman lean on the few plays a backup plays: injuries, rotations, blowouts. Values for each lineman will be wide; the stand-in plays are the information.
3. **The four-cell knockout was tried before** (the first and second looks: slots and knockout added nothing beside the plus-minus sum, H75). What's new now is the job outcomes and roles as inputs; the build tests whether that changes it.
4. **Converting job metrics to points** needs each metric's expected-points value from a model of the play; the conversion itself adds noise and must be checked against the unconverted version.
