# PCF WAR: what every player is worth, in points and wins

> **Status: brief agreed 2026-12-14** (see "The agreed brief for the build" at the end; the build starts from that section). **Kickoff 2026-12-13** (retro 12's pick; the CEO: "the next thing that I want to work on is the wins above replacement model"). Pitch A of [`docs/COMPLEX_METHODS.md`](../../docs/COMPLEX_METHODS.md) (on `pcf/complex-methods`, unmerged). Hunches H226-H231 recorded 2026-12-13 and 2026-12-14, with odds; the draft brief's outputs and exploration plan below.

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

## The CEO's hunches (2026-12-13, word for word)

> "I think it should cover all positions, and explain or account for limitations in the outputs. I am 40% confident that we will find a higher percent of players/roles/positions that carry from team to team and season to season and that the metric will reflect future performance of the team. It would be interesting to have two measures. One measure is a pure delta from an individual and his team performance and local coordinate roles on his team's performance. The second measure would be a delta measure against an individual and the opposing team's counterpoint position. This way we have one measure that shows if a player is better than his team mates and the other will show if he is better than his opponents. We can mix and match these two measures to make a balanced plus minus stat. I think a resounding passing rule would be if the sum or aggregation of this output method is better as a bottom-up forecaster than the top-down forecaster, this rule would show true value and progress in our overall mission. I am 20% confident that wins and points will be found to associate strongly with all players because there is such a strong dependence on each teammate. Absences should confirm most of our findings. Like always, I want to explore interaction effects and possibly even interaction effects of interactions. What are your thoughts? Please ask more questions"

| Hunch | The claim | The CEO | Claude, as worded | The test, in one line |
|---|---|---|---|---|
| H226 | More positions carry (team to team, season to season), and the sum forecasts the team | 40% | 20% | 6 of 8 position groups repeat and follow movers; the roster sum beats last season's team rate (margin and unit EPA) |
| H227 | Value is shared, so almost all starters beat their backups (the CEO's meaning, 2026-12-14) | 20% | 30% | The starter's value is above his backup's in 90%+ of pairs, values shrunk to the position mean |
| H228 | The bottom-up sum beats last season's team rate | 20% | 70% | Summed WAR on the coming roster beats the team's last-season rate, margin and unit EPA |
| H229 | Absences confirm the values | 30% | 25% | Matched-absence cost on WAR: slope above zero and inside 0.5-2.0 |
| H230 | Interactions add (QB and receivers, receivers and coverage, backs and the line, the line and the line) | 10% | 12% | One of four named pair terms beats the players' own values and 19 shuffled copies |
| H231 | Every group adds to wins | 50% | 10% | All 8 groups' sums add to the next season's margin |

**The CEO's second answers (2026-12-14, word for word):**

> "I think the bottom up forecaster should beat last season's team rate. I am 20% confident that the bottom up forecaster can win. I am 30% confident that absences will confirm outputs. I am 10% confident that interactions will add information. I meant that value is mostly shared between teammates, meaning that almost all starters are necessarily better than the backups for h227. I am 50% confident that every group adds to wins. The pairs that are most obvious are qb and receivers, receivers against coverage, rushers and offensive lines, offensive lines against defensive lines. Yes I think we can include kicker and punters too, it would be helpful to use special teams as a gut check to ensure we are not overfitting. I think the outputs should show a reliability grade for positions/roles and possibly even individuals."

## The CEO's design: two measures, mixed (2026-12-13)

1. **The teammate delta:** a player's results against his own team's players in the same or nearby roles ("local coordinate roles"). It says whether he's better than his teammates.
2. **The opponent delta:** a player's results against the opposing team's counterpart. It says whether he's better than his opponents.
3. **A balanced plus-minus** mixes the two.

**Claude's read (assumptions first, then two more ways to build it):**
- **Assumes:** a player's role has a teammate who does the same job when he's off the field (true for receivers, backs, defensive linemen and defensive backs who rotate; weak for a QB, a center or a left tackle who plays every snap). **Data wall:** free data never says which defender covered which receiver or which lineman blocked which rusher (F450). The counterpart can only be the opposing **group** on the field (his receivers against their defensive backs), from participation (2016-2025, retrospective only).
- **Advantage:** the teammate delta removes the scheme and the QB without modeling them (hockey's "relative to teammates" numbers do this); the opponent delta is strength of schedule at the player level.
- **Simpler version:** VOE's job values already measure a player against his position's league rate; adding a team-season effect is the cheap teammate delta.
- **Way 2, the usual way:** regularized adjusted plus-minus over all 22 players on every play. One ridge regression gives both measures at once: a player is credited only beyond his teammates, against the eleven he faced.
- **Way 3, exploratory: Shapley values** (cooperative game theory: the fair split of a team's points among the players who made them). A team model forecasts a play's EPA from who is on the field; each player's value is his average contribution over every order the players could join in. It builds in interactions of any order, which is the CEO's interaction wish, and the sum adds up to the team exactly, which is the bottom-up pass rule. It costs compute (approximated by sampling) and needs a team model that knows who is on the field.

## What we expect (W16)

Like a stock's return split into the market's part and its own (alpha and beta): most of a player's result is his team's and his opponent's (beta), and WAR is the small alpha left over. We expect defenders' and receivers' alpha to travel, QBs' to be large but tangled with the team, linemen's to show only as a unit's share, and the sum to beat last season's team rate but not the market.

## The outputs (the CEO, 2026-12-14)

- **Every position, specialists included.** Kickers and punters are valued on their own plays (field goals and punts over expected, from earlier-season models).
- **Special teams as the gut check** (the CEO: "to ensure we are not overfitting"). A kicker's kicks can only be worth what their expected points say. If WAR gives a specialist more wins than his kicks could produce, or gives anyone credit on plays he wasn't on the field for, the model is fitting noise. With W37's planted effects (a fake player given a known value must come back at about that value), this is the overfitting check.
- **A reliability grade** for each position and role, and for each player. A role's grade comes from how well its values repeat and follow movers (H226's measures). A player's grade comes from his interval's width, set by his snaps and how often he shares the field with the same teammates.

**The CEO's third answers (2026-12-14, word for word):**

> "Yes please run the first look now. I think the reliability grade can be whatever you think is appropriate. The reliability grade could be something like a chance of regression or chance of stabilization rather than a through f letter grades. I think war's headline number could be a mix of both. War's headline can report a points number that comes from the individual's plays and impact, then the wins number would be a scaled version of the points number to show the strength of the team or possibly the observation of chances to win each past and future game. I would still love for you to explore neural nets and strong causal frameworks or techniques, but we can wait for after the first exploration if you'd like. Thank you!"

- **The reliability grade is a chance of stabilization** (Claude's call, as the CEO left it open): baseball's stabilization point. For each role, the number of plays K at which a player's value is half signal and half noise (from the split-half repeat). A player's grade is plays / (plays + K): the share of his number expected to hold next season; one minus it is his chance of regression toward his role's mean.
- **The headline is points, with wins as its scaled twin:** points over replacement from the player's own plays, and wins = points / the points a win costs (fitted on team-seasons), so a team's summed wins read as its strength and, game by game, as a change in its chance to win.
- **Neural nets and stronger causal designs wait for the second look** (the CEO's offer), with the Shapley way: they need the first look's values and the planted check first.

## The exploration plan (draft)

1. **The noise ceiling first:** how much a team's next season repeats with itself, the split-half repeat of a player's value by position, and the seed and row-order noise.
2. **Three ways, side by side:** (a) the simple way: VOE's job values plus a team-season effect (the teammate delta); (b) shrunk plus-minus over all 22 on every play, with the opposing group in the fit (both deltas at once); (c) exploratory: Shapley values from a team model of a play's EPA given who is on the field (interactions built in, sums to the team exactly). Fit on earlier seasons only (W27).
3. **W37's planted check** before any null is trusted: a fake player given +0.05 EPA a play must come back at about that size, and at zero when nothing is planted.
4. **The hunches in order:** H226 (carry), H227 (starters and backups), H231 and H228 (the sums), H229 (absences), H230 (pairs) last, since it needs the main values first.
5. **The obvious-input check:** every value beside snaps and draft capital, the inputs most likely to carry it already.

## After the first look (2026-12-14)

**The CEO, word for word:**

> "What can we learn from the voe expert? What can we learn from the six tries that it took us to build voe successfully? I think using voe's outputs is a great start. What are some other statistical gut-checks or causal gates or experiments can we deploy (similar to w37 and the special teams designation) to uncover real patterns and real limitations? I would be interested to see a neural net fitted on voe values, I am 10% confident that the model can predict the play's epa or success outcome better than noise by more than 5%. This hunch might be worded improperly but I am hoping to see voe's values show interactions and predictive importance for predicting play outcomes on a basic level."

**What VOE's six tries teach WAR** (the full case study: `docs/COMPLEX_METHODS.md` §3, on `pcf/complex-methods`):
- **The first look re-ran VOE's first try and got VOE's first answer.** A plus-minus over everyone on the field gave movers 0.03 in 2026-11 (VOE) and 11-43% now. The lesson was on file; the first look tested the CEO's two-measure design the obvious way first, and W37 caught the leak cheaply.
- **Five method changes on the same design failed; the design changes won.** The wins were: credit only the player involved, on the outcome nearest his job (sacks and pressures for a rusher, yards over expected for a carrier), against his own position group (a control group), over three seasons.
- **The guards made it trustworthy:** a pass rule before each run, one change a rung, seasons that didn't pick it, an earlier-seasons refit (it caught a look-ahead), shuffled copies.
- **The heavy estimators came last and lost** (double machine learning, synthetic control, a small net on season rows). PCF's causal results all came from designs that compare like with like: movers, matching on form, before-and-after with a control.
- **What VOE couldn't do is WAR's job now:** offensive linemen (a unit, F446), tight ends, coverage (real but adds nothing), a single scale across positions, and sizes checked by knockouts.

**The second look starts from VOE's credited jobs** (the CEO: "I think using voe's outputs is a great start"): VOE's values as the base and the plus-minus's prior (I792), sizes set by absences (I793), three seasons pooled (I794), and the CEO's net on VOE's values (H232, I795, I796).

**The gut-check menu** (Claude's draft; W37 and the specialists are already in):

| # | Check | What it catches | Kind |
|---|---|---|---|
| 1 | **A fake league:** simulate a season with known player values on the real lineups and the real noise, then refit | Whether the method can recover sizes at all, before any real result is read (W37 at full scale) | Positive control |
| 2 | **Planted interactions:** plant a known QB x receiver effect, see if H230's test finds it | Whether "no interaction" means none, or a test that can't see one | Positive control |
| 3 | **Planted team effect:** give a whole team +0.05 and check the players don't absorb it | The leak the first look found | Negative control |
| 4 | **Wrong-side outcomes:** a defender's value must not forecast his own offense's EPA | Values that are really the team | Negative control |
| 5 | **Time runs one way:** next season's value must not explain this season's team better than this season's own | Look-ahead and team drift dressed as skill | Placebo |
| 6 | **Known truths:** QBs must have the widest spread; famous moves (a top QB to a new team) must move the new team the right way | A broken scale | Positive control |
| 7 | **The books balance:** a team's summed WAR plus replacement must come close to its actual margin | Credit created or lost in the split | Accounting |
| 8 | **Two designs must agree:** absences and movers give the same size within their intervals | A number one design invented | Causal gate |
| 9 | **Unannounced absences as the gate:** a lineman ruled out late (F590) is a knockout no one planned for | Selection in planned absences | Causal gate |
| 10 | **Specialists as the floor:** a kicker's WAR can't exceed what his kicks are worth | Overfitting (the CEO's check) | Negative control |

**The tempting but bad one:** tune the shrinkage until the leaderboard looks like PFF's or the consensus. It feels like a sanity check, but it bakes in the answer we're trying to test: a value tuned to agree with the consensus can never beat it.

## The second look's plan (2026-12-14, written before it ran)

**The CEO, word for word:**

> "Yes please run all ten checks. Can you score h232 at the 2.5% bar instead of the 5% bar? The oline and tight ends should receive a share of the unit's value. We also need to learn from voe in a way that moves farther away from voe. The voe model was a success, but we need to extrapolate and accomplish something statistically different than voe."

- **H232's bar moves to 2.5%** (the CEO's edit before any run). The CEO's 10% is read as kept for the new bar; Claude's number for 2.5% is **2%**. If the CEO meant another confidence, it is marked as given after the result and scored apart.
- **Linemen and tight ends get a share of the unit's value.** WAR v0 = each player's credited VOE jobs (QB, back, receiver, pass rush, run defense, and coverage, which VOE published but didn't sum) **plus his share of the unit**: the team-season's EPA beyond its credited jobs, split over everyone on the field by plays. So a lineman's WAR is his line's result, shared; a receiver gets his own job plus his slice. Points over replacement (the 25th percentile of each group's low-snap players), wins at 35.5 points.
- **All ten checks run**, on the values each can reach. The VOE pipeline isn't refit here, so the planted checks (1-3) test the plus-minus family (first look's, prior-informed I792, three seasons I794), and the rest test WAR v0.
- **"Statistically different from VOE"** is the third look's question; options come with this look's results.

**What each check is expected to show (Claude, before the run):**

| # | Check | Expected | Would worry us |
|---|---|---|---|
| 1 | Fake league (2019 lineups, known values, real noise) | The plain plus-minus recovers under 20% of true sizes, ranks players r 0.2-0.4; a VOE-like prior roughly doubles the rank | A plus-minus that recovers sizes well (then the first look's leak is something else) |
| 2 | Planted QB x receivers interaction, H230's test | Found only when large (0.02+ EPA per sd squared) | Never found even when large: H230's "no" means nothing |
| 3 | Planted team effect (+0.05 for three teams) | The plus-minus hands all of it to the players; a prior keeps it partly in the residual | — |
| 4 | Wrong side: defense's WAR forecasting its own offense | A tie (interval spans zero) | A clear effect: the values carry the team |
| 5 | Fake dates: each absence moved to a game the player played | Slope near zero | A slope like the real one: the absence test measures form, not the player |
| 6 | Known truths: QBs widest spread, most of the top 20; a QB change moves the offense the way the QB values differ | Both hold; slope 0.3-1.0 | QBs not on top |
| 7 | The books: credited jobs alone against the team's EPA | Credited jobs explain about half a team-season's offense, less on defense | — |
| 8 | Two designs agree: the absence slope against the QB-change slope | Overlapping intervals | Sizes far apart |
| 9 | Unannounced absences (not listed Out or Doubtful) against announced | Unannounced costs more per WAR point (F590) | — |
| 10 | Specialists through the same shrinkage | Kickers' K is large, their WAR small, no kicker above a top QB | A kicker in the top 20 |

## The third look: statistically different from VOE (options for the CEO, 2026-12-14)

The CEO: "we need to extrapolate and accomplish something statistically different than voe." VOE is a mean, credited per job, compared within a position group, in least squares. Each option below changes at least two of those. Unranked; the CEO's instinct first.

| Option | What changes | The method | What it would show | Odds it carries in 6+ groups and sizes agree with absences |
|---|---|---|---|---|
| **A. Distributional WAR** | The mean becomes the shape | Each player's effect on the tails: explosive plays and disasters over expected (quantile or distributional regression of the play) | Players who change a team's variance, not its average: the CEO's leverage and variance interest | 25% |
| **B. Leverage-weighted WAR** | Points become win probability | Each credited play weighted by its leverage (coaching-choices' `play.leverage`), the wins number fitted directly, not points / 35.5 | Who plays well when it matters; the clutch question asked with a real model | 15% |
| **C. A joint latent-ability model** | Least squares per job becomes one generative model | A hierarchical Bayesian model (item response theory's frame): every play outcome (completion, yards, sack, pressure, missed tackle) is a test item; players have a few latent abilities, pooled by position and team | One model for all positions; a full posterior gives the reliability grade directly; linemen get abilities from sacks and run stuffs they're on the field for | 30% |
| **D. Causal WAR by knockouts** | Credit becomes intervention | Value defined as the team's change when the player is removed, from absences (with check 5's placebo subtracted) and team changes together, VOE only as the prior | Sizes that mean team impact by construction | 20% |

**The tempting but bad one:** a large neural net with one learned vector per player, on every play. It would memorize the teams (check 3 says a third of a team effect already leaks into players with a ridge) and the net in this look lost to the situation alone.

**The CEO's pick (2026-12-14, word for word):**

> "I love your proposed directions. I think we should start with c, the joint latent ability model. We can revisit the other after. Any more questions for me?"

## The third look: a joint latent-ability model (draft design, before the CEO's hunches)

**The football claim it tests:** a player has a few abilities that show up across many outcomes, not one number per job. A pass rusher's ability shows in sacks, hits, hurries and the QB's throw time; a lineman's in the same outcomes from the other side.

**The design** (item response theory's frame: a play is a test, each outcome an item):
- **Items:** on a pass play, sack, QB hit, pressure (participation, 2016 on), completion, interception, yards after the catch over expected; on a run, rushing yards over expected, a stuff (no gain), a missed tackle (FTN, 2022 on, a side check).
- **Abilities:** each player has two (pass and run), on his side of the ball. Each item's link to an ability depends on the player's position (a lineman's pass ability loads on sacks and pressure, a receiver's on completion and yards after the catch), learned from the data.
- **A team-season term on every item:** scheme, coaching and the rest of the roster get their own share, so it doesn't leak into players (check 3).
- **Pooling:** each ability starts from the player's position mean and moves with his plays; several seasons enter at once with a season-to-season drift, so a player's two seasons share information without being one number.
- **Fit:** in PyTorch (installed; no new library), the most likely values first, then an approximate posterior for the intervals. The interval gives the reliability grade directly.
- **To points:** each item's expected-points value from earlier seasons (a sack costs about 2 points of EPA), so an ability becomes points a play, then points and wins over replacement as before.
- **Checked by:** all ten checks again; the bets are I797-I801 in `IDEAS.md`, with odds written before any run.

**Assumes:** outcomes the box score names (sacks, hits, pressure) reflect the players on the field in proportion to their abilities. **Can't see:** who blocked whom, the coverage call. **Simpler version:** one ability per player, one item (EPA): that is the first look's plus-minus, which failed.

**The CEO's design answers (2026-12-14, word for word):**

> "The penalties should definitely count as outcomes. Penalties should be negative for the player called and positive for the opposing group. For example a cornerback could be called for pass interference so now the wide receiver group should be positively credited. Yes each player should get a pass and a run ability. I think we should only use coaching and schemes as a control of team effects to discover player values. Before I give my hunches, can you explain how the data flows within this proposed latent-ability model? Your explanation will help me understand and will help me create proper hunches."

- **Penalties are outcomes.** 29,460 regular-season penalties 2016-2024, 93% naming a player; the most common are offensive holding (5,746) and false starts (5,157), so linemen get about 1,200 named events a season. A flag counts against the player called and for the opposing group on the field (a cornerback's pass interference credits the receivers). Plays wiped out by a penalty (`no_play`) enter for this item only.
- **Two abilities per player:** pass and run.
- **The team-season term is a control only:** it soaks up scheme and coaching so they don't land on players, and isn't reported as WAR.
- **Technical call (Claude's; the CEO left question 5 open):** a player's abilities may drift from season to season (a random walk with a small step, learned from the data), so aging and role changes show, while each season still borrows from his others. Fixed three-season windows inflated repeats in the second look.

## How the data flows (written for the CEO's hunches)

**In one line:** every play asks several yes-or-no questions (a sack? a completion? a flag?), each answer is predicted from the situation plus the abilities of the 22 players on the field, and the abilities are whatever values make all those predictions match what happened, across every play at once.

**1. What goes in, per play.** Who was on the field (22 players and their positions), the situation (down, distance, field position, score, clock), and what happened: sack, QB hit, pressure, completion, interception, yards after the catch over expected, rushing yards over expected, a stuff, and any flag with the player called.

**2. The starting point: the situation.** From earlier seasons, each outcome gets a baseline chance in each situation. A sack on 3rd and 8 near midfield happens about 9% of the time whoever plays.

**3. The players nudge the baseline.** Each player carries two numbers, a pass ability and a run ability, starting at his position's average. On a pass play, the chance of a sack is the baseline, pushed up by the rushers' pass abilities and down by the linemen's and the QB's. **How hard each position pushes on each outcome** (the weights) is learned too: rushers may push hard on sacks and little on completions, linemen the reverse of rushers on sacks, receivers mostly on completions and yards after the catch.

**4. The team terms nudge too.** Each team-season gets its own small push on each outcome, on both sides. A scheme that throws quick passes (fewer sacks, whoever the linemen are) shows up here, so it isn't credited to the linemen.

**5. Penalties are a two-sided question.** For each player on the field, "is he flagged on this play?" His own ability lowers his chance (a disciplined, skilled defender holds less); the opposing group's ability raises it (receivers who win draw interference). A cornerback's flag therefore counts against him and for the receivers, as the CEO asked.

**6. The fit.** The model compares its predicted chances with what happened, on all 300,000 plays and every question at once, and moves every ability, weight and team term until the predictions match best. One play moves a player's ability only a little; a season of plays moves it a lot. **A player with few plays stays near his position's average** (the pooling), and his interval stays wide.

**7. Seasons talk to each other.** A player's ability this season starts from last season's and may drift. A good season after three average ones moves him only part of the way.

**8. What comes out.** For each player-season: a pass ability and a run ability, each with an interval. **Points:** each ability times how much it changes each outcome, times what each outcome is worth in expected points (a sack about -2, a completion about +1, a flag its yards), times his plays. Then over replacement, and wins at 35.5 points. **The reliability grade** is the interval: a narrow one means his number is mostly him.

**A worked play.** 3rd and 8, Buffalo's ball. The baseline sack chance is 9%. Their linemen are good in pass protection (down 2 points), the edge rusher across from them is elite (up 3), and Buffalo's scheme gets the ball out fast (the team term, down 1): predicted 9%. The rusher gets the sack. Every pass ability on the field moves a hair: the rusher's up, the five linemen's down a little, the QB's down a hair, the team term a hair. Across a season of such plays, the moves add up to his ability.

**Where it can go wrong** (what the hunches can bet on):
- **Linemen move together:** five linemen are almost always on the field together, so the model may not tell them apart (the first look's leak). The penalties and the team term are its two ways out.
- **The weights could absorb what should be ability:** if a position's weight on an outcome is near zero, every player at that position looks the same on it.
- **Box-score names are uneven:** sacks name the rusher, but no one names the lineman who allowed it. The lineman's ability comes only from being on the field when sacks did or didn't happen.
- **Points come late:** abilities are fitted on outcomes, not points, so the conversion to points can misstate sizes (the second look's problem) even if the abilities rank players well.

## The CEO's hunches for the third look (2026-12-14, word for word)

> "I am 20% confident that linemen will finally have reliable individual scores. I am 60% confident that penalties will help the measurement of linemen. I am 40% confident that the sizes will match the absences costs. I am 70% confident that passing carries better than running ability. I think that defenders will gain the most over VOE, I am 45% confident. Is this model a elo-like calculation on the individual player level? If not, then I think that would also be an interesting exploration."

| Hunch | The claim | The CEO | Claude, as worded | The test, in one line |
|---|---|---|---|---|
| H233 | Linemen get reliable individual scores | 20% | 25% | OL ability carries at s against s+3 and stabilizes within about two seasons |
| H234 | Penalties help measure linemen | 60% | 40% | OL's split-half repeat is higher with the penalty items than without |
| H235 | The sizes match absences | 40% | 20% | The absence slope minus the fake-date slope lands in 0.5-2.0 |
| H236 | Pass ability carries better than run ability | 70% | 70% | Pass ability's repeat at s against s+3 beats run ability's, pooled |
| H237 | Defenders gain the most over VOE | 45% | 20% | The largest gain in repeat over VOE is a defensive group's |

**Is it Elo at the player level?** Not quite. Elo updates one game at a time, in date order, by how surprising the result was. The latent model fits every play at once, which makes it Elo's batch cousin (the Bradley-Terry model, and item response theory). With the season-to-season drift it sits between the two. **The sequential version is its own idea (I802):** a TrueSkill-style rating, Microsoft's rating for players on Xbox teams, where each play's surprise moves the ratings of the 22 players on it, each by how uncertain his rating is. It runs beside the batch model in the third look. One limit: who was on the field arrives only after the season (L6), so a live version would have to spread a game's surprise over its snap counts.

## The third look's plan (written 2026-12-14, before any run)

The CEO, 2026-12-14: "Yes run the third look now please."

**Technical calls (Claude's, for the CEO's veto list):**
1. **Abilities are fitted season by season for every test** (no drift). Drift links a player's seasons, so it would inflate every carry test the way three-season pooling did (I794). The loadings, the situation baselines and the team terms are shared across seasons. The drift version waits for the build.
2. **Points come only from the outcomes that end a play:** sack, interception, completion, yards after the catch over expected, run yards, and flags. Pressure, QB hits and stuffs inform the abilities but carry no points of their own, so nothing is counted twice. Each outcome's worth is its mean EPA difference on 2016-2024 plays.
3. **Signs:** a group's ability and its loadings can flip sign together, so every comparison is made in points a play, which doesn't flip.
4. **W27:** the loadings and baselines are fitted on all seasons. As a check, the model is refitted on 2016-2020 only and its 2017-2020 values compared with the full fit's; r above .9 means the shared parts don't leak.
5. **Penalties** use every play with participation, including the plays a flag wiped out (`no_play`); a pre-snap flag uses the average of the player's pass and run abilities.
6. **Priors:** abilities N(0, 1); team terms N(0, 0.3²) on the logit or standardized scale, fixed rather than learned (learned variances collapse in this kind of fit).
7. **The fake league** (checks 1 and 3) simulates every outcome from the fitted model on 2018-2020's real lineups, with true abilities drawn at the spread the real fit found. That spread is shrunk, so the test is a little harder than the truth.
8. **I802, the Elo:** a Kalman filter over plays in date order (TrueSkill with a bell-curve outcome). Each play's EPA beyond the situation moves the 22 players' and both team-season units' ratings. Ratings are reset each season for the carry test, and carried with drift for the next-game test.

**Expectations, checks 1-10 for the latent model:**

| # | Check | Expected |
|---|---|---|
| 1 | Fake league | I798: the median group recovers 45% of its size, rank r .55 |
| 2 | Planted interaction | Not rerun: it tested the interaction test, not a set of values |
| 3 | Planted team effect | I799: players absorb 8% (80% 2% to 20%) |
| 4 | Wrong side | A tie |
| 5 | Fake absence dates | Still about half the real slope: it's the design's leak, not the values' |
| 6 | Known truths | QBs fall from 17.6 to about 12 of the top 20 (80% 6 to 17); a QB change moves the offense +0.3 per point of difference (80% 0 to 0.8) |
| 7 | The books | Players' points account for 40% of the team-season total (80% 20% to 70%); the team terms take the rest |
| 8 | Two designs agree | Overlap |
| 9 | Unannounced against announced | No difference |
| 10 | Specialists | Not rerun: kickers and punters aren't in the model |
| W27 | Shared-parts look-ahead | r above .9 |

**The CEO, during the third look's run (2026-12-14, word for word):**

> "I would also be curious if we can incorporate the roles rather than the positions as mappings. We can let the model learn the relationships between roles and the outcomes too, just a thought. Let me know what you think or if we already have plans for a "role-aware" model in WAR."

No role-aware plan existed in WAR. The latent model already learns how each group pushes on each outcome (the loadings); a role-aware model changes what the groups are. Logged as I803 for the fourth look, not added to the third look's run, whose plan was committed before it started.

**The CEO's odds on the roles hunch (2026-12-14, word for word):** "I am 30% confident in my new roles hunch. I think option b - exploratory positionless - is best fit for this hunch." It becomes **H238** (version (b), soft roles from roles v2's gate), CEO 30%, Claude 22%; I803 (fixed roles from roles v1) is its plain twin, and wins a tie.

## The fourth look: distributional WAR (option A), with roles (draft design, before the CEO's hunches)

**The CEO's pick (2026-12-14, word for word):**

> "Yes, I like to run the roles looked. We don't have to run the roles look right now. We can run it in the next option or the next look. So we've already looked at the Bayesian latent model, but now I think we should look at the distributional WAR impact. So I think when we're looking at the distributional war, I think that's when we should incorporate the roles idea. Or if you just want to fit a simple neural net just with the roles incorporated with the VOE, you could do that. But I think it would be, our time would be better spent if we continued down option A."

H233-H237 closed as proposed under W39 (this reply raised no objection). H238 (soft roles) and its twin I803 (fixed roles) are re-homed here, their pass rules rewritten for this design before any run. The CEO's other option (a simple net on VOE with roles) is noted, not planned.

**What the first three looks teach this one:** at the play level, once the team, the situation and the personnel have their share, players get almost nothing (the first look's plus-minus, the third look's latent model). VOE carries because it credits each play to the player whose job it was, against an expectation, then pools. So distributional WAR keeps VOE's skeleton and changes what is measured: **the tails instead of the mean**, and **roles instead of positions** for the comparison.

**The design:**
1. **Two tails a play:** an explosive play and a disaster. A disaster is a sack, an interception, a fumble lost or a big loss. Where each tail starts is the CEO's call (question 2).
2. **Expected tails:** each play's chance of an explosive and of a disaster, from the situation and the throw or run (down, distance, field, depth of target, pressure where charted), fit on earlier seasons only (W27).
3. **Credited by job, like VOE:** the QB, the target, the ball carrier, the pass rushers and the coverage on the play each get his share of explosive and disaster beyond expected. **Upside** = explosives added a play; **downside** = disasters avoided a play.
4. **Compared by role (H238):** each player's expectation and replacement level are set against the players most like him by roles v2's gate (soft roles) instead of his position. The twin (I803) uses roles v1's fixed role, and the position version is the simplest baseline.
5. **To points and wins:** each tail's worth in EPA (a disaster costs about -3, an explosive about +2.5), so upside + downside is a points number. The new part: **variance.** A team's chance to win depends on its margin's spread, not only its mean, so a player who raises the spread is worth more to an underdog than a favorite. The wins number reads both.
6. **Checked by:** the gut checks that worked (W37 planted effects, the s against s+3 carry, absences with the fake-date placebo, specialists) and the roster-sum forecast of next season's explosive and disaster rates.

**Assumes:** tails are a player's own trait apart from his mean (a boom-or-bust receiver, a careful QB). **Can't see:** the coverage call, who blocked whom. **Simpler version:** VOE's means alone (the second look), which a tie favors.

## The CEO's hunches and answers for the fourth look (2026-12-14)

The CEO's reply is recorded word for word in the hunch rows H239-H242 (`HUNCHES.md`); the design answers:

- **Tails by EPA (the main line):** "EPA cutoffs are probably the best to define where a tail is ... about 2 points would be the cutoff." An explosive is EPA +2 or more (4.5% of plays, 2016-2024), a disaster -2 or less (2.8%); EPA's sd is 1.16.
- **The yardage line beside it:** "passes and rushes that are more than 20 yards counts as an explosive play ... a sack ... An interception, a fumble" (a sack, an interception or a fumble is the defense's explosive and the offense's disaster).
- **Near-misses as their own label** (I804): deep targets, QB hits and pressures without a sack, fumbles the offense recovered.
- **WAR stays one context-free number,** with the variance reported beside it: "I think we should lean towards it being a context-free number and include the variance reported beside it." Value by whether the team is favored stays a later exploration.

| Hunch | The claim | The CEO | Claude |
|---|---|---|---|
| H239 | Finds nothing more than the latent model; the average beats the tails | 60% | 45% |
| H240 | Calm-play values reveal differences in extreme plays | 10% | 25% |
| H241 | The defense has more boom-or-bust players | 50% | 30% |
| H242 | Avoiding disasters carries better than explosives | 60% | 55% |
| H238 | Roles beat positions as the comparison (re-homed) | 30% | 22% |

**The CEO's full reply (2026-12-14, word for word):**

> "I'm going to say that I'm pretty confident, probably 60% confident that this model isn't going to find anything more than the latent Bayesian model was able to find. I think the latent Bayesian model, I think we can revisit that in the future, but for this distributional model, I personally don't think that the tails reflect a player's own trait or a player's own ability. I think the average is probably going to be able to reflect that better. I think the plays that are more predictable can be extrapolated to possibly show differences in the extreme observations. So I think that would be interesting. Like maybe take out, we could probably do some stratification. I don't know how that would work causally, but maybe we could stratify the data. So we could force some sampling bias. So train a model on plays that are very predictable and low variance, and then fit that model on the plays that were actually observed to be very high variance and see if there's any difference there. I think that could work. I would give that maybe a 10% chance of working. I think the positions that actually have real boom or bust are mostly the defense. I think the defense thrives off of, exploiting weaknesses in the offense and trying to take advantage of mistakes made by the offense, whereas the offense is really trying to be methodical, trying to be careful, trying to be constructive. They have to work on a lot of communication. They have to do a lot of preparation, planning, practice, where the defense is much more physical. They're much more reactive. They're much more opportunistic. So I would be 50% confident that the defense has more boom or bust players. I think avoiding disasters is a very interesting idea. I think that follows kind of my logic of the average plays being more predictable. So I think avoiding disasters will carry stronger than the upside. I'm about 60% confident in that case. I think we could use a couple different lines for how to define a tail. So I think the standard yardage plays are really good because they're really easy to understand. Everyone kind of does them in their own ways. So passes, I would say passes and rushes that are more than 20 yards counts as an explosive play. I would say a sack counts as an explosive play. An interception, a fumble. And then I think we could even label potential explosive plays or potential disasters. Like we could say, oh, what was the depth of target? Was it a 40-yard depth of target? Well, that was a pretty big sway, like if he would have caught that, that would have been a huge play for the offense. Or like maybe the quarterback got hit on that play, or there was a pressure, or maybe there was a blitz and the quarterback got hit in that play. That could have been a sack. That would have been a really big thing, or stuff like that. Or maybe there was a fumble, but the offense recovered it. Oh, that would have been a really big play, if not for this luck. So we could even label those plays, and we could measure how much they have impact and what's the average, and trying to account for the average and stuff like that. But I think EPA cutoffs are probably the best to define where a tail is. So I would say like an EPA, every time EPA increases by, I would say, like 2 points. I mean, you could find the standard deviation, but I would guess like it's about 2 points would be the cutoff for a tail. I think war should stay as one context-free number. We can definitely explore that idea of having a player's value depend on whether his team is favored. I think that's a really good idea, but I think we should lean towards it being a context-free number and include the variance reported beside it."

## The fourth look's plan (written 2026-12-14, before any run)

The CEO, 2026-12-14: "Run it now".

**Technical calls (Claude's, for the CEO's veto list):**
1. **Who is credited:**
   - **QB:** his dropbacks (passes, sacks, scrambles).
   - **Target:** his targets. **Ball carrier:** his designed runs.
   - **Defenders, upside:** their named disasters forced per play on the field (a sack, half a sack, an interception, a forced fumble the defense recovers).
   - **Defenders, downside:** explosives allowed while on the field, against their own team-season's rate (with or without; free data can't name the beaten defender).
   - **Linemen (OL):** both tails while on the field, against their team-season's rate. A starter who plays every snap reads near zero: the data wall, stated.
2. **Expected tails:** a logistic model for each job (dropback, target, run) on the situation (down, distance, field, score, clock, win chance, shotgun; air yards for targets), fit on earlier seasons only (2016 on itself, W27).
3. **Values:**
   - Upside = explosives over expected a credited play; downside = disasters avoided below expected.
   - Each is shrunk by its own stabilization point (K from odd/even weeks: value × n/(n+K)), the reliability grade's method.
   - **Points:** times the tail's worth (mean EPA of a tail play against a middle one), over replacement (the 25th percentile of the group's per-play value at 100-400 plays), wins at 35.5.
   - **Volatility** (reported beside WAR, not in it): explosives plus disasters over expected, how often his plays land in a tail.
4. **"Beyond the mean"** (H239, H241): a value's residual on VOE's credited rate within group.
5. **Roles** (H238, I803):
   - **Soft roles:** a player's comparison group is the kernel-weighted mix of same-side players by distance in roles v2's gate (a0-a7, bandwidth the median distance).
   - **Fixed roles:** roles v1's fine role; QBs and OL keep their position (neither roles expert covers them).
   - The comparison group sets the centering, the defenders' expected upside rate and the replacement level. Carry is counted by position group in all three versions.
6. **H240's split:** a play's predicted spread (how far EPA strays from expected, a linear fit of the absolute miss on the same features, earlier seasons). Calm = below the job's median; volatile = its top tenth. Calm and volatile values = EPA over expected on those plays.
7. **W37:** on 30 receivers with 60+ targets in 2019, 5% of their non-explosive targets are turned into explosives; the upside value must find it.

**Expectations:**

| Check | Expected |
|---|---|
| W37, the planted receivers | Raw upside finds about 95% of the plant; shrunk about 50% (80% 25% to 75%) |
| Stabilization points | A QB's downside about 500 dropbacks; a receiver's upside about 150 targets; a defender's upside about 400 plays on the field |
| Absences (tail value), real minus the fake-date placebo | About 0 (80% -0.5 to +0.5) |
| Check 4, the wrong side | A tie |
| The 2023 board | QBs have the widest spread; sack- and interception-avoiding QBs lead the downside |
| The yardage line (20+ yards; sacks, interceptions, fumbles) | The same verdicts as the EPA line |

## After the fourth look: the CEO wants more looks (2026-12-14)

**The CEO, word for word:**

> "No, I don't want to write the brief just yet. I still want to do more looks. I think we're learning a lot. ... this expert is super important for the rest of the project. I think this is one of the most vital projects that we can do. So I want to keep pushing this. ... can you look back at all of our hunches that we've made, all of our ideas, all of our findings, even outside of this project, right? Especially from VOE, especially from other projects, like what can we leverage? ... I think we could definitely do the causal war by knockouts. The value defined as what the team loses when the player is removed. I think that's great because that's like obviously there's a causal gate. There's obviously a treatment there. ... What other methodologies can you think of? And then once you give me a list, I can maybe help and add on, or I can choose some more. And especially if you have questions ... what questions do you have for me?"

### What we know that WAR can lean on (four looks plus the rest of PCF)

| What we know | Where from | What it means for WAR |
|---|---|---|
| VOE's credited jobs rank players and follow them (6 of 8 groups) | second look, F440-F443 | **Ranks are solved; sizes aren't.** A point of VOE-WAR is 0.04-0.57 points to the team |
| A plus-minus with a good prior recovers sizes; without one it can't | second look check 1 | Whatever we build, the prior does the work: build the best prior, let the data nudge it |
| Matched on the team's recent form, a QB's absence costs 3.1 points (0.059 EPA a play); the plain before-and-after understates it | F633 (D9) | **A knockout design that already worked**, for QBs. The form match is what check 5's placebo was missing |
| A QB is worth +4.6 points a game over the average backup start; the closing spread moves 0.65 per point of it | F184, F185 (qb-talent) | A QB WAR in points already exists, checked against the market |
| A starting lineman's absence costs +0.49 points of pressure; unannounced ones +0.85 | F500, F590 | Linemen have a knockout signal where they have no individual one |
| Pooled over three seasons, the plus-minus is the first lineman value that follows the man (r +0.25) | second look, I794 | Linemen need pooling, not a better model |
| Absences partly measure the team's form (the fake-date placebo is half the real slope) | second look check 5; fourth look | Every knockout needs a form control |
| A third of a team effect leaks into players in a plus-minus | second look check 3 | Top-down splitting avoids the leak; bottom-up fights it |
| Who takes a missing player's share is known (vacated-opportunity) | F100-F108 | The knockout's real counterfactual is **his actual backup**, not a "replacement level" |
| Players add nothing to a play's outcome once the team, situation and personnel are known (held out) | third look | Play-level models are closed with free data; seasons and games are where the signal is |
| Tails repeat only for named events; near-misses repeat twice as well as the tails | fourth look, I804 | Process stats (pressures, hits, deep targets) are steadier than results (F9, F22, F68 agree) |
| Bottom-up team forecasts lose to top-down (Elo plus team efficiency) at the game | F585 | A WAR that sums to the team should start from the team rating that wins, and split it down |
| The Elo's in-season learning forecasts the next game (+4.0%) | third look, I802 | A form control that updates every game is ready |

### Directions (unranked; Claude's odds that each gives sizes that pass a knockout and carry in 6+ groups)

| # | Direction | The method | What it leans on | Odds | Limits Claude sees |
|---|---|---|---|---|---|
| **D** | **Knockouts with a form control** (the CEO's) | Every absence of a regular, matched to the same team's games with the same recent form (F633's design, with the Elo as form); value = what the team loses, less what his backup brings. Players miss too few games for their own number, so the knockouts set **each group's scale** (points per unit of VOE) and VOE keeps the ranks | F633, F500, F590, I802, VOE | 35% | Absences aren't random (a player hurt for weeks before he sits; resting starters late); stars miss few games; the placebo must sit near zero first |
| **E** | **Depth-chart WAR** | Value over **his actual backup** on his team, not a league replacement level: (his VOE − the man who took his snaps) × his snaps; the knockout checks it | vacated-opportunity, participation, H227 | 30% | A great backup makes a starter "worth less" (true for that team, odd for a ranking); backups' values are noisy (few snaps) |
| **F** | **Top-down WAR** | Start from the team rating that forecasts (Elo plus unit efficiency), split it into units (pass and run, both sides), then into players by VOE shares. The books balance by construction; no team effect leaks | F585, check 3, check 7, I802 | 30% | The split inside a unit is only as good as VOE's shares; linemen still get only a unit share |
| **G** | **Process WAR** (soccer's expected goals) | Value players on the steadier process stats (pressures, hits, separation, deep targets, broken tackles, near-misses), and map process to points with a team-season fit | I804, F9, F22, F68, stabilization | 30% | Process stats are partly the scheme's (F18: rush share is the scheme's); FTN charting only from 2022 |
| **H** | **The market as a lab** | When a player is ruled out, how far does the closing spread sit from what the teams' ratings say? The market's price of each position, as a check on our sizes, never as the target | F185 (0.65 for QBs), odds_api, schedules' spread_line | 20% for non-QBs | History is closing spreads only (no look-ahead line); the market may barely price non-QBs; it's the consensus we want to beat |
| **I** | **Linemen as a unit, split** | A ridge over the five on the line, pooled over three seasons, on the line's pressure and stuff over expected, with knockouts (F500) as the size | I794, F10, F114, F500 | 25% | Five men who play every snap together can't be told apart; only injuries break them up |
| **J** | **Movers as two-sided knockouts** | A player who changes teams is an absence for one team and an arrival for the other; both changes, against form, must agree on his size | check 8, F442, F626 | 15% | QB changes moved the offense +0.04 per point; most values don't travel |

**Pairs that fit together:** D gives the sizes, E the counterfactual, F the totals; D + E + F is one design (team rating split down, each player's share checked by what is lost when he's out). G and I are alternatives for the positions D can't see (linemen, defensive backs).

**The tempting but bad one:** fit WAR so it matches contracts (OverTheCap's pay) or a public grade. Pay is the league's consensus, and a value tuned to agree with it can never tell us something the league doesn't know.

**Claude's questions for the CEO:**
1. **What should a WAR point mean** (a taste call): the points the team loses when he's out *this week* (so a starter with a good backup is worth less), or the points he adds over a freely available player (the same everywhere)? D and E answer the first; F and the current WAR the second.
2. **Which absences are clean knockouts** (a football call)? Suspensions, late-week scratches, a player hurt in the first quarter, a rested starter? Which ones would you trust most, and which least?
3. **May the market check our sizes** (direction H), knowing we mean to beat it?
4. **For linemen,** is a unit share enough (each lineman gets part of the line's value), or must each have his own number even if it's mostly noise?
5. **Leverage-weighted WAR (option B) stays off the list:** clutch failed every time we tested it (F3). Does that match your instinct, or do you want it back?

## The CEO's answers and pick for the fifth look (2026-12-14)

**The CEO, word for word:**

> "I think a war point means that this player contributes a certain amount of value that is obviously converted into a point to a team. And I think it should be standardized on that framing. I think a war point should be like, given all other conditions equal, this player adds 1 point to a team. And so that also means that some players, they could be worse. They could give negative points. If they're really bad, if they're not performing well, then they could give negative points. I think it's still very good to look at the actual backups, because a lot of times people say, well, running backs aren't very good. They're not very important to a team. And to me, I think one great way to test that would be, we'll just look at the starting running back. What's his average yards per carry? How many yards before contact does he get? How many yards to go does he usually have? What's the chance of passing plays during all of his carries? And then based on all those conditions, let's predict his rushing yards. And then once we predict his rushing yards, now we say, okay, based on all of his conditions, we have an expected rushing yards that he should have gotten. And he actually got 100 yards more than that. So we can say, based on those conditions, he got 100 yards more. And then we look at his backup. We do the same analysis. And we look at his backup and we say, oh, his backup got 200 yards more than he should have. Well, that's kind of weird. That means his backup is kind of better than the starter. He's gotten more yards based on his conditions. He just plays in more difficult conditions, And I would say that's a rare case. Obviously, I don't think a backup is usually going to be better than the starter, but it could, it's good to compare the starter against the backups because they're in the same condition. It's like a twin study, you're assuming these two players are the same, and they are, I shouldn't say that. Sorry. You assume their conditions are the same, but the players themselves are different. So it's like the opposite of it. It's like the inverse of a twin study, I should say. But it's like, the same along those ideas. And I think knockouts and absences, should all contribute to the idea. I think we could measure each of them. I think we could measure like how much does the value just on knockouts predict future, or how much does it carry? How much does the data from suspensions carry? I think all of those are going to carry the most. I think the least would carry a lot. I think late scratches is probably going to carry the least, because that's saying this player did something, to get them out. So they're either had a minor injury that was hurting them, and then their team took them off the starting list because it was, there's too much fatigue being built up, or maybe they have a bad chemistry and they were doing something off the field that isn't good, and that would also have like an effect on their play before that, because obviously you're doing something that's like this stale, stagnant kind of practice, this pattern, and like that's what I would see a leg scratch as. But like if you're hurt, that also isn't great too, because that means you were either pushing yourself really, really harder than you should have, or that you just aren't conditioned well, and so you got hurt. And I think that would have some sort of effect too, not just a great knockout. But I think suspensions are good. I think being hurt is good. Those are great ways to test. I think for Lyman, a share of his own value is enough, but I still want to push to get each lineman their own number. Even if it's mostly noise, I still think we should lean that way. I think getting a share of the line's entire ability is good, but I think if we have flags, that should help a lot. I mean, we can always incorporate flags as outcomes to help distinguish the offensive linemen between each other. I don't think leverage weighted war should necessarily stay off the list. I think we have found that clutch is pretty hard to replicate, or at least hard to show or hard to find a pattern. But that doesn't mean we can't learn from those past findings. Like we found that it doesn't work very well. Okay, well, let's just not do those same methodologies. Let's try a different method under the same principles and the same goals, and hopefully we can find something different. So I don't think it necessarily should be off the list, but it can be towards the end of the list for sure. Yeah, let's do D plus E plus F together."

**Decisions recorded:**
- **A WAR point:** with everything else equal, the points this player adds to a team. It can be negative. (Its zero, the average player or a replacement, is asked below.)
- **Each lineman gets his own number**, his share of the line plus his own flags, even if it is mostly noise; the reliability grade says how much.
- **Leverage-weighted WAR stays on the list, last,** by a method that differs from the clutch tests that failed (I809).
- **The fifth look is D + E + F together.**

**New hunches** (confidences asked; none is tested before the CEO gives them): **H243** (the inverse twin: a starter beats his own backup under the same conditions), **H244** (suspensions and injuries are clean knockouts, late scratches the least), **H245** (players play worse before a late scratch, and somewhat before an injury), **H246** (each lineman his own number; flags help). Claude's ideas beside them: **I806** (depth-chart value sizes absences), **I807** (suspensions pass the placebo), **I808** (top-down WAR's sizes), **I809** (leverage-weighted WAR, last).

## The fifth look: knockouts plus backups plus top-down (draft design, before the CEO's confidences)

**One design in three parts:** the team's rating sets the total (F), each player's share is what he does over his actual backup under the same conditions (E), and what the team loses when he's out checks that share (D).

1. **F, the total.** Each team-game's pregame rating (the Elo, I802, with unit efficiency) is split into four units: pass and run offense, pass and run defense. Each unit's points are split among its players by their credited value over expected (VOE's jobs) times their plays. The sum is the team by construction (check 7 passes by design).
2. **E, the inverse twin.** For every player, the same model of expected outcome is fit on earlier seasons for his job (a carry, a target, a dropback, a rush, a coverage snap). On the same team-season, his over-expected rate is set against his backup's (the player who took his snaps, from participation and vacated-opportunity). The gap times his plays is what he is worth to that team over his backup. H243 is the backs' test of this.
3. **D, the knockouts.** Every absence of a regular, sorted by kind: **injury** (Out or Doubtful on the final report, or on reserve), **suspension** (SUS on the weekly roster), **late scratch** (not listed Out, didn't play). Each is matched to his team's games at the same recent form (F633's design, with the Elo's pregame rating as form), and its fake-date placebo is subtracted. The cost per point of E's gap is the size check: about 1 if E is right.
4. **Linemen** (H246): each lineman's share of the line's three-season pooled value (split by who was on the field) plus his flags over expected, in points.
5. **The guards:** W37 (a planted back made 0.3 yards a carry better must come back in E's gap and in D's cost); check 4 (wrong side); the earlier-seasons refit (W27); fake dates per absence kind; carry at s against s+3 by the first look's rule.

**What we expect (W16):** like a sports doctor's return-to-play notes. The team rating is the patient's overall health, a player's share is one organ's job, and an absence shows what that organ was doing. We expect QBs to pass the knockout clearly (F633), backs and receivers to show small gaps over their backups, linemen to show only through absences, and the placebo to stay near zero for suspensions and not for late scratches.

**Claude's questions for the CEO:**
1. **Your confidence** in H243, H244, H245 and H246.
2. **WAR's zero:** is a 0 the average player at his position (so half the league is negative), or a freely available backup (so only the worst starters are negative)?
3. **A late scratch:** a regular not listed Out on the final report who then doesn't play. Should a coach's decision (a healthy scratch, a benching) count as a late scratch too, or stay apart?
4. **H246 is close to H234,** which failed (penalties made linemen's split halves worse). Keep it as worded, with flags as their own column in the lineman's number rather than mixed into his blocking?

## The fifth look's plan (written 2026-12-14, before any run)

**The CEO's confidences** (2026-12-14, word for word): "h243; 50%, h244; 20%, h245; 45%, h246; 50%". The CEO's other three questions (WAR's zero, a coach's scratch, H246's flags column) weren't answered, so Claude takes them as technical calls the CEO can veto: **both zeros are reported** (the average at his position and the replacement level); **coach's decisions stay apart** as their own kind (a regular inactive with no injury listing), and H244's late scratch is a regular listed Questionable (or with no listing) who then sits; **flags are their own column** in the lineman's number.

**Technical calls (Claude's, for the CEO's veto list):**
1. **The kinds of absence** (a regular: 60%+ of his unit's plays in his last 3 games, past week 3, missing a game of his team-season): **suspension** (SUS on that week's roster); **injury** (Out or Doubtful on the final report, or on reserve: RES, PUP); **late scratch** (listed Questionable, then sits); **coach's decision** (no listing, inactive or not on the field); the rest (not with the team and the like) are reported as other.
2. **E, value over his backup:** VOE's credited value a play (`rate_own`) for him against his backups', the play-weighted rate of the same team-season's group teammates who took more plays in the games he missed (where he missed none, the teammates in his group below him in plays). The gap times his plays a game is what the unit loses a game when he's out, in points.
3. **F, top-down:** each unit-season's EPA above the league average is split so it sums exactly: a player's rate = the unit's level a player-play plus his credited rate less the unit's play-weighted mean. F over replacement (the 25th percentile at 100-400 plays) is F's knockout prediction; F's absence prediction against his actual backup equals E's (the unit level cancels), so F is tested on carry and on the replacement version.
4. **D, the knockout test:** each team-game's unit EPA (points, sign by side), less its team-season mean, regressed on the summed predicted loss of its absent regulars (less its team-season mean) and the unit's form (mean EPA of its 3 previous games), slope in points lost per point predicted. One slope per kind and per group. **The placebo:** each absence moved to the game before, which he played; its slope is subtracted. Resampled by game.
5. **H243's carry model:** rushing yards of a designed run on the situation, shotgun, run gap and location, and men in the box (participation), linear, fit on earlier seasons (2016 on itself). nflverse's `xpass` is left out: it's fit on every season (W27) and the situation already carries it. **Data wall:** yards before contact per carry isn't free (PFR's is per game), so the model can't condition on it.
6. **H245's dip:** on offense's credited jobs only (QB dropbacks, targets, designed runs): EPA over expected a play (fit on earlier seasons) in his last 3 games before the absence against his season's rate without them. Defenders have no per-play credited value in free data, a data wall.
7. **H246's lineman number:** his share of the line = the line's EPA a play while he's on the field against his team-season's, pooled over his last three seasons, times his plays; plus his own accepted offensive flags (the `penalty_player_id`) over the group's rate, times a flag's cost (the mean EPA of those plays against the league's). Carry at s against s+3, OL only.
8. **W37:** for H243, the starter's carries planted +0.3 yards each must move the starter-wins share by about what the noise allows, and labels shuffled within team-season must give about 50%. For D, a fake predicted loss (shuffled across absences) must give a slope near zero.

**Expectations:**

| Check | Expected |
|---|---|
| H243, the starter wins | 58% of team-seasons (80% 50% to 66%) |
| E's knockout slope, all kinds pooled (I806) | 0.6 (80% 0.2 to 1.1), above VOE-WAR's |
| VOE-WAR's slope on the same absences | About 0.2 (the second look's 0.21) |
| F's slope over replacement (I808) | 0.45 (80% 0.1 to 0.9) |
| Placebo slopes | Suspensions near zero (I807); injuries about half their real slope (check 5) |
| By group | QBs clearly above zero (F633); backs and receivers small; linemen only as a unit |
| H244, injuries and suspensions minus late scratches | +0.2 (80% -0.3 to +0.6) |
| H245's dips | Late scratch -0.15 sd, injury -0.10 sd |
| H246, lineman repeat with flags against without | +0.07 (80% -0.02 to +0.15) |
| Suspensions of regulars, 2017-2024 | 60 to 120 |
| Shuffled predicted loss (W37 for D) | Slope near zero |

## After the fifth look: the CEO's answers and a new round of directions (2026-12-14)

**The CEO, word for word:**

> "Yeah, I think that the team slump before he sits story matches what I see in football. A lot of times a player will be playing worse and then they will get benched, or a lot of times they'll be playing worse and they'll get hurt. Probably because they were compensating for a minor injury, which became a major injury. I think I would trust a knockout inside of a game rather than a missed game, because with a missed game, you missed the entire matchup, the team versus team. Whereas if you look at a knockout within a game, you can see the team against the team based on the quarters or the half or before and after, like you say. I think awards points should stay as each player's own value, but we can definitely report the fifth reported beside it. I think we can explore some more of your earlier ideas. So you listed earlier the process war, like the soccer's expected goals, value players on steady process stats, and then grade them for each person and then convert them into points. That's similar to VOE, but I would want to still expand on VOE. I don't want to just replicate VOE. Can you think of any other methodologies that we can kind of explore to measure war? Like, do we try to smooth out some outcomes so that like we get rid of some noise? Because I know noise is a really big issue when we're on the play-to-play level. Should we try and look at opponent strength more and try and weight the values based on like opponent strength? You know, if you're going up against a really good opponent and you play poorly, that doesn't actually mean you are playing really bad. You're kind of playing average. I'm trying to think of some other ideas, but can you give me some questions so we can kind of find some good ideas to go down, some new directions to explore? Because I still feel like we're not totally settled on a really good methodology for the wins above replacement."

**Decisions recorded:**
- **WAR's points stay each player's own value;** the team-impact fifth (what his absence costs, about a fifth of his value in every design so far) is reported beside it.
- **In-game knockouts are trusted over missed games** (the same matchup before and after he leaves). Not yet a hunch: no confidence given.

**What VOE already does, so a new direction doesn't redo it:** each offensive play's EPA is already smoothed (replaced by its expectation given the parts credited to his job); defenders are already compared within their position group; three seasons are already pooled. VOE does **not** adjust for the opponent, split credit inside a play, age a player, or use process stats it doesn't credit (separation, time to throw, near misses).

**Directions (unranked; Claude's odds that each carries in 7+ groups or sizes a knockout better than VOE-WAR):**

| # | Direction | The method | What it leans on | Odds | Limits Claude sees |
|---|---|---|---|---|---|
| **K** | **In-game knockouts** | A starter who leaves mid-game: his unit's plays before against after, same game, same opponent, the score and clock controlled; the backup who came in is named by participation | F633, the fifth look's slump, participation | 30% | Leaving mid-game is rare for most positions; the game state changes after an injury (a team behind passes more); the injury play itself |
| **L** | **Opponent-adjusted WAR** (the CEO's) | Each play's expectation includes the opposing unit's strength, solved for both sides together (college football's adjusted ratings): a QB's bad day against the best defense counts as average | F320 (an opponent-adjusted team window tied raw), F588 | 20% | Over a season every team faces a similar mix; the adjustment may move few players |
| **M** | **True-talent WAR** (baseball's Marcel) | A player's value as a weighted mix of his last three seasons, pulled to his position by its stabilization point and aged by aging's curve: next season's WAR, not last season's | F443, I794, stabilization, aging | 40% | It's a forecast, not a record of what he did; rookies lean on the draft-slot prior |
| **N** | **Credit split inside a play** | A play's EPA shared among QB, receiver, line and coverage by how much each one's part moves its expected result (Shapley over the play's parts) | check 7 (offense credited 75%, defense 49%) | 20% | Needs a model of the play's parts that free data only half sees (no separation before 2016, no block wins) |
| **O** | **Process WAR, beyond VOE** (soccer's expected goals) | The steady things VOE doesn't use: targets earned and separation, pressures created and allowed, time to throw, near misses (I804), broken tackles, each over expected and turned into points by a team-season fit | I804, F9, F22, F119, NGS, FTN | 30% | Next Gen Stats and FTN cover only some seasons and players; process stats are partly the scheme's |
| **P** | **Luck stripped out** (the CEO's smoothing) | Beyond VOE's smoothing: the parts no player controls replaced by their averages (a fumble's bounce, a dropped interception, a field goal's leg on a drive), and each outcome weighted by how well it repeats | VOE's smoothing, I804, stabilization | 25% | Free data marks few luck events; weighting by repeat may just rebuild VOE |

**The tempting but bad one:** drop the positions that won't carry (linemen, coverage) from WAR. It makes the board look cleaner, but WAR must cover every position (the CEO, 2026-12-13), and the noisy positions are where a team's blind spots are.

**Claude's questions for the CEO** (football first, to find the hunches):
1. **On a completed pass, who earned it?** Split 100% between the QB, the receiver, the line and the coverage.
2. **Which part of a play is luck?** What happens on a field that no player controls, and should WAR ignore it?
3. **Opponents:** does a player play differently against a strong opponent, or only look worse? Should the adjustment be by the opposing unit, or the man across from him?
4. **What is WAR about:** what he did this season, or who he is (his true talent across seasons)?
5. **In-game knockouts:** your confidence that they size a player better than missed games?
6. **Which position's WAR do you trust least now,** and what would convince you?


## The CEO's answers to the six questions (2026-12-14)

**The CEO, word for word:**

> "Would it be possible to set up a reinforcement learning engine that learns to assign credit to the correct roles? The reinforcement engine would attribute credit of a play towards the players on the play based on the role coordinates. Then the output would be a sum of earned credit and we would measure the carry from team to team and season to season. I am not sure what part of a play is luck. We might have to revisit the leverage expert to enhance our luck rating for each play. I think opposing teams mostly only interact with the opposing group of specialty, so the cornerbacks only interact with the opposing wide receivers, and the quarterback is unique because they play differently based on the entire opposing defense. War is about the productivity within a season, however it should carry from season to season. I am 25% confident that in game knockouts are better than missed games. I trust the offensive line and the quarterbacks values of war the least. Mainly because they have such high rates of collinearity because they always play together. But I think we need to rely on proxy's of success outcomes."

**Decisions recorded:**
- **WAR measures productivity within a season, and must carry** from season to season and team to team (carry stays the test, not the target).
- **Opponents interact by matchup:** a group faces its opposite group (corners against receivers); the QB faces the whole defense. Recorded as hunch H248, confidence asked.
- **In-game knockouts beat missed games:** hunch H247, the CEO 25%.
- **Least trusted:** the offensive line and the QB, because they always play together (collinearity); lean on proxies of success outcomes.
- **Luck:** not known yet; the CEO suggests revisiting the leverage expert for a luck rating per play.

**Claude's read of the learned credit engine (the CEO's method, I810).** It can be built on free data, with three adjustments:
1. **Not reinforcement learning in the strict sense.** RL learns by acting; we only watch finished plays. What fits is RL's own answer to credit among teammates, *value decomposition* (multi-agent RL's VDN): a play's EPA is the sum of each player's learned share, each share a function of his role on the play and his skill, fit on all plays at once.
2. **"Role coordinates" are coarse in free data:** no x/y (no tracking). The roles we can see: position; each lineman's slot (LT, LG, C, RG, RT) from the weekly depth charts (2016 on, already in our nflverse download); each receiver's route and pressure on pass plays (participation, 2016 on, about all dropbacks); coverage type (2018 on); box count and rushers; run gap and location; pass depth and side.
3. **Trained on play outcomes, scored on carry.** Training the credit rule to maximize carry directly is the tempting but bad version: it learns to reward whatever is steady (snap counts, a QB's identity), not value. The shares must sum to the play's EPA (a budget), and carry is measured on seasons it never saw.

**What it can't fix:** five linemen who always play together can't be told apart by outcomes alone, by any method. Only variation separates them: substitutions (knockouts), the side of the run (a run through the left B gap leans on LT and LG), and proxies (flags, pressure on plays with a lineman's slot nearest the rush). That is the CEO's "proxies of success outcomes".

**Luck, Claude's view:** the leverage expert measures how much is at stake on a play, not how lucky it was. A luck rating can come from the engine itself: the part of a play's EPA no role explains, kept as luck only if it doesn't repeat for any player or team (I813).

**Sixth look options (the CEO picks; unranked):**

| | Option | Odds it carries in 7+ groups or beats VOE-WAR |
|---|---|---|
| **Q** | The learned credit engine (I810): shares by role, summed to WAR, carry at s against s+3 and across team changes | 20% |
| **R** | Matchup opponent adjustment (H248): receivers against the coverage they faced, QBs against the whole defense, linemen against the front | 20% |
| **S** | In-game knockouts (H247): starters who leave mid-game, before against after | 25% |
| **T** | Line and QB by proxies (I811, I812): lineman slot credit from run side and pressure; a QB's process numbers (time to throw, pressure-to-sack, throws over expected) | 30% |
| *bad* | Train the credit rule to maximize carry directly, with no budget: it would carry and mean nothing | |

## The sixth look: plan, technical calls and pass rules (2026-12-14, written before any run)

**The CEO, word for word:** "H248; 40%. Q first, then we can try the other one r,s, and t"

**Order:** Q, then R, S, T, run step to step.

**Q, the learned credit engine (I810).** Technical calls (Claude's):
- **Roles on each play** (about 34): QB on a dropback / on a run / as the rusher; RB, WR and TE as the target, as a non-target on a dropback, as the rusher, as a non-rusher on a run; OL on a dropback, on a run at his side of the gap (his weekly depth-chart slot: left runs LT and LG, middle LG, C and RG, right RG and RT), on a run away from it, or slot unknown; DL, LB and DB by pass or run and by whether the play names him (tackle, assist, pass defensed, sack, hit, interception, tackle for loss, forced fumble).
- **The model (value decomposition):** a play's EPA (less the season mean) = the sum over the 22 of (role baseline b_r + sign x w_r x his skill theta). Offense signs +1, defense -1. w (role weights) and b (role baselines) are fit on the 3 seasons before (2016 on itself, W27), by alternating ridge for theta (lambda 10,000, the first look's) and least squares for w, three rounds. Then each season's theta is fit by ridge with w and b fixed.
- **Earned credit (the CEO's design):** each player's credit on a play = b_r + w_r x theta, plus the play's leftover split across all 22 by |w_r|, so the credits sum to the play's EPA. A player-season's WAR rate = credit a play, centered by season and group.
- **Pass rule (I810, as logged):** it carries at s against s+3 (the first look's rule) in 7+ of 8 groups, and beats VOE-WAR's carry (VOE credited, centered) in QB and WR: the r difference on the same pairs, 90% interval (resampled by player) above zero.
- **Reported, unscored:** the skill part alone (b + w theta, no leftover); the learned role weights (football sanity: the QB's dropback weight should be the largest); split halves (odd against even weeks) for 2018 and 2022 as the noise ceiling.
- **W37:** plant +0.05 EPA a play on 30 random receivers' on-field plays in 2018; the engine must recover most of it in their skill part, and nothing with no plant. And w fixed at 1 (no learning) as the signal-free twin of the learning.
- **Expected (Claude):** carries in 6 of 8; QB r near VOE's, WR a little below; diff in QB +0.00 (80% -0.08 to +0.06). Learned weights: QB dropback largest, targets next, OL and coverage small.

**R, matchup opponents (H248, the CEO 40%).** Pass rule, written now: each play's EPA adjusted by the opposing unit's quality on the field (the mean of the on-field defenders' VOE values that season, by group: coverage = DBs, front = DL and LB, whole = all 11), with the adjustment's slope fit on earlier seasons. A receiver's value = his targets' adjusted EPA a target; a QB's = his dropbacks' adjusted EPA a dropback. **Holds if both:** (a) receivers (WR and TE pooled): coverage-adjusted carries better than whole-defense-adjusted, and (b) QBs: whole-defense-adjusted carries better than coverage-adjusted; each r difference at s against s+3 with its 90% interval (resampled by player) above zero. Claude's expected size: each difference +0.01 (80% -0.02 to +0.04).

**S, in-game knockouts (H247, the CEO 25%).** As H247's pass rule. Technical calls: a regular (60%+ of his unit's plays in his last 3 games and 60%+ before leaving) whose last play comes before the 4th quarter with 10+ of his unit's plays after; the unit's EPA a play after minus before, adjusted for win probability and score by a linear fit on earlier seasons; cost per point of his predicted loss (E, the fifth look's, over the backups who took his plays a play); placebo: the same split point in his full games. Compared with the fifth look's missed-game injury net slope (+0.07 a game, rescaled to a play).

**T, line and QB by proxies (I811, I812).** As logged. I811's run expectation is the fifth look's walk-forward linear fit for EPA on runs; slot credit = a lineman's runs toward his slot minus runs away, EPA over expected a run, 50+ runs each. I812's points: team-season offense EPA a dropback on the QB's time to throw, sacks per pressure and CPOE, fit on earlier seasons.


## After the sixth look: the CEO's restructure question (2026-12-14)

**The CEO, word for word:**

> "Can we restructure my credit engine? Is there a way to symbolically create a reinforcement learning engine? The rl engine doesn't make actions, instead it makes decisions on how to distribute credit. The engine should learn based on roles and situation and play calls that a given play outcome should be attributed positively to some players and negatively to others. But if you think that is a dead end, then how else can we restructure the data transformations to create a stable war value? What if we take a step back and review all of our findings and closed ideas and hunches? Is there any way we can create a causal loop with multiple assumptions to then measure the expectation against the observation? Do we have opportunity to create synthetic data?"

**Claude's read: the engine isn't a dead end, but Q built it the wrong way round.** Q gave every player his own skill number (theta) and let the roles scale it; one season can't support that, so theta shrank to nothing and the roles' averages became the credit (the planted check found 2-4%). The CEO's version is different and can work: **the engine is a policy whose decision is the split.** Its state is the play (roles, situation, the play call), its decision is how the play's EPA is divided among the 22 (positive to some, negative to others, summing to the play), and it has **no per-player numbers at all**. A player's WAR is simply the sum of what the policy gave him.

**The reward is the whole design.** Rewarding carry teaches it to pay for usage (the tempting but bad one, again). The reward that only skill can earn is **transfer**: when a player changes teams, the credit he earned at the old team should predict how his new team's unit changes, beyond what his usage predicts. A split that hands a receiver credit that was really his QB's will fail on every receiver who moves.

**Symbolic:** the policy is written as a few readable rules (for example: "on a completed pass, the receiver's share grows with yards after the catch and shrinks with the QB's throw over expected"), searched by evolution or policy gradient over a small grammar of role, situation and play-call terms. Few parameters keeps it stable (Q's 33 free weights didn't repeat), and the CEO can read and veto each rule.

**What we've learned that any WAR must reproduce (the review the CEO asked for):**
- Knockouts cost about **a fifth** of a player's value in every design (fourth and fifth looks); in-game exits about a third, not clear (S).
- Players **slump before** they sit (H245), and QBs pulled mid-game were having bad days (S).
- **Usage carries, one-season skill barely does** (Q); VOE's credited value carries in 6-7 of 8.
- Linemen: **flags are their only individual trait** (r +0.22, H246); the run side carries nothing (I811).
- **Opponents are noise at the season level** (F320, H248).
- Tails repeat only for named events; **near-misses repeat** better than the real thing (I804); volatility isn't a trait (H241).
- Roles tie positions (H238, I803); time to throw is a style (r +0.43, I812).

**Play calls in free data:** shotgun, no huddle, play action and pass depth and side (pbp, all seasons); offense formation, personnel, coverage type and man or zone (participation, coverage 2018 on); play action, RPO, screens and motion (FTN charting, 2022 on).

**Directions (unranked; the CEO picks):**

| | Direction | The method | Odds |
|---|---|---|---|
| **U** | **The credit policy** (the CEO's engine, restructured; I814) | A symbolic split rule over role, situation and play call, no per-player numbers; learned on the reward of transfer (movers' earned credit predicting their new unit's change beyond usage) | 20% |
| **V** | **A synthetic league** (I815) | Build a fake league from our findings: players with known true talent, positions that matter as much as we've measured, usage, luck, slumps and knockouts. Tune its assumptions until its observable numbers match the real ones (carry by group, split halves, the knockout fifth). Then score every WAR method on how well it finds the known truth. Physics calls this calibrating a simulator; statistics calls it approximate Bayesian computation | 50% that a matched league can be built; it's the test bench, not a WAR |
| **W** | **The causal loop** (I816) | One model of how talent becomes outcomes, with its assumptions written down (talent times usage, plus team, plus luck); each assumption predicts something we've measured (carry, the knockout fifth, the slump), and the model is kept only if its expectations match all the observations at once | 25% |
| **M** | True-talent WAR (from the earlier list) | Three seasons pooled, pulled toward the position by stabilization, aged | 40% |

**V is the bench for U, W and M:** it gives each the planted check at full scale (a whole league whose truth we know), so a method that can't find a known talent is cut before it meets real data.

**The tempting but bad one:** synthetic plays from a generative model (a GAN or diffusion model) trained on our own plays, to "add data". It learns only from the plays we have, so it adds no information; any WAR fit on it inherits the same wall, just hidden.

## The seventh look: plan, technical calls and pass rules (2026-12-14, written before any run)

**The CEO, word for word:** "Please run all of those three proposed methods"

**Order:** V (the bench) first, then W (the same simulator with the slump added), then U (trained on real plays, and scored on the bench too). One script: [`explore/seventh_look.py`](explore/seventh_look.py).

**Simple stats that can be computed the same way on real and synthetic plays:** QB = EPA a dropback as the passer; RB = EPA a carry; WR and TE = EPA a target (50+ events a season); OL, DL, LB, DB = on minus off (his unit's value a play with him on the field minus without; 100+ plays on and 50+ off). Each is measured two ways: split halves (odd against even weeks) and carry at s against s+3. Real intervals are 90%, resampled by player.

**V, the synthetic league (I815).** It keeps the real plays' skeleton (who was on the field, in which role, every situation) and replaces each play's EPA with: the sum over the 22 of sign x impact x talent, plus luck (the real EPA shuffled within the season, scaled so the total spread matches the real one). The parameters:
- **Talent:** normal with sd 1, carried between seasons at persistence rho_g.
- **Impact:** a_named[g] when the player is the passer, the rusher or the target; a_on[g] for every other play he's on.

They're tuned on a 6 x 5 grid (impact level against persistence), each group taking the cell nearest its real split-half r and carry r. **The knockout fifth (same on both):** the unit's game value (demeaned within team-season) on the absent offensive regulars' predicted loss (last season's simple stat over the 25th percentile, times his usual events a game), with form (the last 3 games) controlled. **Holds if,** with no slump: the tuned league's carry lands inside the real 90% interval in 6+ of 8 groups, and its knockout slope inside the real slope's 90% interval. Claude's expected: carry yes (it's what it's tuned on, but split halves and carry are tuned together, so they can conflict); the knockout slope higher than real (no slump).

**W, the causal loop (I816).** The same league, plus a slump: a regular's talent drops d sd on his plays in the 3 games before an absence (d in 0, 0.25, 0.5, 1). **The slump statistic (same on both):** offensive regulars' simple stat in the 3 games before an absence, against the rest of their season, in sd of the group. **Holds if** one d puts the slump statistic, the knockout slope and carry (6+ of 8 groups) all inside the real intervals at once. Claude's expected: a d near 0.25-0.5 matches the slump; the knockout slope then drops toward the real one.

**U, the credit policy (I814).**
- **The split:** each side's players split the play: offense players share +EPA and defense players share -EPA, each side's shares summing to 1. The shares are a softmax of a small rule: role terms (passer, target, rusher, lineman, other offense, named defender, DL, LB, DB) plus play-call and situation terms (pass or run, shotgun, a deep throw of 15+ air yards, third or fourth down).
- **Learning:** about 20 numbers, learned by a (1+10) evolution strategy over 30 generations.
- **The reward is transfer:** across team-season units, the change in the unit's value a play from s to s+1 is correlated with (arrivals' credit rate x their new share) minus (departures' credit rate x their old share). Learning uses the transitions 2016-17 to 2019-20; scoring uses 2020-21 to 2023-24.
- **Symbolic:** rules with |weight| under 0.1 are set to zero and the rest reported as rules.
- **Holds if** (I814, as logged): it carries in 7+ of 8 at s against s+3; it recovers 50%+ of planted talent in the synthetic league (the slope of its credit a play on the true contribution a play, all groups pooled); and its test-transfer r beats VOE's credited value, the difference's 90% interval (resampled by unit) above zero.
- **Claude's expected:** carries in 5-6; recovery 10-30% (a split spreads a player's effect over his side); transfer +0.03 over VOE (80% -0.05 to +0.10).

**The bench (unscored, reported):** on the tuned league, each method's r with the true talent by group: the simple stats, one-season ridge plus-minus, three seasons pooled (M's core) and U.

## The gate (2026-12-14): plan and pass rule, written before any run

**The CEO, word for word:** "I think war is mostly a board and story, but I still want it to support forecasting models. Please run the gate look now. You mentioned that only our footballs claims have held and that all of our method claims have failed. Can you give me some examples of new football claims that we can test for war? After you give your proposals for football claims, I will add my own. Is this a good strategy? You say that our methods fail so why not push more towards football claims to discover the best direction for war. I do not want to finish the brief of war if we can't even improve on voe by using it as an input. If we continue to find dead ends then we will have to park war with a brief that explains how to proceed with other experiments and findings so that we can reopen this project."

**Decisions recorded:**
- **WAR is mainly a board and a story, and must still support forecasting.**
- **The bar for a brief:** WAR must improve on VOE as an input. If the gate and the football claims keep finding dead ends, WAR is parked, with a brief that says how to reopen it.
- **Next:** football claims for WAR. Claude proposes some, then the CEO adds their own.

**The gate's design** (script [`explore/gate_look.py`](explore/gate_look.py)):
- **Gate WAR (per-group readers, from the bench):**
  - QB, RB, WR, TE: EPA a touch over the group's 25th percentile, times touches.
  - DB, LB: ridge plus-minus on three seasons pooled (the season and the two before).
  - OL, DL: one-season ridge plus-minus.
- **Rate and the roster projection:** a player's rate is his points over his plays on the field, centered by season and group. A unit's roster projection for season s+1 = the sum, over the players on it in s+1, of their season-s rate (any team) times their share of the unit's plays in s+1. Players with no season-s rate count as 0.
- **VOE's projection** is built the same way from VOE's credited rate; VOE-WAR v0's rate is reported too.
- **The target:** each unit's value a play in s+1 (offense EPA a play; defense minus EPA), with the unit's own value in s always in the model (the regression-to-the-mean trap held out). Transitions run 2016-17 to 2023-24.
- **Pass rule:** gate WAR's projection adds to [the unit's own last value + VOE's projection]. Its partial r, offense and defense pooled, has a 90% interval (resampled by team) above zero.
- **The outcome above it (W32), reported:** the team's next-season margin a game, on its own last margin plus VOE's offense and defense projections, with gate WAR's added.
- **W37:** a planted effect (the target given +0.3 sd of gate WAR's projection) must be found, and the projection shuffled across units must find nothing.
- **Claude's odds:** 25%. Expected partial r +0.05 (80% -0.05 to +0.15); margin about 0.


## Football claims for WAR (Claude's proposals, 2026-12-14; the CEO adds their own)

**Is leaning on football claims a good strategy?** Yes, with two guards:
- **The record backs it:** the CEO's football claims have held far more often than method choices (claims held 8 of 10 at the retros, methods 2 of 6), and in WAR the methods have mostly closed paths.
- **Guard 1:** claims the free data can't see fail 60-70% of the time (P28), so each gets a data-wall check, and the observable ones go first.
- **Guard 2:** a claim still needs a method, and it gets the simplest one that tests it, with the gate (does it improve on VOE as an input, given who plays) as its pays test.
- **A correction to my earlier line:** not every method failed. The test bench and the causal loop held, but before the gate none had beaten VOE on real data.

| # | Claim | In football terms | Data wall | Holds? | Pays at the gate? |
|---|---|---|---|---|---|
| I817 | **The QB is the offense** | a QB's value counts on every offensive snap (checks, protections, sacks avoided), not only his throws: his WAR should own most of what his offense does beyond its other players' credit | observable: QB changes, in-game and between seasons | 45% | 20% |
| I818 | **Coaches see talent before the stats do** | a player's share of his unit's chances (snaps, targets, carries), beyond what his role and the injuries around him explain, is a better read of his talent than what he did with them (I82's idea, made a WAR claim) | observable: participation and targets | 45% | 15% |
| I819 | **A receiver's value is partly his QB's** | when a receiver changes QBs, his EPA a target moves with the new QB's quality; only part of a receiver's production is his own | observable: receivers who change QBs (moves, injuries) | 55% | 10% |
| I820 | **Pass rushers are worth their pressures, not their sacks** | hits and pressures repeat and travel with the rusher; sacks are partly the QB's and the luck of the moment | partly observable: QB hits name the rusher; pressure isn't named; the stand-in is hits plus sacks | 50% | 10% |
| I821 | **The line's value shows when one of them is missing** | the starting five play as a unit; the line's value is how much worse it gets with a backup in, and the weakest starter matters most | observable: lineman absences and their backups (the fifth look's knockouts), sacks and run EPA | 35% | 10% |
| I822 | **A good corner is the throw that never comes** | a DB's value is in the targets his coverage prevents, not in what happens when he's targeted | partly observable: the coverage assignment isn't named; the stand-in is the targets to his position group's area when he's on the field against when he isn't | 30% | 5% |
| I823 | **Teams know what their players are worth** | contracts and draft capital carry talent that one season's production misses; a WAR with that prior reads talent better | observable: contracts and draft picks are in the nflverse download (a data addition to WAR needs the CEO's sign-off) | 40% | 15% |

**The tempting but bad one:** "great players play great in big moments". It feels true, but clutch tests have failed here before (F3, I809's warning): it's real in memory, and noise in the data.

## The CEO's football claims (2026-12-14), recorded before any test

**The CEO, word for word:** "I am 20% confident that because the qb is essentially the commander of the offense, that he will play better with players that he has a long history with. This will obviously have sampling bias, but I think the qb must trust their playmakers. I am 30% confident that opposing coaches change the usage of their players to counter the opposing team's start players. One example would be an island of coverage where no first reads are set towards a star cornerback. I am 40% confident that a receiver's performance value above his peers on his own team carries more than his own straight performance value. I am 70% confident that pass rushers can only show their talent when the rest of the defense holds their own weight. So, a weak coverage defense will look like a weak pass rush too. Pass rushers will truly distinguish themselves as good or terrible when they are given adequate time to reach the qb. I am 25% confident that run blocking performance carries between seasons/teams/changes when we use run location. I think that if we credit run epa to the side of the line that the run went towards then that value above the line's average will carry better for individual linemen. I wonder if we can estimate where cornerbacks are on the field by both past plays and routes where they are named the tackler and by process of elimination when there is a tackle by their team mate cornerback. What do you think of my hunches?"

| # | Claim | CEO | Claude | Data wall | Overlaps |
|---|---|---|---|---|---|
| H249 | A QB plays better with playmakers he has a long history with | 20% | 20% | observable (pairs from 2016) | I819 |
| H250 | Opposing coaches change usage to counter stars | 30% | 45% | partly: needs H254 for the corner's side | I822 |
| H251 | A receiver's value above his teammates carries more than his own | 40% | 35% | observable | I819 |
| H252 | Pass rushers show talent only when the coverage holds and they get time | 70% | 25% | partly: time to throw per play, hits and sacks name the rusher | I820; plain twin I824 (55%) |
| H253 | Run blocking carries when run EPA is credited to the run's side, over the line's average | 25% | 10% | observable | I811 (killed, r -0.01) |
| H254 | Corners' sides estimated from named plays and by elimination (a method) | 40% | 55% it works | partly | serves H250, I822 |

Pass rules are in each row of `HUNCHES.md`. Every claim's pays test is the same: improve on VOE as an input at the gate, given who plays, then the weekly gate with lineups known before each game (the gate's flag).

## The claims look, cheap half: plan, technical calls and pass rules (2026-12-14, written before any run)

**The CEO, word for word:** "H254; 40%. Can we start to test these now? Split them from cheapest against most expensive and then perform the cheap half of tests and hunches and then report their findings. After reporting the findings we will do the harder half."

**The split** (14 open claims; cost = new data work plus compute):

| Cheap half (now) | Why cheap | Hard half (next) | Why harder |
|---|---|---|---|
| H251 receiver over teammates | targets only | H252 rushers need coverage and time | per-play time to throw against rusher snaps, two conditions |
| H249 QB-receiver history | pairs from pbp | H254 corners' sides by elimination | a new estimator, its own planted check |
| H253 run side over the line's average | reuses I811's code | H250, side version | needs H254 |
| I819 a receiver's value is partly his QB's | targets and QB changes | I817 the QB is the offense | QB changes, in-game and between seasons |
| I820 pressures (hits) over sacks | hit and sack ids | I818 usage beyond role | needs a role expectation model |
| I824 coverage lifts the rush | gate DB values | I821 the line when one is missing | knockout machinery, linemen |
| H250, simple version: top receiver's share against a top corner | game targets | I822 the throw that never comes | needs H254; I823 contracts need a data sign-off |

The weekly gate (lineups known before each game) is in the hard half too.

**Technical calls:**
1. **Pays, the same for every reader claim:** the claim's reader for its group, turned into a roster projection like the gate's (last season's rate times next season's share), must add to the gate's best: partial r with the unit's next-season value, given its last value, VOE's projection **and gate WAR's projection**, 90% interval (resampled by team) above zero. Shares known before kickoff reported beside it. H249 and H250 aren't readers: H249's pays is tested only if it holds; H250's belongs to the weekly gate (hard half).
2. **H249's design:** within one pair, seasons together and the receiver's experience rise together, so the pair alone can't separate trust from aging. The slope is read with the receiver held (his fixed effect), a league-wide curve by years of experience, and his QB's quality that season (EPA a dropback on throws to others); seasons together reset when he changes QBs, which identifies it. Pairs: 20+ targets in the season; history counts from 2016.
3. **H250's top corner:** a CB (roster position) in the top tenth of CBs with 300+ plays by last season's gate DB value, on the field for half his defense's plays that game. The top receiver: the offense's leader in target share that season, his game share against his share in his other games; the defense's pass quality is its EPA a dropback allowed that season.
4. **Carry checks:** 200+ plays on the field both seasons; receivers at s against s+3 (H251), linemen s against s+3 (H253), rushers s to s+1 (I820, I824), as each row says.
5. **W37:** planted effects for H249 (a +0.05 EPA a target bonus per season together), H253 (+0.1 EPA on runs toward chosen linemen) and I819 (receivers' changes given a known share of the QB change).

**Pass rules and odds (holds; pays at the gate beyond gate WAR):**

| # | Holds if | Claude holds | Expected size (middle, 80%) | Claude pays |
|---|---|---|---|---|
| H251 | teammate-relative EPA a target carries better than raw at s against s+3 (r difference interval above zero); movers apart | 35% | +0.02 r (-0.04 to +0.08) | 10% |
| H249 | the seasons-together slope's interval (resampled by receiver) above zero | 20% | +0.01 EPA a target a season (-0.02 to +0.05) | 5% |
| H253 | side credit over the line's average carries at s against s+3, interval above zero, movers apart | 10% | +0.01 r (-0.05 to +0.07) | 3% |
| I819 | a receiver's change in EPA a target, when his main QB changes, rises with the change in QB quality: slope interval (resampled by receiver) above zero | 55% | r +0.2 (+0.05 to +0.35) | 10% |
| I820 | hits plus sacks a pass snap carries s to s+1 better than sacks a pass snap (r difference interval above zero) | 50% | +0.1 r (0 to +0.2) | 10% |
| I824 | a rusher's hits plus sacks a pass snap rises with his team's coverage quality, his own last rate held: slope interval (resampled by team) above zero | 55% | as in IDEAS.md | 10% |
| H250 (simple) | the top receiver's game share against a top-corner defense, less his usual share, defense's pass quality held: interval (resampled by defense) below zero | 45% | -1 point (-3 to +0.5) | (weekly gate) |

Pays expected size for any reader: partial r +0.02 (80% -0.04 to +0.08).


## The claims look, hard half: plan, technical calls and pass rules (2026-12-14, written before any run)

**The CEO, word for word:** "Start the hard second half please". H249, H251 and H253 closed as failed under W39 with that reply. The order is the one proposed: H252 and H254 first, then H250's side version, I817, I818, I821, I822, then the week-by-week gate. I823 waits for the CEO's sign-off on contract data.

**Technical calls:**
1. **H252, time to throw:** participation leaves it blank on about 97% of sacks (checked on 2023), so a sack counts as a long play (2.5s+): the sacks it is known for average 3.4s. Seasons where time to throw is missing are left out of (a) and reported.
2. **H252, coverage:** the team's coverage quality is I824's (last season's DB values on this season's DB shares); rusher-seasons split at its median by season.
3. **H254, the estimator:** a corner-season's left share = (his named plays on the offense's left + his teammate corners' named plays on the right) / all those named plays on the left or right. Named = solo tackle, assisted tackle, or pass defended, on throws with a pass_location. Corners: depth-chart CB. Starters: 400+ plays on the field.
4. **H250, side version:** a defense's top corner (as in the cheap half) with a side (H254's share 70%+) and an ordinary starting corner with a side are compared: the share of the offense's left-or-right throws that go to the corner's side that game, less that offense's season share to that side.
5. **I817:** the QB's projection is gate WAR's QB reader on his s+1 share; run EPA a play is the offense's on designed runs.
6. **I818, chances:** targets a route-play for WR and TE (on-field dropbacks), carries an on-field run for RB, centered by season, group and team (the team's own volume held).
7. **I821:** starters are a team-season's five linemen with the most plays; a starter is missing in a game his team played when he has no plays in it. Game EPA a play is held to its team-season mean (team-season fixed effects).
8. **I822:** a corner's side from H254; his avoidance = the share of the opponent's left-or-right throws to his side in his games, less 50%. If H254 fails, I822 is run on the plain stand-in in its row (targets to his group's area on and off the field) and says so.
9. **The week-by-week gate:** each game's unit value a play (offense EPA a play; defense minus it), 2017-2024. Base: the unit's last-season value, its season-to-date value before the game (last season's for week 1) and VOE's projection. Projections use last season's rates on the players who played that game (the lineup, which the inactive list fixes before kickoff), weighted by their share of the unit's plays in the team's earlier games that season (last season's share in week 1; 0 for a player with none). Partial r resampled by team.

**Pass rules and odds:**

| # | Holds if | Claude holds | Expected size (middle, 80%) | Claude pays |
|---|---|---|---|---|
| H252 | as its row: (a) long-play rate carries s to s+1 better than all-play rate; (b) carry better in the better-coverage half; both r differences' intervals above zero | 25% | +0.05 r (-0.05 to +0.15) | 10% |
| H254 | as its row: most outside starters 70%+ on one side, beating 19 shuffles of names within team and game, and a planted side recovered 80%+ | 55% | 60% of starters at 70%+ (40% to 75%) | (through H250 and I822) |
| H250 side | the top corner's side gets a smaller share than an ordinary corner's side: difference's interval (resampled by defense) below zero | 30% | -2 points (-6 to +1) | (weekly gate) |
| I817 | the QB's projection predicts the offense's next-season run EPA a play beyond its last run EPA and the RB and OL projections: partial r interval above zero | 45% | +0.10 (0 to +0.20) | 20%: the QB's projection beyond the gate's best, +0.03 (-0.04 to +0.10) |
| I818 | chances a snap at s predict EPA a chance at s+1 beyond EPA a chance at s: partial r interval (resampled by player) above zero | 45% | +0.05 (-0.02 to +0.12) | 15% |
| I821 | games missing a starting lineman have a lower offense EPA a play: interval below zero; the side bet: the weakest starter's value (the lowest of the five's gate OL values) adds beyond their mean | 35% | -0.02 EPA a play (-0.05 to +0.01) | 10%: the weakest-link projection beyond the gate's best |
| I822 | a corner's avoidance repeats s to s+1: carry r interval above zero | 30% | +0.10 (-0.05 to +0.25) | 5% |
| Weekly gate | gate WAR's projection adds to the base at the game level: partial r interval above zero; I820's rushers on defense reported the same way | 30% (gate WAR); 55% (I820) | +0.03 (-0.01 to +0.07); I820 +0.04 (0 to +0.08) | it is the pays test |

Pays for each reader claim is as in the cheap half: beyond the unit's last value, VOE's and gate WAR's projections, pre-kickoff shares reported.

## The agreed brief for the build (2026-12-14)

**The CEO, word for word:** "How can we combine everything we have learned to create a strong brief for the build? How can we utilize the good methods and avoid the pitfalls of the failed methods to form a strong war model? Do you have any more ideas for the build's work? So, yes you may write the build as long as we prioritize a build that displays a gain above voe."

**Status: agreed 2026-12-14.** Layer 1 expert. Cadence: retrospective (ratings, from participation) feeding in_season (weekly projections). **The priority (the CEO):** the build must show a gain above VOE; everything else comes after.

### The question
What is each player worth a play, in points (and wins), read in the way that best predicts his unit's next games, so that a unit's lineup sum adds to VOE as an input?

### What we expect (W16)
**A scouting report, not a box score.** Each position gets the reader that repeats best for it (raw results for QBs, plus-minus for the line and the secondary, hits for the rushers), like a scout who watches different things at different positions. Summed over who plays, it should add a little to VOE week by week (the exploration: +0.08 partial r on one game's EPA), most for offenses, and the rushers' hits should add again on defense. It should not beat VOE on receivers or backs (VOE already reads them well), and it should not add at the margin beside Elo (P31).

### What we learned: keep these
| Method | Why it stays | Where it was shown |
|---|---|---|
| **One reader per position group, picked on the synthetic league** (I815) | the bench ranks readers against known talent: raw results for QB and skill players, one-season plus-minus for OL and DL, three seasons pooled for LB and DB | seventh look |
| **The roster projection** (last season's rates times this lineup's shares) | the only design that has beaten VOE | the gate, the weekly gate |
| **The unit's own last value and its season to date always in the base** | it took out U's regression-to-the-mean "win" | seventh look, the gate |
| **Shares from earlier games only** | the season gate's +0.21 needed next season's playing time; the weekly +0.08 needs only the week's lineup | the gate's flag, the weekly gate |
| **Process over outcome** (I820) | hits-or-sacks repeat (r +0.71 against sacks' +0.53) and add beyond gate WAR (+0.03 a game, +0.17 a season pre-kickoff) | claims look |
| **The causal loop** (I816) | a check that the board's sizes are believable (slumps, knockouts), not an input | seventh look |
| **Odds first, planted checks on every null (W37), team-resampled intervals** | caught three bugs and two false wins in this exploration | throughout |

### Pitfalls: don't repeat these
1. **No learned credit split** (Q, U: I810, I814): weights were unstable and not football; one season's ridge shrinks skill to nothing.
2. **No regression-to-the-mean wins:** every comparison holds the unit's last value (U's +0.18 was that).
3. **No same-season playing time in a forecast** (the gate's flag).
4. **Don't strip the QB or teammates out of receivers** (H251, I819): it makes their numbers carry worse.
5. **No conditional readers** (H252, H238, H240): the plain parts carry the value.
6. **No opponent adjustment** (R, F320: it moves a player a twentieth of the spread), **no run-side lineman credit** (I811, H253), **no knockout sizing as an input** (S, H247), **no usage-as-talent** (I818).
7. **Participation is post-season** (DATA_SOURCES): the plus-minus ratings are retrospective priors only; live shares come from snap counts (I830).

### The design
- **Ratings (retrospective, once a season, from completed seasons):** per player, by group: QB raw EPA a dropback; RB, WR, TE EPA a touch over the group's 25th percentile times touches; OL and DL one-season ridge plus-minus; LB and DB three seasons pooled; DL and LB also hits-or-sacks a pass snap (I820). Each centered by season and group, in points a play.
- **Projections (in season, weekly, before kickoff):** for each unit and game, the sum over the expected lineup of last season's rating times the player's share of the unit's snaps in earlier games this season (last season's share in week 1; 0 with none). Snap counts for shares (I830); the lineup from the week's roster status (active players); the build checks the lineup rule against who actually played.
- **The board (the CEO's outputs):** points over replacement and wins (points / the points a win costs, fit on earlier team-seasons), a stabilization grade per player (plays / (plays + K)), and the special-teams gut check.

### The ladder (each rung must beat the one below at the weekly gate)
| Rung | What | Tests |
|---|---|---|
| 0 | VOE's projection (the baseline) | - |
| 1 | Gate WAR's projection | the main test |
| 2 | + I820's rushers | I820 |
| 3 | + in-season updating by stabilization | I826 |
| 4 | a learned blend per group (earlier seasons only) | I827 |
| 5 | + pressure plus-minus for the line | I825 |
| side | rookies' draft-slot prior (needs the CEO's yes), contracts (I823, needs the CEO's yes), leverage-weighted WAR last (I809), the margin above (I829) | |

### Tests
- **Success:** rung 1 adds to [the unit's last-season value, its season to date, VOE's projection] on each game's unit value a play, walk-forward over 2017-2024 (ratings from completed seasons only), partial r 90% interval (resampled by team) above zero, with lineups and shares known before kickoff. **W38: the bet's middle is a fifth of the exploration's size, +0.016 (80% -0.01 to +0.05).**
- **Reported beside it:** gains per season (W13); the earlier-seasons check (W14: 2017-2019 against 2020-2024); the yardstick (the crude forecaster's team yards gained and allowed); the margin beside Elo (W32, I829); W37 on the gate; the vault (2025) once, at the end.
- **Failure:** rung 1's interval includes zero in the walk-forward build. Then WAR is parked with a reopening brief (the CEO's rule), and the board ships as a story only if the CEO wants it.
- **No-noise target:** each game's unit EPA a play, against VOE's projection (the CEO approved the bar: "a gain above voe").

### Builds on
`voe` (the credited rates and VOE's projection), `context-live` and `context-retro` (expected points), `availability` (who is out), `qb-talent`, `line-play`, `dline-play` (their findings on what repeats), the exploration's scripts `explore/common.py`, `gate_look.py`, `claims_cheap.py`, `claims_hard.py`.

### The backlog this build runs (with odds, in IDEAS.md)
I820 (rung 2), I825, I826, I827, I828 (if the CEO says yes), I829, I830, I823 (if the CEO says yes), I809 (last). Every fitting open idea is listed in the build's report, run or not, with its reason.

### Time box
One build session; rungs 0-2 first (the priority gain), then 3-5 in order, the side rungs if time remains.

### The CEO's data sign-off (2026-12-14)
**The CEO, word for word:** "Yes I sign off on both" (draft slot for I828, contracts for I823).
- Both are already downloaded (`raw/nflverse/draft_picks`, `raw/nflverse/contracts`); no new source.
- **Point-in-time rule for the build:** a draft slot is known from its draft. The contracts table is today's snapshot (OverTheCap), so a forecast for season s uses only contracts signed before season s starts (year signed s-1 or earlier), and the build reports how many players' contracts are missing from the snapshot (cut or retired players), since a snapshot can hold survivors only. A contract rung that fails that check is reported and not shipped.
- I828 and I823 join the ladder's side rungs, after rung 5.


### The board when WAR and VOE disagree (the CEO, 2026-12-14)
**The CEO, word for word:** "Show both side by side". The board shows each player's WAR and VOE numbers side by side, with neither as the headline, and marks the players where the two disagree most, so the story says where each one sees something the other doesn't.
