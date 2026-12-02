# D-line play: how well a defense's front rushes the passer and stops the run

> **Status:** kickoff, 2026-11-30 (the CEO: "Let's build the counter part to the o line expert, the d-line play expert."). The usual way and two analogies are below, with what PCF already has. The CEO gave nine hunches the same day (H149-H157, below), with odds, and answered the readings (H157 closed untestable). Methods, the frame and pass rules are drafted below. Explored the same day (the CEO: "Yes please start the exploration, thank you!"; `EXPLORATION.md`, GO); The CEO closed H149-H156 as proposed and chose both, with the matchup first ("1a, 2c"). The build below was agreed the same day ("1a"); it runs in the build chat after line-play's and player-opportunity's builds, so rung 4 can read line-play's history (the CEO: "2a").

## Why now

- **It's line-play's other half.**
  - Line-play rates the offense's line: pressure allowed over expected, and yards before contact. Its build runs tonight.
  - To isolate the line, it took out the defense's side with a crude stand-in: the defense's season mean over expected, with the game left out.
  - A real rating of the defensive front replaces that stand-in. The two experts then meet in every game: the line against the front.
- **The front is rated only player by player.** Skill-over-expected found that pass rushers' pressures are the player's skill (F9: defensive linemen repeat 0.63 season to season, outside linebackers 0.72; movers keep 81% and 97%). Nothing yet rates the unit, or the run defense at all.
- **Experts above it need it:**
  - qb-talent already leans on the opponent (it pools a QB with the opponent's allowed rate);
  - team-strength combines the team experts;
  - game-script, the rushing board and the market's sack props all read the matchup.

## The usual way

- **Pass rush:**
  - **The team's pressure rate and sack rate,** adjusted for the situation and the opponent. Football Outsiders' adjusted sack rate is sacks per pass play, adjusted for down, distance and opponent.
  - **Win rates:** ESPN's pass-rush win rate, from tracking data, counts a rusher beating his block within 2.5 seconds.
  - **PFF's hand grades** per player, and pressures per pass-rush snap.
  - **Pressure with four rushers or fewer** is read as the front's own quality, since a blitz buys pressure with numbers.
- **Run defense:**
  - **Adjusted line yards** credit the line with the first yards of a run: losses count 120%, 0-4 yards 100%, 5-10 yards 50%, and nothing past that.
  - **Also:** stuff rate (runs stopped at or behind the line), power success, yards before contact allowed, and ESPN's run-stop win rate.
- **The player level:** PFF grades, pressures per rush, double-team rates for interior linemen, and run stops.
- **Professionals rate the front as a unit for team strength,** and the players apart for fantasy IDP and contracts.

## Two analogies

- **Strong-link and weak-link sports** (from *The Numbers Game*, Anderson and Sally).
  - Basketball is a strong-link game: the best player decides it. Soccer is weak-link: a team is as good as its worst player, because the mistake concedes.
  - **For us:** line-play found the offensive line adds up as its average, neither weakest nor strongest link. A pass rush may be strong-link: the first rusher to win makes the pressure, so the front could be its best man, or the max of its rushers. Run defense may be weak-link: a run finds the one gap a defender loses.
  - **The open questions:** which way does each half lean? Is the front's pressure its best rusher, its average, or something between?
- **Gravity** (basketball's word for a shooter who pulls two defenders).
  - A great shooter makes his teammates better without touching the ball, because the defense has to send help.
  - **For us:** an elite rusher draws double teams and chips. Do his line-mates' pressure rates rise when he's on the field, and fall when he's out?
  - **The open question:** is part of a star's value in his teammates' numbers? Vacated-opportunity's pair-specific extra (F100) is the offensive cousin.

## What we already have

**Data** (`docs/DATA_SOURCES.md` for the known-at rules):
- **Participation (2016-2024; known after the season only, rule m):**
  - the pressure flag on each dropback (empty on sacks before 2023, F34);
  - pass rushers, defenders in the box, the defense's personnel and coverage;
  - every defender on the field.
- **FTN charting (2022 on; 14 days after a game):** blitzers, pass rushers, and sacks that are the QB's fault.
- **PFR's weekly defense, per player (the Tuesday after the next week):** hurries, QB hits, sacks, pressures and times blitzed.
- **Play-by-play (at once):** sacks, QB hits, tackles for loss, run yards and the run's direction and gap.

**Experts and findings:**
- **skill-over-expected:** the trait table for DL, OLB and ILB, with shrink constants (F110).
  - Pass rushers' pressures are the player's (F9).
  - An outside linebacker's role, rusher or dropper, travels; within rushers, his pressure rate is mostly his new team's (F18, F49).
  - A defensive lineman's pressures forecast next season's sacks beyond his past sacks (F112).
  - An inside linebacker's pressures are his team's (F119).
- **roles-archetypes:** the defensive role table: rush per pass, tackles per snap, tackle depth.
- **line-play** (exploration; its build runs tonight):
  - the offensive line's pressure over expected is a team trait (0.38 season to season), and its previous 8 games take 86% of a game's room;
  - run blocking is a separate trait (0.44; r −0.03 with pressure);
  - linemen are their line;
  - the line adds up as its average.
- **qb-talent and context:**
  - what happens after a pressure is the QB's (F33, F40);
  - before the snap, a pressure is hard to call (F25: 4.2% of its squared error);
  - coverage helps the throw, not the rush (F26).
- **schemes-v2:** the defense's tendencies (how often it blitzes, how many it rushes).

**Rule m, as for line-play:** participation's pressure flag is known after the season only. An in-season rating would use sacks, QB hits and PFR's weekly pressures, with the participation rating as a prior from completed seasons.

## The CEO's hunches (2026-11-30, word for word)

> I am 70% confident that the dline's overall pressure rate is based on its top two players rather than its top player. This is because the offensive line can double block the best player. I am 60% confident that the rushing performance is based on the weakest link. I am 70% confident that pressure rate on plays that are not a blitz (5 or more rushers) are more consistent than pressure rate on blitz plays. I am 30% confident that there are interaction effects on blitzing plays. What I mean is that when accounting for the weakest link, the strongest link, and the role of the 5th blitzer predict sack rate and future pressure rate better than just pressure rate. I am 40% confident that sacks are just as dependent upon the opposing qb and offensive line than just the defensive line. I am 40% confident that pressure to sack ratio is not consistent past the 0.20 threshold. I am 30% confident that we can exclude sacks and pressures that occur below the 10th percentile of time to throw because those plays are blown coverages by the offensive line. This will increase consistency of pressure rate if we count those plays as non-pressures. Along the same lines, I am 60% confident that if we bin pressure rate by time to throw then those features are more consistent and predictively powerful than plain pressure rate. I am 40% confident that we can bin sack rate by time to throw bins.

Numbered H149-H157 in `HUNCHES.md`. Line-play's branch holds H137-H140 and player-opportunity's holds H142-H148, and neither is merged yet. Claude's odds are each for the claim as worded; the full rows hold the side bets.

| # | The claim | The CEO | Claude | Claude's size (middle, 80% range) |
|---|---|---|---|---|
| H149 | Pressure is the top two rushers, not the top one (the line doubles the best) | 70% | 60% | Next season's team pressure rate: +4 points of variance explained (−2 to +10). Side, gravity (the second rusher does better when the star plays): 45% |
| H150 | Run defense is the weakest link | 60% | 25% | −2 points against the front's average (−8 to +4) |
| H151 | Non-blitz pressure (under 5 rushers) is more consistent than blitz pressure | 70% | 80% | Season-to-season r higher by 0.15 (+0.03 to +0.30). On equal samples: 50% |
| H152 | On blitzes, the weakest link, the strongest link and the fifth rusher's role interact, and beat pressure rate on sack rate and future pressure | 30% | 15% | +0.5% of next season's pressure-rate error (−1% to +2%) |
| H153 | A sack is as much the opposing QB's and line's as the front's | 40% | 75% | The offense's share of explained variance: 60% (45% to 75%) |
| H154 | Sacks per pressure don't repeat past 0.20 (per player, the CEO's reading) | 40% | 75% | Rushers over 0.20 keep a fifth of their excess (none to 45%) |
| H155 | Pressures faster than the 10th percentile of time to throw are the line's blown assignments; dropping them makes pressure rate more consistent | 30% | 20% | Season-to-season r: −0.02 (−0.06 to +0.03) |
| H156 | Pressure rate binned by time to throw is more consistent and more predictive | 60% | 35% | +1.5% of next season's pressure-rate error (−2% to +5%). More consistent alone: 45% |
| H157 | Sack rate can be binned by time to throw | 40% | 15% | Closed untested by the CEO ("close it as untestable") |

### Claude's reading: assumptions, limits, and what the data allows

**The data, checked 2026-11-30 (dropbacks, 2016-2024):**
- **Time to throw** (participation) is on about 95% of dropbacks that aren't sacks. It's **blank on sacks**: on every sack before 2023, and on 97-98% of them in 2023-24.
  - Its median is 2.55 seconds; the 10th percentile is 1.67 and the 90th is 3.91.
  - It's known after the season only (rule m), so every time-to-throw rating is retrospective: a prior from completed seasons.
- **The number of rushers** (participation) is on 96-99% of dropbacks from 2016, sacks included, so a blitz (5 or more) can be told on every season. FTN's count of blitzers starts in 2022.
- **The pressure flag** is on every dropback that isn't a sack; on sacks it's blank before 2023 (F34), and a sack counts as a pressure.
- **Each player's pressures** come from PFR's weekly defense from 2018 (pressures, hurries, QB hits, sacks, times blitzed).
  - What isn't there: who rushed on a play, each player's pass-rush snaps (his defensive snaps stand in), and double teams.
  - So "top two" and "weakest link" are built from the players' earlier rates. Who rushed on a play isn't recorded.

**By hunch:**
- **H149:** fair and testable from 2018. The claim is about the forecast; the reason given (the double team) is gravity, tested as a side bet.
- **H150:** the hard part is a player's run-defense skill. Free data has tackles, missed tackles, tackle depth and run stops, but not who held his gap. Line-play found the offensive line adds up as its average, which is why Claude's odds are low.
- **H151:** a blitz is the smaller share of dropbacks, so non-blitz pressure would look more consistent from sample size alone. The fair test also cuts both to the same number of dropbacks; both are reported.
- **H152:** the fifth rusher isn't named. His role comes from who was on the field (an inside linebacker or a defensive back with a high rush rate in roles-archetypes).
- **H153:** the offense, QB and line together, carrying at least as much of a game's sack rate as the defense (the CEO's reading). It's a split of the variance between the two sides (a crossed random-effects model).
- **H154:** sacks per pressure, per player (the CEO's reading).
- **H155 and H157:** a sack has no time to throw, so fast sacks can't be dropped, and sack rate can't be binned directly. H155 is tested on the fast pressures on throws only. H157 needs a stand-in or a rewording (the CEO's call).
- **H156:** time to throw is partly caused by the pressure (a pressured QB throws early, or holds and scrambles), and the QB's style sets much of it. The bins are also a form of pressure over expected, which is what line-play rates.

**Asked of the CEO:** a size for each hunch, the readings of H153 and H154, and what to do with H157 (answered below).

### The CEO's answers (2026-11-30)

> I will not give sizes for hunches from now on, just the confidence. 2; the offense counts at least as much. 3; per player. 4; close it as untestable.

- **No sizes for hunches** from now on, only the CEO's confidence. Claude still writes a size beside each hunch. This is written into the charter ("Every bet states its odds first").
- **H153** is read as the offense, QB and line together, counting at least as much as the defense.
- **H154** is per player: a rusher's sacks per pressure, from PFR's weekly defense (2018 on). Claude's odds for that reading are 75% (it was 70% for the team reading), set before any test. Size: rushers over 0.20 keep about a fifth of their excess the next season (80% between none and 45%).
- **H157 is closed as untestable** on free data (a sack has no time to throw). Real? unclear; Pays? not tested.

## Methods (one exploratory)

All seasons 2016-2024, with player pressures from 2018 (PFR). 2025 stays closed (the vault).

**The targets:**
- **Pass rush:** a defense's pressure rate and sack rate per dropback, next game and next season.
- **Run defense:** yards before contact allowed per carry (PFR's rushing, summed over the opponent's runners) and stuff rate (runs for no gain or a loss, from play-by-play), next game and next season.

**The methods:**

1. **Consistency of the splits (simple; H151, H154, H155, H156).** Run with `pcf.validation.consistency`: season to season, and split halves within a season. Each split is then scored on next season's plain pressure rate.
   - **The blitz split (H151):** a team's pressure rate on non-blitz dropbacks (under 5 rushers) and on blitzes (5 or more), as drawn, then with both cut to the same number of dropbacks.
   - **Sacks per pressure (H154):** per player, for rushers with at least 20 pressures in a season, above and below 0.20.
   - **Fast pressures dropped (H155):** pressures on throws under 1.67 seconds (the 10th percentile) counted as non-pressures.
   - **Time-to-throw bins (H156):** pressure rate in four bins (the quartiles of time to throw), combined with weights fit inside the folds.
2. **The links (simple; H149, H150).** Each front's players come from the game's defensive snap counts. Each player's earlier rates:
   - **pass rush:** pressures per defensive snap, last season, pulled toward the position mean (the shrink constants from skill-over-expected, F110);
   - **run defense:** tackles per snap, tackle depth (roles-archetypes) and missed tackles.

   The front's rating is then compared as its top one, its top two, its average and its weakest, on next game's and next season's team rates.

   **The side bet (gravity):** in games the top rusher misses, the second rusher's pressures per snap against his games beside the star, using the missing-starter design from player-opportunity.
3. **The power mean (exploratory; H149, H150).** A front's rating is the power mean of its players' rates: (mean of rate^p)^(1/p).
   - **One number answers the strong-link question:** p = 1 is the average; a large p leans to the best; a negative p to the weakest.
   - p is fit inside the folds, separately for the pass rush and the run defense, with a bootstrap interval.
   - **It assumes** one shape for every front; **it costs** minutes.
   - **It shows** where between the top one and the top two the pass rush sits, and whether run defense is weak-link or average.
4. **Who owns the sack (H153).** A crossed random-effects model per game: sack rate and pressure rate on the offense's team-season (QB and line together), the defense's team-season and the situation. Each side's share of the variance comes with team-season bootstrap intervals. Pressure rate runs beside it as the contrast: the defense should own more of the pressure than of the sack.
5. **Blitz interactions (H152).** On blitz dropbacks only:
   - **the inputs:** the front's weakest and strongest rusher, and the fifth rusher's role (the non-lineman on the field with the highest rush rate in roles-archetypes), with their pairwise products;
   - **the fit:** a lasso inside the folds;
   - **the comparison:** against the front's pressure rate alone, on next game's sack rate and pressure rate.

**Rule m:** time to throw, the rusher count and on-field lists are retrospective. Everything built from them enters an in-season model only from completed seasons, as a prior. PFR's weekly pressures, the snap counts and play-by-play are known in season.

## What we expect (the frame)

**A chess clock.** Every dropback starts the QB's clock.
- **The front's job** is to run his clock down before he finds a man: that's pressure, and it's mostly the front's.
- **What happens when the clock runs out** (a sack, a throwaway, a scramble) is mostly the QB's, and partly his line's.
- **How the front runs the clock down:**
  - its best two rushers win early;
  - the scheme adds attackers (the blitz) for a price;
  - the run defense is a different game on the same board.
- **How it sits with the other experts:**
  - **line-play** is the other player at this board; the two meet in every game;
  - **skill-over-expected** rates each piece;
  - **qb-talent** owns what the QB does when the clock runs out;
  - **schemes-v2** says how often the defense adds attackers.
- **It shouldn't redo** the players' traits or the QB's sack habit. It reads them.

**The few results we expect, in plain units:**
- **The blitz split:** non-blitz pressure repeats season to season about 0.15 higher than blitz pressure as drawn, and about the same on equal samples.
- **The sack's owner:** the offense owns at least as much of a game's sack rate as the defense (about 60%), and the defense owns more of the pressure rate.
- **The links:** the pass rush leans to its best rushers (p above 1, nearer the top two than the top one); run defense sits near its average.
- **Sacks per pressure:** a rusher's ratio regresses most of the way to the mean.
- **Time to throw:** dropping fast pressures and binning by time to throw tie plain pressure rate.

## Pass rules (written before any test)

Gains are in percent of the simple baseline's squared error, with team-season bootstrap intervals. "Above zero" means the interval's low end is above zero.

| # | Held if | Pays if |
|---|---|---|
| H149 | The top two's mean beats the top one on next season's team pressure rate, above zero | The top two add to next game's pressure rate beside the front's own last-8 rate, above zero |
| H150 | The weakest link beats the average on next season's yards before contact allowed or stuff rate, above zero, and loses on neither | The weakest link adds to next game's run defense beside the team's last-8 rate, above zero |
| H151 | Non-blitz pressure's season-to-season r beats blitz pressure's, with the difference above zero, as drawn (equal samples reported beside it) | The two rates apart beat plain pressure rate on next season's pressure rate, above zero |
| H152 | The interaction model beats pressure rate alone on next game's sack rate or pressure rate on blitzes, above zero, and beats 19 shuffled copies | The same gain, on all dropbacks |
| H153 | The offense's share of sack-rate variance minus the defense's share has an interval that doesn't sit below zero | The opposing offense's sack rate adds to a defense's next-game sack rate beside its own, above zero |
| H154 | For rushers above 0.20, the season-to-season slope of sacks per pressure has an interval that includes zero (or sits below the slope under 0.20) | Treating the excess over 0.20 as noise beats the plain ratio on next season's sacks, above zero |
| H155 | Dropping fast pressures raises the season-to-season r of team pressure rate, difference above zero | The trimmed rate beats the plain rate on next season's plain pressure rate, above zero |
| H156 | The binned rates are both more consistent (r difference above zero) and more predictive (next season's pressure rate, above zero) | The predictive half alone |

**First, the noise ceiling:**
- what a hindsight oracle (the team-season's own final rate) would remove from next game's pressure rate, sack rate and yards before contact allowed;
- the split-half repeat of each;
- the fits' own noise across seeds and row order.

**The obvious-input check:** each new input sits beside the front's own recent rate (last 8 games), the input most likely to carry it already, and beside the opponent line's rate.

## The exploration's verdicts (closed by the CEO, 2026-11-30: "1a")

- **H149 held:** the top two beat the top one (+3.4%), and gravity is real (the second rusher loses a fifth of his pressures without the star). But the front sits near its rushers' average (the power mean's p is about 2), and the average pays more.
- **H150 failed:** the weakest link never beats the average. Real? unclear: free data's player run measures are too weak to see links.
- **H151 failed:** blitz pressure repeats as much, and within a season more.
- **H152 failed:** the interactions tie and don't beat the shuffled copies.
- **H153 held:** the offense owns 81% of sack rate and 71% of pressure rate. Next game, the opponent's last 8 adds +4.7% and +6.3% beside the defense's own.
- **H154 failed as worded:** 0.20 sits below PFR's league ratio (0.271). The ratio barely repeats anywhere, so it's pulled to the league.
- **H155 failed:** fast pressures are 1.3% of all, and dropping them changes nothing.
- **H156 held in part:** binning by time to throw steadies pressure on throws, but it ties the plain rate with sacks. It's a retrospective prior only.

**The CEO's direction (2026-11-30: "2c"):** both, with the matchup first. The expert is the front's half of every game's line-against-front matchup, and its own rating, adjusted for the opponent, comes out of that.

## The build (agreed 2026-11-30: "1a")

**The question:** in each game, how does a defense's front meet the offense across from it? The answer is the matchup's pressure rate, sack rate and stuff rate, as a mean and a range, plus the front's own ratings, adjusted for the offenses it faced, for every expert above it.

**The terms:**
- **The matchup forecast:** the league's rate + the offense's effect + the defense's effect, for a game's dropbacks (or designed runs), over the situation (season × down × distance × shotgun). It's the additive fit from H153, run forward.
- **The front's pass rating (`front_pass`):** the defense's effect on pressure a dropback, from the additive fit over its previous games, pulled by a constant fit with `pcf.validation.stabilize`. Opponent-adjusted by construction (I260).
- **The front's run rating (`front_run`):** the same for stuffs a designed run, and for yards before contact allowed a carry (PFR, 2018 on).
- **The expected front:** the previous game's regulars (40%+ of the defensive snaps). It stands in before kickoff, as line-play's expected five does.
- **The rushers' average:** the snap-weighted mean of the expected front's pulled pressures per pass snap (PFR, previous seasons and this season to date).
- **The star out:** the front's top rusher (by that average's inputs) is missing from the expected front (I261, gravity).

**Timing (rule m), the same as line-play's:**
- Participation's pressure flag is known after the season only, so it can't drive the in-season rating.
- **The in-season rating** uses what's known live:
  - play-by-play's sacks and QB hits, at once;
  - the stuff rate, at once;
  - PFR's weekly pressures (the opposing passers' `pfr_pass_times_pressured`, and each rusher's `pfr_def_def_pressures`), known the Tuesday after the following week;
  - PFR's yards before contact, with the same lag.
- **The retrospective rating** (participation's flag, and the time-to-throw bins of H156 as a variant) is made between seasons. It feeds the in-season rating only from completed seasons, as a prior.
- **Two registry ids if needed:** if the two cadences need them, the build splits them (a technical call, logged), as line-play may.
- **Both live inputs are tried,** as for line-play: sacks and QB hits alone (the simpler rung, back to 2006), and with PFR's pressures. PFR ships only if it clears sacks and hits; the tie goes to sacks and hits.
- **The build's first check:** how well the live stand-in agrees with participation's pressure, per team-season.

**The ladder** (rule k; the tie goes to the simpler rung, named first):
0. The league's rate in the situation.
1. **The matchup:** the offense's own opponent-adjusted effect + the defense's, both from previous games and pulled. Pass and run are separate (they share no input).
   - **I260's test:** the adjusted defense effect against the defense's raw last 8, both beside the offense's.
   - **I32's test, in part:** the pass and run pulls are fit apart (does pass defense need more pull than run defense?). I32 stays homed in night batch N5 for team-efficiency's version.
2. Rung 1 plus last completed season's retrospective rating as the prior. It should matter most in weeks 1-4. H156's time-binned rate is tried as the prior's variant; the tie goes to the plain rate.
3. Rung 2 plus the expected front's rushers' average and the star out (I261).
   - **The exploratory variant:** the power mean with p fit inside the folds. The tie goes to the plain average.
   - **Not re-run:** no weakest link for the run front, and no blitz interactions (closed in the exploration).
4. **The offense's side from line-play's and qb-talent's saved histories** in place of the offense's own effect, if those histories exist when this build runs (rule e). The tie goes to rung 3's own offense effect.
5. Trees, only if rung 4 (or rung 3) beats the rung below.

**Sacks:** the matchup's pressure rate × the QB's conversion. The conversion is the QB's (F33, F40; qb-talent owns it). A rusher's sacks per pressure is pulled to the league (H154), not capped.

**Targets and horizons:**
- **Next game first** (the matchup): the matchup's pressure rate, sack rate and stuff rate.
- **The front's own ratings:** also on rest of season and next season, as line-play's are. Run defense's game-level room is the largest (10% of a game's stuff error), so next game counts for it too.

**The tests:**
- **The expert's bar:** the defense's side beats 19 shuffled copies (its values shuffled among defenses in the same week) on next game's rates, beside the offense's side, and adds no noise (range score).
- **Ranges:** 80% ranges cover 75-85% of team-games on the test seasons.
- **Gains per season (W13)** are saved for every rung and input.
- **The earlier-seasons check (W14):** the sacks-and-hits version and the stuff rate are scored on 2006-2015. A rung that reverses there (its interval below zero) blocks shipping; a tie is reported.
- **Downstream:** the front's ratings and the matchup on the yardstick's passing board (the opposing QB's yards) and rushing board, next game, through `score_input` with 19 copies, beside participation (and beside line-play's ratings if they exist).
- **Leakage:** the stacked checks. Every input is known by its known-at rule, and the expected front is the previous game's.
- **The vault (2025) stays closed.**

**Outputs,** per team and game, with ranges (mean, q10-q90), in season and between seasons:
- `front_pass` and `front_run` (the defense's effects);
- the matchup's forecast pressure, sack and stuff rates for that game;
- the rushers' average and the star-out flag, as columns.

They're saved as walk-forward histories in the standard schema (rule e).

**It feeds:**
- line-play, in place of its crude defense stand-in;
- qb-talent (the front he faces);
- context's pressure expectation;
- team-efficiency, Elo and game script;
- the market's sack props;
- the rushing board and skill-over-expected's backs (stuffs and yards before contact).

**The backlog in this build:**
- I260 (rung 1) and I261 (rung 3);
- I32 in part (rung 1's pulls);
- I81 is touched by rung 3's star out, and stays in night batch N8 for its own design.

**When:** in the build chat, after line-play's and player-opportunity's builds, so rung 4 can read line-play's history (the CEO, 2026-11-30: "2a"). Order: line-play, then player-opportunity, then dline-play.

## The build's odds (Claude, 2026-11-30, before any build result)

Sizes are a middle and an 80% range (W15). Methods on the same data get a low end below zero, and new information gets a high end at least twice its middle (W19).

| # | Bet | Odds | Size |
|---|---|---|---|
| B1 | The defense's side beats 19 copies on next game's pressure rate, beside the offense's side | 70% | +0.8% of the offense-only forecast's squared error (80% +0.1% to +2.0%) |
| B2 | I260: the adjusted defense effect beats the raw last 8, beside the offense's | 65% | +0.4% (80% −0.2% to +1.2%) |
| B3 | The live stand-in (sacks and QB hits) agrees with participation's pressure at r 0.7+ per team-season | 55% | r about 0.72 (80% 0.50 to 0.88) |
| B4 | Rung 2 (last season's prior) clears rung 1 on weeks 1-4 | 55% | +1.5% of weeks 1-4's error (80% −1% to +5%) |
| B5 | Rung 3 (the rushers' average and the star out) clears rung 2 on next game's pressure rate | 45% | +0.3% (80% −0.2% to +0.9%) |
| B6 | The power mean (p fit) beats the plain average in rung 3 | 25% | +0.1% (80% −0.3% to +0.4%) |
| B7 | Rung 4 (line-play's and qb-talent's histories) clears rung 3's own offense effect | 40% | +0.3% (80% −0.3% to +1.0%) |
| B8 | The run rating beats its copies on next game's stuff rate | 80% | +3% of the league average's squared error (80% +1% to +6%) |
| B9 | The front's ratings count on the passing-yards board (next game) | 30% | +0.2% (80% −0.3% to +0.8%) |
| B10 | The same on the rushing-yards board | 35% | +0.2% (80% −0.3% to +0.8%) |
| B11 | A rung reverses on 2006-2015 (W14's block) | 10% | |
