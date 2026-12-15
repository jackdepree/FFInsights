# Known truths: the first look (2026-12-15)

> The CEO: "Please proceed to test our ideas and hunches." Five hunches (H255-H259) and thirteen ideas (I834-I846), every pass rule committed before any run (bd01169, 6b6285f; H259's rule fixed before any run in 84e23ab, since its first wording passed by construction). Seasons 1999-2024 only; every fit on earlier seasons, scored on later ones. Scripts and their full output are in `explore/` (`situation`, `league`, `players`, `methods`, `map`).

## The verdicts in one table

| # | The claim | Odds (CEO / Claude) | Result | Verdict |
|---|---|---|---|---|
| H255 | Pass rate and its changes give away the score | 35% / 80% | Second half, score hidden: the margin's error cut **18.1%** (16.7% to 19.5%) beside the clock and spread; who leads, 66.0% → 72.5% | **held** |
| H256 | Depth of target gives away the yards to go | 10% / 55% | Error cut **2.7%** (2.5% to 2.9%) beside the down; 4th down 16.8%, 3rd 4.3% | **failed** |
| H257 | The calls give away the down, the distance and the score | 15% / 60% | Down +12.1 points of accuracy (56.3% against 44.2%), yards to go 5.5%, score 13.5% | **held** |
| H258 | A team change shows in EPA a play and usage | 20% / 35% | AUC **0.618** (0.585 to 0.651) between seasons, above every shuffle (top 0.535); within seasons 0.607 on 23 movers | **failed** (real, below the bar) |
| H259 | Shuffle age and decline can't be forecast | 30% / 20% | Age shuffled keeps **100%** of the usage-drop skill and **99%** of the EPA skill | **failed** |
| I834 | The extra-point move, read off the kicks | 97% | One break, no dates: before 2015; 98.8% → 94.3% | graduated |
| I835 | The same move from two-point tries alone | 50% | Largest jump at 2015 (+2.7 a 100 tries); 2018 close behind (+2.5) | graduated (narrowly) |
| I836 | 2020's home edge lowest at the margin and on EPA | 55% | EPA lowest; the margin **second lowest** (2019 was lower, −0.27); 2020 vs 2010-2019 −2.01 points (−3.44 to −0.75) | killed by its letter |
| I837 | 2020 from the away false starts | 55% | 2020 ranks 18th of 26; the away gap was gone by 2010 | killed |
| I838 | Wind on long kicks from Open-Meteo's gusts | 75% | Gusts −1.72 points of make rate a 5 mph (−2.55 to −0.94), inside the schedule wind's −1.43 | graduated |
| I839 | The backup QB: our 3.1 points against the market | 55% | The spread moves **−1.18** (−1.34 to −1.02); fill-ins only −1.44 | killed: a disagreement to explain |
| I840 | A new play-caller changes the calls | 80% | +0.28 points more movement (−0.36 to +0.90) | killed |
| I843 | Three known zeros come back zero | 75% | Punter and alphabet: zero. **Jersey number: r +0.185**, +0.165 with position held | killed: the control wasn't a zero |
| I844 | 9 league breaks from 30 weekly rates, no dates | 30% | 7 of 9 found, but 11 false breaks (every season 1999-2009 breaks) | killed |
| I841 | The completeness map | 55% | Carry r 80% found at r 0.10 on 500 pairs; partial r 0.10 resampling 32 teams; a gain beating 19 copies needs +1.54% on a 962-row board; an absence cost 3 points on 300 starts. Killed ideas' median r middle is 0.05 | graduated |
| I842 | Our kills re-read against the map | 45% | Only 16 of 282 killed rows still hold their written middle; of the 8 the map can read, 4 had under a 50% chance of seeing it | killed: can't be tested from the log |
| I845 | The outcome-aware net, read backwards | 25% | Fake league: raw-EPA ridge recovers 53% (rank r .74); the teacher's read with ridge 74% (r .78); the net with knockout credit 55% (r .73) | killed as written; the teacher half passes (I847) |
| I846 | Leave groups out to show what roles carry | 60% | Roles' own share: EPA −0.40 points of R² (overfit; five groups explain 0.27%), success +0.42 (+0.32 to +0.52); a planted role effect recovered 82% | killed by its letter; real on success |

## What we expect (W16), written after the hunches

**The analogy: a lab running its calibration standards before the real samples.** Known truths shouldn't feed any model. They tell every other project how far to trust its instruments: which designs find a known effect, at what size, and where a "nothing there" means "couldn't see". We expected the big rule changes to show plainly; small effects and the CEO's hidden-situation claims to show partly; and the planted map to find at least one of our tools blind at the sizes we've used it to kill ideas.

**Against the frame:**
- **The situation leaks through the calls far more than the CEO expected (H255, H257).** With the score hidden, a team's late pass rate cuts the margin's error by 18% beside the clock and spread, and 27% in the fourth quarter. The calls alone call the down right 56% of the time against 44% for always guessing first down. Game script is a known truth our data shows from both sides: the score drives the calls, so the calls give the score away.
- **Age adds nothing once a player's own history is in (H259).** A decline model with age shuffled keeps all its skill, and keeps 88-92% even with years in the league removed too. The planted check confirms the shuffle works (a planted age-only decline: AUC 0.848 with age, 0.485 shuffled). Usage, volume and last season's EPA already carry what age would say.
- **The market prices a backup QB at about 1.2 points; our matched absence says 3.1 (I839).** The intervals don't touch. Either F633's matching overstates the cost, or the spread underreacts, or "not the most-started QB" mixes planned changes in with injuries (fill-ins alone: −1.44, still far from 3.1). A known truth with two instruments that disagree is the most useful kind; it's the first thing the next look should explain.
- **A "known zero" wasn't zero (I843).** Jersey number predicts next season's EPA a touch beside this season's (r +0.185), and holding position fixed barely moves it (+0.165). Numbers carry age and role (receivers in the 80s are an older generation, backs in the 40s are often fullbacks). The test was right; the control was wrong. A negative control has to be checked for channels before it's trusted.
- **The league breaks every year (I844).** A changepoint method finds 7 of the 9 recorded rule breaks, but it also finds breaks in every season from 1999 to 2009 (shotgun's rise, the passing boom). Recorded rule dates are a small share of what changed.
- **2020's home edge was real but not unique (I836, I837).** The margin edge fell 2.0 points against 2010-2019, about as expected, but 2019, with fans, was lower still. The away false-start gap, the textbook crowd-noise effect, had already vanished by 2010.

**As expected (one line each):** the extra-point move shows plainly (I834) and from the coaches' choices alone (I835, narrowly); wind on long kicks shows from a source that never names it (I838); depth of target barely gives away the distance (H256, except on fourth down); movers are findable but weakly (H258); new coaches don't move the neutral pass rate (I840, as I752 found).

## The noise ceiling (room), test by test

Each test's room is the hidden target's own spread: the second-half margin's sd is 12.98 points (the baseline leaves 11.93; with pass rate, 10.80); yards to go on targeted passes 4.01; the season-level extra-point series moves 0.5 points a year before 2015 and 5 at the break; a season's home edge has a 90% interval about ±1.5 points wide, so a single season can't be ranked with confidence (I836's lesson). Fitting noise: every gradient-boosted fit used a fixed seed; the shuffled copies (H258, I843) give each test's own null band.

## The planted map and the CEO's two methods

**The completeness map (I841), Kepler's injection-recovery on our own designs.** Each effect was planted at a known size in real data, 100 times a size, and counted when the design's own rule found it:

| Design | Where it's used | 80% found at |
|---|---|---|
| Carry r (s against s+1, interval resampling pairs) | consistency, carry tests | r 0.20 at 200 pairs; 0.10 at 500; 0.08 at 1,000; 0.05 at 3,082 (the textbook within 0.02) |
| Partial r beside a base, resampling teams | gates (war, coaching-choices) | r 0.10 on 797 team-seasons (32 teams widen the textbook's 0.088 by about 14%) |
| A held-out gain that beats all 19 shuffled copies | the yardstick's `score_input` rule | +1.54% of the squared error on a 962-row board (59% found at +0.29%, 79% at +0.77%) |
| An absence cost beside the spread | matched absences (F633) | 3.0 points on 300 backup starts; 1.0 on 2,126 |

**What it means:** our r designs see what the textbook says they should, and no better. The killed ideas' written middles (r 0.05, gains of 0.05% to 0.5%) mostly sit below what the designs can see at the sizes they were run at. A kill on a small board was often "couldn't see", not "isn't there". That's I842's half-answer: of the 8 kills the map can read, 4 had under a 50% chance of seeing their own written middle. The other 266 killed rows no longer hold the middle Claude wrote before their test, so the rule's 30 couldn't be sampled; for the retro, a killed row should keep its written middle.

**One fault found and fixed in the map:** the first version of design 3 planted the effect in the candidate column, built from a residual fit on all seasons, so the plant was weaker in the scored seasons (r 0.07 instead of 0.15) and nothing was found. Planting into the target instead (the injection way) fixed it. A small P39 of our own: a planted check has its own design faults.

**Leave groups out (I846, the CEO's second method).** Group Shapley over five groups (the situation, the call, roles, who the players are, the opponent), 32 fits a target, fit 2016-2021, scored 2022-2024:

| Group | EPA (points of R²) | Success (points of R²) |
|---|---|---|
| Situation | +0.45 | +3.52 |
| Call | +0.14 | +0.28 |
| Roles | **−0.40** (−0.57 to −0.24) | **+0.42** (+0.32 to +0.52) |
| Players | +0.15 | +0.07 |
| Opponent | −0.06 | −0.04 |

On EPA all five groups explain 0.27% of a play, and nine role columns overfit it. On success, roles are the second-largest group after the situation. A planted role effect (+0.25 EPA with 3+ receivers against a light box) is recovered at 82%, so the method works. For credit questions, success is the target where roles show.

**The outcome-aware net, read backwards (I845, the CEO's first method).** A fake league: real 2018-2020 lineups, real outcomes shuffled across plays, skill of sd 0.6 yards a play planted in each player's yards, and EPA read from the yards by an outcome model fit on 2015-2017:
- ridge on the raw EPA: 53% of a true difference recovered (rank r +0.74);
- **ridge on the teacher's read** (EPA from the yards, turnover luck removed): **74%** (r +0.78);
- the student net on the teacher's read, credit by knockout: 55% (r +0.73).

The teacher, the part that knows the outcome, is what helps: it strips luck the lineup can't cause. The net adds nothing over a ridge. This is the method's best case: in the fake league turnovers are pure luck, while on real plays some are skill. I847 tests the teacher's read on real plays.


## The case against

- **H255 and H257 lean on the sequence of calls.** "The 3 calls before" is missing at the start of each team's game, which hints at the clock. H255's no-clock version still cuts 15.9%, so the clock isn't carrying it, but H257's yards-to-go cut (5.5%) is only just over its 5% bar.
- **I835 is narrow:** 2015's jump (+2.7) beats 2018's (+2.5) by 0.2 tries a 100. Another season's noise could have flipped it.
- **I836 used each season's own ratings instead of Elo** (Elo's walk-forward history starts in 2016). Within-season ratings hold both teams' strength fixed more tightly than Elo would, so the home edge is if anything cleaner.
- **I839's "backup" is a stand-in** (not the team's most-started QB that season), and the market's move is measured beside ratings fit on the same season's other spreads. A planned switch to a better rookie counts as a "backup".
- **I840's "new play-caller" is a stand-in**: a new head coach or opening offensive coordinator; who actually calls plays isn't in free data.
- **H259's sample** keeps players with a birth date in nflverse's player table (3,490 train, 1,992 test player-seasons), which drops some older players.

## Go / no-go

**Go.** There's signal everywhere it was expected, and the misses say something real. Two things this exploration found need the CEO's direction: whether known-truths ships the planted-effect tool as `pcf.validation.plant` (W37 asks for one), and whether the next look explains I839's disagreement between our matched absence and the market.

## The next look: can more data, or more of the same data, teach skill? (2026-12-15, I849-I853)

The CEO asked whether synthetic data, bootstrapping, duplicated plays with known changes, ensembles or a sampling-bias fix could let a model learn the noise of EPA. All five ran on I845's fake league (real lineups, outcomes shuffled, skill planted in yards), odds committed first (a2bf071). Scripts: `explore/nextlook.py` and its check, `explore/nextlook_check.py`. The league was rebuilt with new random draws, so its baselines read 50% (raw EPA) and 71% (the teacher's read) instead of 53% and 74%; every comparison below is within this run.

| Idea | What we tried | Result | Verdict |
|---|---|---|---|
| I849 | One net learns four outcomes at once (teacher's read, yards, success, turnover) | 49% (r +0.73) against the ridge's 71% (r +0.78); beats the same net on one target (38%) | killed |
| I850 | Each play copied with another play's situation, target re-read by the EP model | Recovery up (ridge 71% → 79%) but plain duplicates do the same (81%); rank r falls 0.782 → 0.774 | killed (artifact) |
| I851 | 50 bagged ridges; 10 bagged nets | Ridge unchanged; bagged nets 88% but rank r +0.625 against the ridge's +0.782 | killed |
| I852 | +1.5 yards planted on garbage-time plays | Naive credit moves 10% of a skill sd (bar 20%); a garbage-time control removes 54% and all of the tie to garbage share | killed by its letter; the control works |
| I853 | The learning curve, 2016-2024 | Follows Spearman-Brown; half a true difference shows after ~2,000 plays at 0.04 EPA, 161 at 0.08, 46 at 0.14 (teacher's read) | graduated |

**What this says against the frame.** We expected cleaner targets and more plays to be the only things that help, and that's what happened. The surprise is how easily the other tricks look like gains: copies, duplicates and bootstraps all raised "share recovered" by 8 to 50 points without adding any information. Each one either loosened the ridge's shrinkage (doubled rows act like a smaller penalty) or let an early-stopped net train longer (duplicated rows leak into its validation split). Rank r, which shrinkage can't move, fell every time. **The lesson for every later skill model: score recovery with rank r beside the slope, and give each variant its own tuned shrinkage**, or a free gain appears.

**Is EPA too noisy to ever learn?** No, but it can't be learned from one play. One play's EPA has an sd of 1.2, and a large true difference between players is 0.08 EPA a play. Skill shows up in the sum: n plays give a reliability of n/(n+k). Here k is about 160 plays for a 0.08 difference read from the teacher's target, and about 2,000 for a 0.04 difference. Removing turnover luck from the target cuts the plays needed 3 to 4 times. That is worth more than any of the modelling tricks above.

**The case against.** The fake league is the methods' friendly case: skill is planted in yards only, and the same everywhere on the field. On real plays, completion and pressure may carry skill of their own (which would help I849), and garbage time may change how players play (I852's bias would then be bigger than a flat +1.5 yards). The nets are small (32 hidden units, scikit-learn); a larger net with embeddings might do better, but nothing here suggests it beats the ridge on information.

## I847: the teacher's read on real plays (2026-12-15)

`explore/realplays.py`. One ridge each season, 2016-2024, on real lineup plays (286,438). Each player's credit comes from raw EPA and from the teacher's read: EPA predicted from yards and the situation, fit on 2012-2015 non-turnover plays. The question is which credit carries better from one season to the next, for players with 500+ snaps in both seasons. Shrinkage is chosen by cross-validation inside a grid of 100 to 100,000 (a first run's grid topped out at 3,000, where most picks landed; widening it moved the result by 0.005).

| Pairs | Raw EPA | Teacher's read | Difference (90%) |
|---|---|---|---|
| All (3,201) | +0.259 | +0.266 | +0.007 (−0.012 to +0.027) |
| Stayers (2,615) | +0.290 | +0.301 | +0.011 (−0.011 to +0.032) |
| Movers (586) | +0.101 | +0.089 | −0.012 (−0.063 to +0.037) |
| Offense / defense | +0.275 / +0.133 | +0.274 / +0.143 | −0.001 / +0.010 |

**Killed.** The fake league's gain doesn't survive real plays. Turnovers are only 2% of real plays, and the teacher's read and EPA correlate +0.88, so there's little luck left to strip. The fake league's 74% against 53% was also mostly a change in shrinkage: its rank r moved only 0.74 → 0.78, the same lesson as I850 and I851. The read did win the last six season pairs (2018→19 on), which is worth a recheck when 2025 opens, but on this evidence it doesn't pay.

**What went against the frame.** Two thirds of a player's year-to-year credit belongs to his team. Stayers carry +0.29 and movers +0.10. A lineup ridge doesn't fully separate a player from the scheme and the teammates he shares most snaps with. Every player-credit model should report movers on their own, and treat a stayer's carry as an upper bound on skill.

## The AKM look: players and team-seasons in one model (2026-12-15)

`explore/akm.py` (I854-I861, I863-I871), `explore/akm_i862.py` (I862's stand-in), `explore/akm_i861check.py` (I861's obvious-input check). The two-way model from labour economics (Abowd, Kramarz and Margolis): each play's EPA is the 11 offense players, the 11 defense players, the offense's team-season and the defense's team-season. Odds and pass rules were committed before the run (IDEAS.md, 5c9f9a7 and 7752457).

**Technical calls** (for the CEO's veto):
- One ridge for players and team-seasons. Team columns are scaled ×10, so their penalty is a hundredth of the players'; the players' alpha is picked on a held-out fifth (10,000 pooled).
- The per-season models (I856, I857, I858, I866) use one alpha for every season: 3,000. A first run picked it per season, and carry moved with it (0.20, 0.41 and 0.50 at 1,000, 3,000 and 10,000 on one season pair). The verdicts are the same at 1,000 and 10,000.
- I864's leave-one-out correction (Kline, Saggio and Sølvsten) is stood in for by the split-half covariance: odd and even games fit apart, each half at half the penalty. Fits use a tight solver tolerance (1e-6); see the re-run note below.
- I858 reads the team share as an intraclass correlation over team-seasons (one-way ANOVA, corrected for group size) with a team-season bootstrap. A first version used the plain between-share against shuffles, which is biased by small groups.
- I854's fake league plants skill in yards only. Completion and pressure can't be planted in shuffled whole plays without inventing play mechanics.
- I862 as written can't be estimated: a player × coach term is the player × team-season unless the coach moves too. It got a stand-in.
- I869 reads rookie deals as years 1-3 after the draft (the players table) instead of contracts.

| Idea | Question | Result | Verdict |
|---|---|---|---|
| I854 | Does the two-way model find planted truth? | Players as well as player-only (+0.697 against +0.693); team-seasons only +0.57/+0.58; with no team effect planted it still moves players' credit 23% of a skill sd | killed |
| I855 | Do teams with few movers leak more? | Bottom minus top third −23 points (−64 to +17); every team-season has 6+ movers | killed |
| I856 | Do movers carry more with team-seasons in? | +0.130 → +0.016 (−0.113, −0.181 to −0.047) | killed |
| I857 | Was the stayers' carry the team? | +0.254 → +0.030, gap to movers 0.124 → 0.014; but movers fall too | graduated, flagged |
| I858 | Which positions are mostly team? | OL 60%, WR 42%, DB 38%, LB 23%, DL 15%, TE 5%, RB −21%, QB −39% | graduated |
| I859 | The coach as the firm | 10 coach moves; carry +0.26, shuffles reach +0.64 | killed (too few) |
| I860 | Good players on good teams? | Yardstick blind: planted +0.30 read as +0.07, none as +0.06. Real +0.25/+0.16, unreadable | killed |
| I861 | Arrivals minus departures forecast next season | Offense partial r +0.136 (+0.025 to +0.272); margin +0.173; player-only ridge +0.062; snaps 0.000 | graduated, flagged small |
| I862 | Scheme fit (player × coach) | 0 of 586 movers followed their coach | killed (no test) |
| I863 | The QB distorts the others | WR variance −1.9%; effects correlate +1.000 | killed |
| I864 | Limited mobility inflates variance | Unpenalized: 41× too large but its interval spans zero. Ridge: +155% offense, +428% defense | killed by its letter |
| I865 | Injured weeks as an experiment | r +0.36 against random weeks' +0.39 | killed |
| I866 | Rookies start shrunk | Day 1-2 picks +0.0008 EPA a play, year 1 to 3 (+0.0001 to +0.0015); later picks +0.0002 | graduated, flagged small |
| I867 | The opponent as an omitted factor | r +0.989; schedule 2.2% of the variance | killed |
| I868 | Shrinkage hides rotational players | Real +0.05 against the null's +0.16 | killed |
| I869 | Sorting is the teams' doing | Rookies +0.177, veteran movers +0.111: the wrong way, on a blind yardstick | killed |
| I870 | RBs are the line's inverse | RB-OL error r +0.06; RB 7 of 8 | killed |
| I871 | What the team effect is made of | PROE + play action + motion 7.5% held out (2022-2024); PROE alone 10.4% (2016-2024) | killed |

**What went against the frame.** We expected the two-way model to split players from teams, using the players who change teams. It mostly can't. On the fake league, it finds planted team-seasons only at rank r +0.57. With no team effect planted at all, its team columns still take 23% of a skill sd from the players. On real plays, one model a season with team columns leaves almost no carry for anyone: movers fall to +0.016, stayers to +0.030. So F747's lesson holds from the other side. A lineup ridge can't say how much of a player's credit is his and how much is his team's. The movers are the only clean read, and they carry +0.13 at most.

**What matched, in one line each.**
- The line is the most team-shaped group (I858, as F745).
- The opponent averages out over a season (I867).
- The QB's credit sits in his team when he has no column (I863).

**The one payoff.** I861: a team's arrivals minus its departures, valued by the pooled two-way model fit only on earlier seasons, forecast next season's offense. Partial r is +0.136 beside this season's EPA, and +0.173 for the margin. The player-only ridge does half as well (+0.062), and snap share alone does nothing. Pooling across seasons with team-seasons apart is what helps. It's one test, beside this season's own number only (not Elo or the line), and it reads who arrived from next season's participation. It needs a build to confirm it point-in-time.

**A result that changed at a re-run.** I864 passed on the first run (+293%) and failed on the second (+4,100%, interval across zero). The difference was the solver's tolerance and the halves' penalty. Near-unpenalized player effects on lineup data are so noisy that their split-half covariance is close to zero. The ridge's read is the useful one: 39% of offense credit variance and 19% of defense's is signal.

**The case against.**
- The fake league plants skill in yards only, at 0.6 yards, and team effects at 0.8. Real team effects may be bigger, and real skill may live in completion and pressure. Either would change I854.
- I860's yardstick failed, so nothing here says whether good players end up on good teams.
- I861's gain could be roster news the market already prices.
- I866's gap is tiny in EPA, and it rests on survivors. The later picks are the only control.

### I872: I861 point-in-time, beside Elo and the line (2026-12-15)

`explore/akm_i872.py`. Who arrived and who left now comes from each team's week-1 active roster (weekly rosters, known before kickoff), not from next season's participation. Each player is valued by the two-way model fit through the season before and weighted by his snap share that season. Forecast seasons 2018-2024.

| Read | Partial r (90%) |
|---|---|
| Weeks 1-4 margin, beside the closing spread and Elo (the pass rule) | −0.004 (−0.089 to +0.083) |
| Weeks 1-4 margin, beside Elo only | +0.039 (−0.043 to +0.127) |
| All weeks, beside the spread and Elo | +0.020 (−0.017 to +0.057) |
| W32: offense EPA a play, weeks 1-4, beside implied points and Elo | +0.039 (−0.021 to +0.095) |
| Season margin a game, beside this season's and Elo's week-1 rating | +0.147 (+0.036 to +0.264) |

**Killed by its letter: real, and the line already has it.** At the season level, point-in-time, the roster net adds to Elo, and more than it adds to last season's margin alone (+0.102). It runs against Elo (r −0.20): good teams lose players, and Elo's regression to the mean only partly knows which ones. Game by game, beside the closing spread, it adds nothing. The market prices roster turnover. So it's a feature for our own team ratings, not a betting edge.
