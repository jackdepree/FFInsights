# qb-talent: the exploration

> **Status:** run 2026-11-27, GO (Results, at the end). Pre-registered 2026-11-27 (commit 7ea85e4), before any run (the CEO: "I love all three models please test them. Yes next epa per dropback is a great target. Yes pre register the exploration and run it in this session."). The designs, pass rules and odds below are committed before the scripts run; the results go under "Results", below them, and nothing above that line changes after the run.

**What we expect** is in `BRIEF.md` ("What we expect": FIP for quarterbacks). The results explain in detail only what goes against it.

## The window and the data (technical calls, for veto)

1. **The years:** 2016-2024, regular season; 2025 stays the vault. A stat that starts later is screened on its own years: PFR (bad throws, drops, pressures) and coverage from 2018; FTN's charting 2022-2024.
2. **A dropback** is nflverse's `qb_dropback == 1`, credited to `id` (the dropback's QB, scrambles included), with kneels and spikes out.
3. **The situation's expectation for EPA:** no context-live edition forecasts EPA, so a dropback's EPA is read over the same season's league mean EPA of dropbacks in its cell: down × distance (1-2, 3-6, 7-10, 11+) × field (own 1-19, own 20-49, opponent 49-21, the red zone) × the score (trailing by 9+, within 8, leading by 9+). CPOE is nflverse's own (the throw's situation), on attempts with a value.
4. **Floors:** a QB season counts with 200+ dropbacks (100+ as the second reading); a QB game with 15+ dropbacks.
5. **Movers:** a QB whose main team (most dropbacks) differs between season s and s+1. 33 at the 200 floor.

## The noise ceiling (first)

- **Split halves:** each 200+ QB season's EPA per dropback (over the situation) and CPOE in odd games against even games, stepped up to a full season (Spearman-Brown), with a 90% interval.
- **The hindsight oracle:** the target season's own reliability is the most of its spread any forecast can remove. Last season's rate alone removes about its squared repeat.
- **The fitting noise:** method 1's lasso refit with 20 seeds and shuffled row order; the spread of its gain.

## The target and the scoring (all three methods)

- **The target:** his season-t EPA per dropback over the situation, for QBs with 200+ dropbacks in t-1 and t, for t = 2018-2024 (2016-2017 only fit).
- **Walk-forward:** every fit (k, slopes, lasso, factor weights, item difficulties, loadings) uses seasons before t only.
- **The baseline:** his pulled EPA per dropback from t-1 (stabilization's shrink with k fit on earlier seasons, then the second pull's slope from earlier pairs).
- **The score:** dropback-weighted squared error. The gain is 1 - model / baseline, with a 90% interval from resampling QB pairs (2,000 draws). **"Beats" means the interval is above 0**; a tie goes to the baseline (rule k).
- **The obvious-input check:** every gain is also read against a baseline that adds his pulled CPOE and sack rate.

## Method 1: the two-domain screen (the CEO's method)

**The stats** (each a rate per QB game and per QB season, with its denominator; about 30):
- **Choices:** sack rate; scramble rate; time to throw (participation); intended depth (air yards an attempt); past the sticks (air yards at least the distance); deep (20+ air yards); NGS aggressiveness and air yards to the sticks; FTN throwaways, out of the pocket, first read, checkdowns, QB-fault sacks.
- **The throw:** CPOE (nflverse); NGS CPOE; completion rate; interception rate; PFR bad throws; FTN catchable and interception-worthy.
- **Teammates:** YAC over expected (yards after the catch less nflverse's `xyac_mean_yardage`, per completion); drops (PFR; FTN); receivers' NGS separation (target-weighted); FTN contested and created receptions; pressure rate (participation); PFR pressures.
- **Defense and scheme:** man coverage share; blitz rate (FTN); box count; play action; shotgun.
- **Results and luck:** EPA per dropback; success; first downs; touchdown rate; fumbles lost per dropback; and the H129 side bet's stat, interceptions that weren't interception-worthy (FTN).

**Domain 1, does it follow him:** split-half reliability (odd and even games); the season-to-season repeat for stayers and for movers; the share kept (movers' r over stayers' r) with a 90% interval from resampling QBs; stabilization's k.

**Domain 2, does it move his outcomes:** at the QB-game level (15+ dropbacks), the share of the spread of his game EPA per dropback (over the situation), and apart of his game CPOE, that the stat explains alone (dropback-weighted, out of fold by season), and its unique share beside all the other 2016+ stats (drop-one).

**The corners (pass rules):**
- **Follows him:** stayers' repeat 0.30+ and movers keep 50%+ (point estimates; intervals shown).
- **Matters:** 2%+ of either outcome's spread alone.
- His and matters; his but small; matters but not his; neither.

**H129's rule (as worded):** at least one stat explains 5%+ of the spread of game EPA per dropback, repeats under 0.15 for stayers, and movers keep under 25% of it (movers' r under a quarter of stayers' r, or under 0.04 when stayers' r is itself near 0). **H129 pays** if his EPA per dropback with that stat's effect taken out ("cleaned": less the stat's game-level slope, fit on earlier seasons, times his deviation from the league) forecasts the target better than the raw rate, both pulled the same way. For YAC, nflverse's own expected YAC stands in for the real one as a second cleaning.

**The score:** a lasso of the pulled t-1 stats, on the 2016+ stats, with its penalty chosen by an inner walk on earlier seasons. The stats that enter are those passing both domains on seasons before t (selection inside the walk). The all-stats lasso is read beside it. PFR's stats join for t = 2019-2024 as a second reading; FTN's stats are screened only (two target seasons are too few to fit).

**Claude's odds:**
- the screened score beats the baseline: **45%**, about +3% of the squared error (80% 0 to +7%);
- H129 as worded: **85%** (in `HUNCHES.md`); its pay test: **40%**, about +2% (80% 0 to +5%);
- sacks and depth land in "his and matters": **75%**; YAC over expected in "matters but not his": **55%**.

## Method 2: the factor model (H130)

**His teammates' quality, measured without him** (each from the teammates' previous season, so a receiver who stays with him is still partly him; the call is for veto):
- **Receivers:** the target-weighted mean, over the receivers he threw to, of each receiver's last-season NGS separation, YAC over expected and catch rate over expected (catches less nflverse's `cp`).
- **The line:** his team's pressure rate on throws out in under 2.5 seconds (pressure that came before a QB could hold the ball), and the team's designed-run EPA a carry (non-QB runs).
- **The defenses faced:** the dropback-weighted mean of his opponents' EPA per dropback allowed to other teams that season.

**His alpha:** his season EPA per dropback regressed on those factors (dropback-weighted, fit on seasons before t); the residual is his part.

**H130's test:** next season forecast (a) from his pulled t-1 alpha alone, and (b) plus the factor weights times his season-t teammates' quality (receivers weighted by their t-1 targets; who is on his team in t read from season t's targets, a stand-in for the opening roster, flagged as a small leak). Against the baseline, all QBs, and movers apart. **H130 holds** if (a) or (b) beats the baseline (interval above 0), all QBs.

**The one-step version:** a play-level ridge on each season's dropbacks: EPA over the situation on indicators for the QB, the targeted receiver (none on sacks and scrambles), his offense (team-season) and the defense (team-season), the penalty picked by an inner walk. His coefficient, pulled by the second pull's slope, forecasts t; scored the same way.

**Claude's odds:** H130 **35%** (in `HUNCHES.md`), about +1% (80% 0 to +3%); movers' gain above 0 in point: 45%. The one-step ridge beats the baseline: **30%**, about +1% (80% -2% to +4%).

## Method 3, exploratory: latent abilities (item response theory)

**The items** (each dropback's scored answers, 2016+): sacked; scrambled; ball out in under 2.5 seconds; past the sticks; deep (20+ air yards); completed; intercepted; pressured. The pass items count on attempts only, sacks and scrambles on every dropback.

**Each item's difficulty:** a league logistic model per item and season, on the situation (cell 3's down, distance, field and score), the pressure (not for the pressure item), the coverage (man, zone or unknown) and shotgun. It enters as an offset.

**The model:** logit P(answer) = offset + loading_item · ability_QB-season, with D abilities per QB season (D = 1, 2, 3), abilities drawn from N(0, 1), fit by maximum a posteriori (L-BFGS).
- **D is picked by the held-out log-likelihood:** fit on odd games, scored on even games.
- **For D = 2,** the loadings are rotated (varimax) to read them.

**The pass rules:**
- **The split appears** if D of 2+ beats D = 1 on held-out log-likelihood by more than the spread over 5 seeds, and after rotation one dimension's two largest loadings are among {sacked, scrambled, out quickly, past the sticks, deep} (a choice) and the other's among {completed, intercepted} (a throw).
- **The abilities repeat better** if the main ability's season-to-season r beats EPA per dropback's (interval of the difference above 0, resampling QBs).
- **They forecast better** if an ordinary least squares of the target on the t-1 abilities (fit on earlier pairs) beats method 1's score (interval above 0).

**Claude's odds:**
- D of 2+ wins: **70%**;
- the choice and throw split, as defined: **40%**;
- abilities repeat better than EPA per dropback: **55%**;
- they beat method 1's score: **25%**, about +1% (80% -2% to +3%).

## The backlog (a quick read, as the charter asks)

The open ideas that touch QBs have homes elsewhere (I51 and I54/I68/I85 in N1 and N4, I120 in N3, I158 in aging's build). **I99** (the QB measured on the outcome nearest his job: the after-pressure part and CPOE) is partly read by method 1's screen, which carries CPOE and the sack rate; I99 stays open in N8 (it covers every position).

## Results

> Run 2026-11-27 (`explore/first_look.py`, `second_look.py`, `third_look.py`, `readings.py`; their `.txt` outputs beside them). 183 forecast pairs (QBs with 200+ dropbacks in both seasons, targets 2018-2024), 31 of them movers. Discovery only; the vault untouched.

**The short version:** **GO**, with a narrower expert than the frame expected.
- **Nothing beat his own pulled EPA per dropback** for next season, except one near miss: the one-step credit split (a play-level ridge), +2.6% to +3.3% of the squared error, with an interval that just touches 0.
- **Both hunches failed by their written rules.** H129 missed narrowly: interceptions have its shape but repeat 0.19 for stayers, over the 0.15 bar. H130's best version tied (+2.0%, -6.4% to +8.8%).
- **The screen's map is the useful product.** It says which stats are his and which belong to his team, and the exploratory model found one strong, repeating style axis (a creator against a pocket distributor), not a choice-against-throw split.

### The noise ceiling

- **A season of EPA per dropback is 60% real** (split halves stepped up to a season: 0.60, 0.51 to 0.67). CPOE is 57% real.
- **It repeats 0.39 season to season** (209 pairs), so last season alone removes about 15% of the next season's spread. The baseline (pulled, second pull) removes **17.8%** against forecasting the league average (+10.5% to +24.4%).
- **The fitting noise is negligible:** the lasso's gain moves 0.015 points across 20 seeds and row orders.
- **The room:** an oracle could remove up to 60% of the target's spread, and the baseline takes 18%. The rest is either next season's own noise or change we can't see from last season.

### Against the frame (in detail)

1. **No combined score beat his own EPA per dropback** (the frame expected about +3%).
   - The screened lasso lost 15.4% (-27.4% to -5.4%), and the all-stats lasso lost 8.6% (-16.9% to -1.2%), with no penalty grid or PFR reading changing that.
   - No single stat added beside his pulled EPA either (`readings.txt`): the best was shotgun share at +0.3% (-1.4% to +1.9%), and most lose 1-4%.
   - **Why:** about 25 pairs a season is too few to fit more than one weight. His season EPA per dropback already holds what the parts add up to. The screen's rule also dropped his own EPA, because movers kept little of it at the 200 floor.
2. **Depth is his, but it barely moves results.** Intended depth repeats 0.47 and movers keep 82%, but it explains 0.6% of game EPA per dropback (deep throws 0.1%). It sits in "his but small", not "his and matters". The parts of the choice that pay are the sack (16% of game EPA) and throwing past the sticks (2.8%).
3. **CPOE and EPA per dropback look like his team's at the 200 floor** (movers keep 13% and -14%). This rests on 33 movers. At the 100 floor (53 movers) movers' r is 0.28 for CPOE and 0.29 for EPA, so they keep about 70%. The two floors disagree, so how far CPOE and EPA follow a QB to a new team is unsettled.
4. **The latent abilities found one style axis, not a choice and a throw.**
   - **Shape:** one ability wins on held-out answers among starters (D=1 +333 log-likelihood over the difficulties, D=2 +240, D=3 +231). It loads on scrambling (+9.2) against sacks (-7.7) and quick throws (-5.6), with deep and past-the-sticks throws (+3.2) on the scrambler's side. Completions and interceptions load weakly.
   - **It repeats better than EPA:** 0.62 for stayers against EPA's 0.41, a difference of +0.21 (+0.04 to +0.37), and 0.35 for movers.
   - **But it isn't quality:** it correlates 0.21 with his season EPA. Alone it forecasts 18% worse than the baseline, and beside his EPA it ties (-1.4%, -6.6% to +2.9%).
5. **H129's shape is there, but under its bar.**
   - **Interceptions:** they explain 20% of game EPA per dropback, repeat 0.19 for stayers and -0.01 for movers. That is big impact with almost no carry-over, but 0.19 is over the 0.15 rule.
   - **Fumbles lost:** 7.8% of game EPA, repeating 0.04, but movers' 0.45 on 33 QBs breaks the movers part (0.21 at the 100 floor).
   - **The CEO's example:** interceptions that weren't interception-worthy are 13% of interceptions and explain only 1.2% of game EPA (2022-2024).
   - **Taking them out doesn't pay:** interceptions -2.6% (-5.3% to +0.2%), YAC -5.3% (-8.8% to -2.0%), nflverse's expected YAC in place of the real one -7.4%, fumbles -1.0%. Only the not-interception-worthy interceptions show a gain: +3.2% (-2.9% to +8.1%) on one test season (28 pairs).
   - **Why YAC fails:** it repeats 0.46 for stayers but -0.06 for movers. It is his receivers', and the receivers stay with a QB who stays, so taking it out loses real information about next season.

**What matched the frame** (one line each):
- Sacks are his and matter (repeat 0.47, movers keep 71%, 16% of game EPA).
- Scrambles repeat best (0.78, movers keep 100%).
- Interceptions, drops and fumbles repeat least (0.04-0.19).
- YAC over expected is in "matters but not his".
- The room is small.

### The map (method 1's two domains)

The full tables are in `first_look.txt`. Each line gives stayers' repeat, then movers keep, then the share of game EPA per dropback and of game CPOE.
- **His and matters:**
  - sacks: 0.47, 71%, 16% / 1%;
  - PFR's bad throws: 0.49, 115%, 9% / 29%, from 2018;
  - FTN's catchable balls: 0.36, 110%, 15% / 33%, 2022-2024;
  - PFR's pressures on him: 0.47, 115%, 9%;
  - touchdown rate: 0.32, 80%, 37%;
  - NGS air yards to the sticks: 0.39, 54%, 2%.
- **His but small:** scrambles, out of the pocket, throwaways, depth, deep throws, the first read (0.33, 138%, about 0%), and the coverage and blitzes he faces (0.38-0.52, kept fully: defenses play a QB the same way wherever he goes).
- **Matters but not his** (as measured at the 200 floor):
  - interceptions, YAC over expected and drops;
  - CPOE, NGS CPOE, completion rate and EPA per dropback (all fragile, point 3 above);
  - nflverse's pressure (0.52, 22%), time to throw (0.63, 31%) and shotgun (0.73, 10%), which are his offense's.
- **Neither:** checkdowns, contested balls, QB-fault sacks (repeat -0.07: FTN's call isn't a trait), and not-interception-worthy interceptions.

**The throw is his when it's charted, not when it's inferred.** Bad throws (PFR) and catchable balls (FTN) follow a mover fully. CPOE, which infers the throw from the catch, keeps 13-70% depending on the floor. This is the CEO's split between his throw and his teammates, read from the data: a charter's judgment of the ball travels with the QB, and the catch partly doesn't.

### Method 2 (H130)

- **His teammates' factors explain 24.8% of the spread of his season EPA per dropback** (out of fold). The run game's EPA a carry correlates most (r 0.40), then receivers' catch over expected (0.31), receivers' YAC (0.29), quick pressure (-0.23), separation (0.16) and the defenses faced (-0.15).
- **His alpha repeats less than his EPA** (0.27 against 0.39), as fund alphas do.
- **The forecasts against the baseline:**
  - (a) alpha alone: -12.1% (-19.7% to -5.6%);
  - (b) alpha plus his new teammates: +2.0% (-6.4% to +8.8%), and movers -6.4%;
  - EPA and alpha together: -0.8%.
- **The one-step ridge** (QB, targeted receiver, offense and defense on each play, heavily shrunk): +2.6% with the inner walk's penalty (-1.4% to +5.9%), and +3.1% to +3.3% at the three largest penalties (6,400 to 102,400; intervals from about -0.5% to +6.9%). Movers -2.3%. It isn't volume: dropbacks beside EPA -0.7%, total EPA +0.1%.

### Odds scored

| Bet | Who, odds | Result |
|---|---|---|
| H129 as worded | CEO 70%, Claude 85% | failed by its rule (interceptions 0.19 against the 0.15 bar) |
| H129 pays (the cleaned rate) | Claude 40%, +2% (0 to +5%) | no: -2.6% for interceptions, -5.3% for YAC (outside the range) |
| H129 side: not-interception-worthy interceptions are one | Claude 60% | no: 1.2% of game EPA |
| H129 side: YAC over expected is one | Claude 60% | no: repeats 0.46 for stayers |
| H130 | CEO 45%, Claude 35%; +1% (0 to +3%) | failed (tie): +2.0%, -6.4% to +8.8% (the middle in the range, not clear) |
| H130 for movers, above 0 | Claude 45% | no: -6.4% |
| The one-step ridge beats the baseline | Claude 30%, +1% (-2% to +4%) | tie: +2.6% (-1.4% to +5.9%); the middle in the range |
| The screened score beats the baseline | Claude 45%, +3% (0 to +7%) | no: -15.4% (outside the range) |
| Sacks and depth both "his and matters" | Claude 75% | no: sacks yes, depth small |
| YAC over expected "matters but not his" | Claude 55% | yes |
| D of 2+ wins | Claude 70% | no: one ability |
| The choice and throw split | Claude 40% | no |
| The abilities repeat better than EPA | Claude 55% | yes: +0.21 (+0.04 to +0.37) |
| They beat method 1's score | Claude 25%, +1% (-2% to +3%) | no: -2.7% (-5.6% to -0.1%) |

### The case against

- **183 pairs, about 25 a season.** Every model with more than one weight is fit on 26 to 160 rows, so the tests favour the one-weight baseline by construction. A next-games target (QB games, thousands of rows) could change every forecast verdict. The CEO chose next season's EPA per dropback, so that stays the target, but this is the main reason a richer model might still pay later.
- **"Follows him to a new team" rests on 31-33 movers,** and the 100 floor reads CPOE and EPA differently (point 3). The corners for those two stats are not settled.
- **The EPA expectation is a cell mean** (down, distance, field, score), not context-live, which has no EPA edition. A QB in an offense that sets up easy situations isn't adjusted beyond the cell.
- **FTN's stats have three seasons** and two season pairs (45 pairs, 8 movers). Their rows are discovery only.
- **The ridge's best penalties are at and past the grid's edge.** Its gain is flat from 6,400 up, so the edge isn't hiding more, but the largest penalties were read after the run.

### Changes after the run (none to the pass rules)

1. **The lasso's scaling** uses the features of every row up to the target season (features only, no outcome). A stat pulled with a k from one season (fumbles, 2016) was nearly constant in 2018's training rows and blew the forecast up.
2. **Readings beyond the pre-registration, marked as such in the outputs:**
   - a wider lasso penalty grid;
   - the screened stats with his own EPA always in;
   - the ridge's penalty past the grid;
   - the volume check;
   - the abilities' held-out fit on starters only (the backups' few answers overfit the joint fit, so every D lost on all QB seasons);
   - the abilities beside his EPA;
   - one stat at a time beside his EPA.
3. **A row-order fix:** `design()` now sorts its rows. Only the abilities-beside-EPA reading had been misaligned (it first read -18% and now reads -1.4%). Every other number was unchanged on the rerun.

### What it means for the brief (proposed, for the CEO)

- **The expert's first rung is his pulled EPA per dropback** (the baseline), with a range from stabilization's posterior.
- **The rung to beat is the one-step credit split:** the play-level ridge with heavy shrinkage, which came closest (+2.6% to +3.3%). The build would test it on more seasons of training rows (2006+, where play-by-play has receivers) and walk-forward. Idea I196.
- **The map is an output:** which QB stats are his (sacks, bad throws, catchable balls, scrambles, out of the pocket) and which are his team's (YAC, drops, nflverse's pressure, time to throw), for downstream experts that need a QB trait rather than a forecast.
- **The style ability is a feature candidate:** it repeats 0.62 and follows movers (0.35), so it is a consistent descriptor of how he plays, for sacks, QB rushing (I67) and the play mix. Idea I197.
- **The movers question is unsettled,** and the 100 floor and earlier seasons can settle it cheaply. Idea I198.

## Fourth look: the controls (the CEO's re-test, pre-registered 2026-11-27)

> **The CEO, 2026-11-27:** "Run the re-test, please. My odds are low for both, I think 25% for both. I think pace will matter because I think all conditional and situational information is good to test, if it fails then at least we know it fails." The question that started it ("Did you include defensive strength, pace, and rushing efficiency when you tested h129 and h130?") and what each test had controlled for are in `BRIEF.md` ("After the exploration"). Written before `explore/fourth_look.py` ran.

**The controls, per QB game:**
- **Defensive strength:** the opponent's EPA per dropback allowed to other teams that season.
- **Pace:** his team's plays that game, its seconds a snap over expected (`team_game.pace`'s `pace_oe`) and its no-huddle share.
- **The run game:** his team's designed-run EPA a carry that season.

**H129 with the controls:**
- **Impact:** each stat's out-of-fold share of game EPA per dropback beside the controls, read as the increment over the controls alone (of the full spread), and as a share of what the controls leave.
- **Repeat:** each stat's season rate adjusted for the opponents he faced (less the dropback-weighted mean, over his games, of each opponent's allowed rate of that stat to other teams, against the league). Stayers' r, movers' r and kept are then read on the adjusted rates.
- **The rule, as worded:** the increment is 5%+, stayers' adjusted r is under 0.15, and movers keep under 25% (or movers' r is under 0.04).
- **The pay test:** his opponent-adjusted EPA per dropback, cleaned of the stat's slope fit beside the controls, against his opponent-adjusted EPA per dropback, both pulled and walked the same way. The adjusted baseline is also read against the original one.

**H130 with the controls:**
- **(a') and (b'):** method 2's factors plus pace (his team's plays a game, seconds a snap over expected, no-huddle share). (b') adds, for next season:
  - his schedule's strength (next season's opponents, from the schedule, weighted by games, at their last-season EPA per dropback allowed);
  - his new team's last-season pace and run game.
- **The ridge':** the one-step ridge plus play-level columns: a no-huddle flag, the game's seconds a snap over expected, and his team's season run EPA (standardized, under the same penalty). Its offense term (team-season) already absorbs anything at the team-season level, so only the play- and game-level parts can add.
- **The rule:** H130 holds if (a'), (b') or the ridge' beats the original baseline with its interval above 0.

**The odds:**
- **H129 with the controls:** the CEO 25%. Claude 20% that a stat meets the rule, and about no change to the pay test (80% -2% to +2%).
- **H130 with the controls:** the CEO 25%. Claude 30% that one of them beats the baseline clearly, about +1% (80% -1% to +3%).

### The fourth look's results (run 2026-11-27, `explore/fourth_look.py` and `.txt`)

**The short version:** **the controls flip H129 to held, by its rule and narrowly.** H130 still ties, and the ridge gets worse with play-level pace.

- **The controls alone explain 6.0% of game EPA per dropback:** the run game 3.0%, no-huddle 1.5%, the opponent's pass defense 1.1%, plays 0.5%, and seconds a snap over expected 0.1%. Pace as speed doesn't move a QB's rate per dropback. No-huddle does, mostly because it marks hurry-up drives.
- **H129, held by its rule with the controls:**
  - **Interceptions meet all three parts.** Beside the controls they add 17.9% of game EPA per dropback. Their opponent-adjusted repeat for stayers is 0.143 (under the 0.15 bar; 0.19 raw), and movers' is -0.01.
  - **It is narrow.** The 100 floor reads 0.148, and the 90% intervals run from about 0 to 0.29, so the bar sits well inside the noise. The schedule explains part of why interceptions seemed to repeat: some QBs face the same ball-hawking defenses each year.
  - **No other stat comes close.** Fumbles lost (6.8%, stayers 0.03) fail on movers again (0.39, 33 QBs).
- **H129's pay test still fails:** taking interceptions out of his opponent-adjusted EPA loses 2.0% (-4.3% to +0.2%), and the adjusted baseline itself loses 1.4% to the plain one. Not-interception-worthy interceptions show +4.8% (-0.5% to +10.1%), but on one test season and 28 pairs.
- **H130, still a tie:**
  - **(a')** alpha with pace: -12.7%.
  - **(b')** with next season's schedule, pace and run game: **+3.8% (-3.0% to +10.2%)**, up from +2.0%. Movers -5.6%.
  - **A reading:** his pulled EPA plus (b')'s new-season part gives +4.4% (-1.1% to +9.2%), the closest any forecast has come, but it isn't the pre-registered rule.
  - **Pace's correlations with his season EPA are small:** plays +0.11, no-huddle -0.15, seconds a snap 0.00.
- **The ridge' with play-level controls is worse:** -1.8% (-5.6% to +1.9%), against the plain ridge's +2.6% on the same rerun. Three standardized columns under the same penalty pull weight from the QB terms.

**Odds scored:**

| Bet | Who, odds | Result |
|---|---|---|
| H129 meets its rule with the controls | the CEO 25%, Claude 20% | **held**: interceptions, 0.143 against the 0.15 bar |
| H129's pay test changes little | Claude, 0 (80% -2% to +2%) | -2.0% for interceptions: at the edge of the range |
| H130 beats the baseline clearly with the controls | the CEO 25%, Claude 30%; +1% (-1% to +3%) | no: +3.8% (-3.0% to +10.2%), the middle above the range |

**What it means:**
- **The CEO's claim held:** an interception moves a QB's results a lot and doesn't forecast him, once his schedule is accounted for.
- **It still doesn't pay:** the forecast is better with interceptions in, not out. So the expert should keep interceptions in his rate, and not report them as his skill. It is the FIP lesson in reverse: they're not his, but taking them out costs more than it cleans.
- **The next-season context is the live lead for H130:** schedule, pace and run game beside his EPA (+4.4%). It belongs with I196 in the build, on more seasons.

## Fifth look: four ways to read his talent, designed runs and the next game (pre-registered 2026-11-28)

> **The CEO, 2026-11-28:** "I would love to try those four methods, why not try them now in the exploration? No odds these will be your ideas. Yes I think we will need to include designed runs. We should separate runs and passes for quarterbacks. Yes we can add the next game as a target." Written before `explore/fifth_look.py` ran. The four methods are Claude's ideas (I200-I203), with Claude's odds only. Separating runs from passes is the CEO's design call, tested as I204 with Claude's odds. Discovery only, 2016-2024; the vault untouched.

**What we expect (W16):** this is baseball's Marcel lesson. The forecast that is hard to beat weights the last three seasons, pulls toward the league, and does nothing clever. So pooling seasons (method a) should pay, the rating (method d) should pay only as far as it pools, and the split and the caps should mostly tie. For the next game, a game is so noisy (about 9% of its spread is real) that gains will be fractions of a percent, but with thousands of games they can be clear.

**The two targets:**
1. **Next season's EPA per dropback**, as before: QBs with 200+ dropbacks in both seasons, targets 2018-2024, the squared error weighted by next season's dropbacks, QBs resampled.
2. **The next game's EPA per dropback** (the CEO's new target): every QB game with 15+ dropbacks, test seasons 2018-2024, the squared error weighted by that game's dropbacks, QBs resampled. Every forecast uses only games before it.
   - **Its baseline is the brief's in-season update:** his season-start value (rung 1: last season's pulled EPA times the second pull's slope, or 0 without a 200+ season) carried as k dropbacks of prior, then this season's dropbacks before the game added through the same shrink.
   - **Its noise ceiling first:** a game's split-half reliability (odd and even dropbacks, stepped up), and the baseline against the league average.

**Every forecast gets the same last step:** a slope on earlier test seasons (the second pull), so a method wins by what it reads, not by its scale.

**Method a, pooling seasons (I200):**
- **Next season:** his EPA per dropback over seasons t, t-1 and t-2 (any dropbacks in the earlier ones), each season's dropbacks weighted by δ^(years back), shrunk by season t's k on the weighted dropbacks. δ is chosen walk-forward from earlier targets on a grid of 0, 0.25, 0.5, 0.75 and 1 (δ = 0 is the baseline). Each δ's result is also printed as a reading.
- **Next game:** the same pool over this season's earlier games (weight 1) and the two seasons before, δ chosen the same way on earlier test seasons.

**Method b, clean pocket and under pressure (I201):**
- **Pressure:** a dropback is pressured if it was a sack or participation marks pressure. Before 2023 sacks carry no pressure flag, so every sack counts as pressured in all seasons. Clean is a charted dropback with neither. Dropbacks without participation sit in neither.
- **His two rates:** EPA over the situation on clean and on pressured dropbacks, each pulled by its own k.
- **Next season:** the forecast reweights them by his next team's pressure share last season (all its dropbacks), the line's part. A reading uses his own last-season share instead.
- **Next game:** this season's earlier games and last season, through the baseline's structure, mixed by his own pressure share over the same games.

**Method c, capped plays (I202):**
- Each dropback's EPA over the situation is capped at its season's pooled quantiles (all dropbacks) before the sums. Interceptions stay in, just capped. The cap level is chosen walk-forward from 1%/99%, 2.5%/97.5%, 5%/95% and 10%/90%, and each level is printed as a reading.
- **Next season:** the one-season pull on capped EPA, so it changes only the input. **Next game:** the baseline's structure on capped EPA.
- **The target stays raw EPA.**

**Method d, exploratory: a play-by-play rating (I203):**
- **Shape:** an Elo-like rating with Kalman's variance, like Glicko in chess. Each QB game's EPA per dropback over the situation is his talent plus the defense's allowed level plus noise. The noise's variance is the season's per-dropback variance over his dropbacks.
- **Drift:** both talents drift as random walks, a little between games and more between seasons (QB and defense each have their own). A new QB starts at 0 with stabilization's variance (σ²/k).
- **The update:** after each game both are updated from the miss, by their shares of the total variance, using only pre-game values.
- **The fit:** the four drift sizes are chosen by the one-step predictive log likelihood of 2016-2017's games, then frozen.
- **Next season:** his rating at season end. **Next game:** his pre-game rating, read twice: with the opponent's defense rating added, and without it.

**Designed runs, apart from passes (I204, the CEO's call):**
- **A QB designed run:** a run play (not a dropback, not a kneel) whose rusher has 50+ dropbacks that season. Its EPA is taken over the season's mean for all runs in its situation cell (the same cells).
- **The noise ceiling and the map:** split halves and season-to-season repeat (stayers, movers, share kept) for his designed-run EPA a carry and for his designed runs a game, at the 20-carry floor (10 as a second reading). These are discovery only: 7 to 15 QBs a season reach 20 carries.
- **His run forecast:** next season's designed-run EPA a carry (20+ carries both seasons), his pulled rate against the league average.
- **Separate or together:** for QBs with 200+ dropbacks both seasons, the target is next season's EPA per play over his dropbacks and designed runs. Together is one pull on the combined rate. Separate is each rate pulled by its own k, then combined by his last-season mix.

**The pass rules:** a method holds if it beats the baseline with its 90% interval above 0. Each method is also printed against method a, gains per test season (W13), and movers apart (next season).

**The odds (Claude's, before the run; the CEO asked that these be Claude's ideas):**

| Bet | Claude's odds | Size, middle (80% range) |
|---|---|---|
| a pools seasons, next season | 55% | +3% (+1% to +6%) |
| b the clean/pressured split, next season | 30% | +1% (-1% to +3%) |
| c capped plays, next season | 40% | +1.5% (0% to +4%) |
| d the rating, next season | 30% | +1% (-2% to +4%) |
| The next game's reliability | | 0.09 (0.06 to 0.12) |
| The game baseline beats the league average clearly | 95% | +4% (+2% to +7%) |
| a, next game | 40% | +0.3% (-0.2% to +1%) |
| b, next game | 25% | +0.1% (-0.3% to +0.5%) |
| c, next game | 40% | +0.5% (0% to +1.5%) |
| d with the opponent, next game | 55% | +1% (+0.2% to +2%) |
| d without the opponent, next game | 35% | +0.3% (-0.5% to +1%) |
| A season of designed-run EPA a carry is real | | 35% (15% to 55%) |
| Designed runs a game repeat for stayers | | r 0.75 (0.6 to 0.85) |
| Movers keep half or more of designed runs a game | 60% | |
| His pulled run rate beats the league average clearly | 45% | +4% (-2% to +10%) |
| Separate beats together clearly (I204) | 30% | +0.5% (-0.5% to +2%) |

### The fifth look's results (run 2026-11-28, `explore/fifth_look.py` and `.txt`)

**The short version:** **for next season, nothing beats his one-season pulled EPA; for the next game, the play-by-play rating with the opponent wins clearly.**
- **Next season (183 pairs): all four methods tie or lose.** The rating comes closest at +3.3% (-3.2% to +9.0%), and pooling seasons gains only +0.2%.
- **The next game (3,785 games): two methods hold.** Pooling gains +0.7% (+0.4% to +1.1%). The rating with the opponent's defense gains **+2.7% (+1.6% to +3.8%)**, and it beats the simpler pooled rate plus the opponent's allowed rate by +0.7% (+0.2% to +1.3%).
- **Designed runs:** his designed runs a game are a strong trait (stayers 0.93). His EPA a carry on them shows no QB-to-QB spread we can find (a season is about 16% real, and it doesn't repeat). Pulling the two apart ties.

**Against the frame (in detail):**
1. **Pooling seasons didn't pay next season** (the frame expected the Marcel lesson to hold).
   - With δ chosen walk-forward it gains +0.2% (-2.8% to +3.4%). The choice jumps between seasons (0.25 to 1.0), and δ = 1 in 2020 cost 2021 16.8%.
   - Fixed at 0.25 it gains +1.5% (-0.2% to +3.2%), close but not clear. That was read after the fact, so it can't count.
   - **Why:** the second pull's slope, fit on about 25 pairs a season, already takes most of what an older season adds. A wrong δ costs more than a right one gains. The next game has 3,785 rows, and there pooling pays every season but 2022 (δ = 0.5 chosen every season).
2. **The clean/pressured split is worse, not a tie:** -4.9% next season (-9.4% to -0.3%) and -0.7% next game (-1.3% to -0.1%).
   - Mixing by his next team's pressure share assumes the pressure is his line's. The map said otherwise: PFR's pressures on him follow movers fully (115%).
   - For movers alone the split gains +5.7%, so the line's part is real for a QB who changes teams. For stayers, splitting his rate only adds the noise of two smaller samples.
3. **The rating's next-game gain is mostly the opponent** (the frame said the rating would pay only as far as it pools).
   - Its QB part does pay only as far as pooling does: without the opponent it ties method a (+0.02%).
   - The opponent's defense, which the brief's in-season update ignores, adds about 2%. The rating's defense term does that a little better than a pooled allowed rate (+0.7%, clear), because it adjusts each defense for the QBs it faced.
   - For next season, the rating at season end correlates 0.93 with his pulled EPA, and it loses for movers (-10.5%): it carries his old team's offense in his number.
4. **A game is more repeatable than expected:** odd and even dropbacks within a game correlate 0.12, which steps up to 0.22 for a game (Claude's range was 0.06 to 0.12). Most of that is the game, not him: the two halves share the opponent, the weather and the plan. So it is a ceiling for next-game forecasts, not a measure of his talent.
5. **Designed runs a game are much more repeatable than expected** (stayers 0.93; Claude 0.75, 0.6 to 0.85). Movers keep only 41% (0.38 on 33 movers), so the volume is his and his scheme's.
6. **His designed-run efficiency isn't a trait we can see.**
   - A season of designed-run EPA a carry is 16% real at 20+ carries (10.7% at 10+), and stayers' r is -0.20 (43 pairs).
   - Stabilization's spread comes out at zero, so the pull takes every QB's run rate to the league's. His pulled run rate ties the league average (+0.3%, 20 rows).
   - **Running QBs' designed runs do beat other runs in the same situation:** by about +0.09 EPA a carry on average (from -0.02 to +0.21 by season). It's a league-level premium for a QB run (the defense has to account for him), not one QB's skill.

**What matched (one line each):**
- Capped plays tie (next season +0.2%, next game +0.0%).
- The game baseline beats the league average (+4.6%).
- Separate and together tie (-0.3%).

**Odds scored:**

| Bet | Claude's odds | Result |
|---|---|---|
| a, next season | 55%; +3% (+1% to +6%) | no: +0.2% (-2.8% to +3.4%), below the range |
| b, next season | 30%; +1% (-1% to +3%) | no: -4.9%, below the range |
| c, next season | 40%; +1.5% (0% to +4%) | no: +0.2%, in the range |
| d, next season | 30%; +1% (-2% to +4%) | no: +3.3% (-3.2% to +9.0%), in the range |
| The next game's reliability | 0.09 (0.06 to 0.12) | 0.22, above the range (shared game conditions) |
| The game baseline beats the league average | 95%; +4% (+2% to +7%) | yes: +4.6%, in the range |
| a, next game | 40%; +0.3% (-0.2% to +1%) | **yes:** +0.7% (+0.4% to +1.1%), in the range |
| b, next game | 25%; +0.1% (-0.3% to +0.5%) | no: -0.7%, below the range |
| c, next game | 40%; +0.5% (0% to +1.5%) | no: +0.0%, in the range |
| d with the opponent, next game | 55%; +1% (+0.2% to +2%) | **yes:** +2.7% (+1.6% to +3.8%), above the range |
| d without the opponent, next game | 35%; +0.3% (-0.5% to +1%) | **yes:** +0.8% (+0.2% to +1.4%), in the range |
| Designed-run EPA a carry is real | 35% (15% to 55%) | 16%, in the range (at the low edge) |
| Designed runs a game repeat for stayers | r 0.75 (0.6 to 0.85) | 0.93, above the range |
| Movers keep half of designed runs a game | 60% | no: 41% |
| His pulled run rate beats the league average | 45%; +4% (-2% to +10%) | no: +0.3% (20 rows), in the range |
| Separate beats together (I204) | 30%; +0.5% (-0.5% to +2%) | no: -0.3% (-7.5% to +6.4%), in the range |

**The case against:**
- **The next-season verdicts rest on 183 pairs again.** The rating's +3.3% and the fixed-δ pooling's +1.5% could clear with 2006-2015's pairs added. The build re-tests both on 2006+.
- **The rating's drifts were chosen on 2016-2017's games only,** and the defenses' starting variance was fixed at 0.004 (a call, not fit). Its next-game gain is positive in every test season, smallest in 2024 (+0.3%).
- **The opponent was new information.** Against the brief's update, which ignores the opponent, the rating's +2.7% is mostly the opponent. The fair comparison is the reading after the run (pooled rate plus the opponent's allowed rate), where the rating still wins by +0.7%, clear.
- **Pressure changes source in 2023:** before it, sacks carry no pressure flag (here counted as pressured), and from 2023 every sack is flagged. Method b's two rates mix the two eras.
- **Designed runs are thin:** 87 QB seasons have 20+ carries and 43 pairs have them in both. "No spread" can't be told apart from "too few carries to see one".
- **Versions tried:** four methods on two targets, plus readings. The three holds have intervals well clear of 0 (lower ends +0.2% to +1.6%), not at the edge.

**Changes after the run (none to the pass rules):**
- **Readings beyond the pre-registration, marked in the output:**
  - the pooled rate plus the opponent's allowed rate at four pulls;
  - the pooled rate plus the rating's defense term;
  - the rating against the pooled rate plus the opponent;
  - the QB-run premium by season.
- **The run pull:** with no measurable spread, stabilization's k comes out near infinite, so every pulled run rate is the league's. It was kept as computed.

**What it means for the brief (proposed, for the CEO):**
- **The in-season update becomes the rating with the opponent (I203).** It is scored on the next game (the CEO's new target) and on the rest of the season. Its simpler side, for the tie rule, is the pooled rate plus the opponent's allowed rate.
- **Next season keeps rung 1 as the baseline.** The rating at season end joins the ladder as a rung to re-test on 2006+, beside the credit split.
- **Pooling (I200) graduates for the next game only,** as the rating's simpler side.
- **Designed runs on his card:** his designed runs a game (his and his scheme's) and the league's QB-run premium. His run efficiency is shown at the league's level, since it isn't a trait we can see.
- **His value in points:** his passing part, (rate less replacement) times dropbacks, plus a running part, (his designed runs a game less a replacement QB's) times the QB-run premium.
- **Closed:** the clean/pressured split (I201, worse), capped plays (I202, a tie, and the raw rate is simpler) and separate run and pass pulls (I204, a tie, with no run spread to pull).
