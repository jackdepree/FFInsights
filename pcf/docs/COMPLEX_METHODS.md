# Complex methods: do we have the data, what blocks us, and what VOE taught us

> The CEO, 2026-12-09, asked three things before any new product:
> 1. Do we have the data for a sophisticated, causal, machine-learning project that synthesizes what we've learned?
> 2. What are the limitations, and how far can we shrink them?
> 3. What was the process that took VOE from five failed looks to an expert that works, and can we apply it to bigger projects?
>
> This page answers all three from the record (`RETRO.md`, `FINDINGS.md`, `projects/voe/`) and a count of the raw data (seasons ≤2024; the vault stayed sealed). It ends with four pitches for a causal project (unranked; the CEO picks), and one tempting but bad one.

## The short answer

1. **Yes, for some questions.** Free data holds several natural experiments big enough to use: players who change teams (12,600 between seasons, 4,565 within one), absences (18,000 Out or Doubtful report rows), draft slots (6,387 picks since 2000), coaching changes (staff tables for 2006-2024), weather and referee assignments. It also holds 874,000 plays (434,000 with who was on the field), which is enough for neural nets at the play level, and only there.
2. **The blockers are known:**
   - the noise of a single play;
   - players who always play together;
   - who plays not being random;
   - no tracking or film grades;
   - participation arriving only after the season;
   - only about 60 team-seasons a side in any test window.

   Each can be shrunk, but none removed. The data can't give truly random knockouts: the one football has (COVID and suspension games) left 9 QB games (I97).
3. **VOE got past its wall by changing what it measured and who got the credit, not by a cleverer model.**
   - Five looks changed the model and the outcome, and all stalled.
   - Then a dossier named the limits and studied how PFF, nflWAR and basketball's adjusted plus-minus beat the noise.
   - A cheapest-first ladder then changed one design choice at a time: credit each player's own job, measure him against his own position group, pool three seasons.
   - The causal estimators tried along the way (double machine learning, synthetic control) lost.

   **The lesson for complex projects: the causal edge is in the design (who is compared with whom), and the estimator comes last.**

---

## 1. Do we have the data?

### The natural experiments in free data

A natural experiment is something that changes for reasons unrelated to the outcome, so it can stand in for a coin flip. These are the ones the free data holds (counts from the raw files, 2024 and before).

| Natural experiment | What varies, and why it's close to random | How much | Methods it opens | A question it can answer |
|---|---|---|---|---|
| **Players who change teams** | The same player, a new team: his skill stays, his teammates and scheme change | 12,600 between seasons; 4,565 within a season (rosters 2002-2024); 1,557 trades | Difference-in-differences; within-player comparisons | What belongs to the player and what to his team (already PCF's best tool: F441, F442, P33) |
| **Absences** | A starter out, with the rest of the team the same | 84,700 report rows, 18,000 Out or Doubtful (2009-2024); game-day inactives from 2019 | Case-crossover matching (I603, graduated); synthetic control (lost, F453); instruments | What a player is worth to his team, as a knockout |
| **Unannounced absences** | A lineman ruled out late, or hurt early in a game: the market and the coaches couldn't plan for it | Hundreds a season (F590) | Instruments; event studies | The causal cost of losing a player, cleaner than announced absences (P32) |
| **Draft slots** | The last pick of round 1 and the first of round 2 are similar players, but one has a first-round contract (and its fifth-year option) | 6,387 picks 2000-2024; snaps from 2013 | Regression discontinuity | Do teams play high picks because of the pick (a sunk cost), not the play? |
| **Coaching changes** | A new coordinator or head coach, the same players (mid-season firings are the sharpest) | Staff tables 2006-2024 (Wikipedia, signed off) | Event studies; difference-in-differences | What a play-caller causes (P1 says habits follow him) |
| **Weather** | Wind and rain come from the sky, not the game plan | Forecasts 2022-2024, observed weather 1999 on | Instruments (wind moves the pass rate) | Does throwing more cause winning, once the game's course is removed? |
| **Referee assignments** | Crews are assigned, not chosen | Officials 2015-2024; referees in schedules 1999 on | Instruments | What penalties cause (a referee's penalty rate repeats, r +0.30) |
| **Rule changes** | League-wide shifts (roughing the passer 2018, kickoffs 2024) | A handful of dates | Interrupted time series; difference-in-differences against unaffected plays | Breaks in charted stats (scorekeeper's breaks, F621) |
| **The schedule** | Byes, short weeks, kickoff times are set by the league | Every game | Matching | Rest and travel (mostly priced by the market: I683) |

### The data scale for machine learning

| Level | Rows | Enough for |
|---|---|---|
| Play (pass and run plays, 1999-2024) | 874,000 | Neural nets, boosting, learned representations |
| Play with who was on the field (2016-2024) | 434,000 | The same, with personnel |
| FTN charting (2022-2024) | 138,000 | Charted context (play action, motion, blitz) |
| Player-game snap counts (2013-2024) | 298,000 | Usage models, matching |
| Game (1999-2024) | about 6,600 | Linear models; neural nets overfit |
| Team-season, one side, a test window | about 60 to 190 | Least squares and shrinkage only (F447: trees lose, the lasso ties) |

**Neural nets belong at the play level.** Every time PCF tried one on a season-level target it lost (F47, H92; the diffusion models H85 and stabilization's), because a season-level window has a few hundred rows. The play level has nearly a million.

### What free data can't see

- **Tracking:** routes, separation, the block that won. Big Data Bowl is off the table.
- **Film grades:** PFF's human grade of every player on every play. This is PFF's whole edge on WAR (the VOE dossier, §8).
- **Live participation:** who was on the field arrives after the season.
- **The covering defender:** H179 and F450.
- **The reason for most absences:** whether it was planned, rest or injury severity.

---

## 2. The limitations, and how far each can be shrunk

| # | Limit | What it does to us | How to shrink it | What can't be fixed |
|---|---|---|---|---|
| L1 | **Noise in one play.** EPA a play is mostly luck | Player values barely repeat | Credit each player's own job, on the outcome nearest his job (VOE's F440); pool seasons; priors from box stats | A season is ~33,500 plays for 32 teams; some traits never settle |
| L2 | **Players who play together.** Starters share 95% of snaps | Credit can't be split by on/off comparisons | Credit by job; shrinkage; movers | Offensive linemen stay a unit (F446) |
| L3 | **Selection.** Who plays, gets hurt or gets traded isn't random | Before-and-after effects are mostly regression to the mean (F555) | Matching on form (I603), unannounced absences (F590), movers, two designs that must agree | No true randomization exists: the closest (COVID and suspension games) left 9 QB games (I97, killed) |
| L4 | **The team carries offense.** A QB's or back's value doesn't follow him (F442: kept 2% and −9%) | Offensive "player value" is partly the unit | Value the unit first, then the player within it (F10, F416); style measures do travel (P33) | Separating a QB from his line and receivers needs tracking |
| L5 | **Small windows at the target.** About 60 team-seasons a side per test window | Complex models overfit; intervals are wide | Fit at the play level, test at the team level; pool seasons | Only nine seasons have participation |
| L6 | **Participation is post-season only** | Live models can't see who was on the field | A retrospective value as a prior for a live one (F449 keeps two thirds) | — |
| L7 | **The market and Elo at the margin** (P31) | Team and game inputs don't pay beside them | Aim at targets the market doesn't price: players, props, dynasty, the line's move | The closing line is efficient (the market's two looks) |
| L8 | **Many tries** | Something clears by chance | Pass rules before every run; shuffled copies; seasons that didn't pick it; the sealed 2025 vault | — |
| L9 | **What we don't see** (tracking, film, the coverage call) | Some questions can't be asked | Charting (FTN), roles, NGS weekly aggregates as stand-ins | The stand-ins fail 60-70% of the time (P28) |

**How PFF gets past L1 and L2:** humans grade every player's own job on every play. That makes the outcome dense and close to the player. **Our free equivalent is what VOE's sixth look found:** count each player's own job (sacks and hits for a rusher, deflections for a defender, yards over expected for a carrier) and compare him with his position group. It works where the box score names the player (defense, the ball carrier), and not where it doesn't (linemen, coverage).

---

## 3. The VOE case study: six iterations

| # | Date | What changed | Result | What it taught |
|---|---|---|---|---|
| 0 | before PCF | The old VOE notebook: a slot model switched off one player at a time | Its slot model explained 0.0-0.2% of a new play; its 0.80 repeat was a leak or a bug | A knockout design is right in spirit, but needs an outcome that isn't noise |
| 1 | 2026-11-19 | Plus-minus with shrinkage (H69); a player against his spot (H70); in-game injuries (H72) | Values repeat 0.27 for stayers, **0.03 for movers**; the QB is the exception (+13.9%) | **Most "player value" is his team.** The mover test is the truth serum |
| 2 | 2026-11-19 | Each player's own ratings plus the play's plus-minus sum (H75) | A lasso on plain sums: **+7.9%** on the roster-change test | Simple sums beat structure |
| 3 | 2026-11-20 | Games missed, to size each rating (I73) | Absences give sizes, but they're noisy and starters rarely miss | Knockouts need many clean absences |
| 4 | 2026-11-21 | Success instead of EPA as the outcome (H89) | Failed: EPA wins (F35) | A smoother outcome that throws away yards loses |
| 5 | 2026-11-22 | Predictable plays (H90); a below-average reference (H91); a small neural net (H92) | All failed (F46-F48) | **"The play is the problem, not the model."** Parked |
| — | 2026-12-03 | **The dossier** (the CEO: "compile the dossier before any tests") | Named limits L1-L7; studied PFF, nflWAR, baseball WAR and basketball's adjusted plus-minus; matched the causal toolbox to the limits | **Common tricks:** credit only the involved, a dense outcome near the player, priors, more seasons |
| 6 | 2026-12-03 | A cheapest-first ladder, one change a rung: priors (I445, failed) → smoothed EPA (H178, held, mostly look-ahead later: I453) → **credit each job (I447: defense positive for the first time)** → hybrid (I448, failed) → seasons that didn't pick it (I449, held) → **against the position group (I454: defense's interval above zero for the first time)**, pooled seasons (I450), nearer offensive jobs (I452) | +4.7% → +6.3% → +8.0% | The wins were design choices about **what is measured and who gets the credit** |
| build | 2026-12-06 | The ladder, shuffled copies, the earlier seasons, the causal arms (double machine learning on rotators, synthetic control on long absences) | **+9.0% both sides; beats all 20 shuffled copies**; defense's job values travel (pass rush kept 94%); DML and synthetic control lost (F452, F453) | The estimators added nothing; the design carried it |

### The pattern

**Where it started:** a model with every player on the field, the play's result as the outcome, and the league as the baseline.

**Where it ended:** each player's own job, on the outcome nearest his job, against his own position group, over three seasons, in least squares.

**How it got there:**
1. **Iterations 1-5 changed the method on the same design:** the outcome's form, the weights, the reference, a net. Five times, nothing got past the noise. PCF's strongest pattern says the same everywhere (P4: cleverer methods tie the simple version, or lose).
2. **The turn was a stop, not a test.** The dossier named each limit and asked how others beat it. Every rung of the sixth look then came from that list.
3. **The wins were design choices:**
   - who gets credit (the involved player, not all 22);
   - what outcome (the one nearest his job);
   - against whom (his position group, which acts as a control group);
   - over how long (three seasons).
4. **The guards made it trustworthy:**
   - pass rules written before each run;
   - one change a rung;
   - seasons that didn't pick it (I449);
   - an earlier-seasons refit that caught a look-ahead (I453);
   - 20 shuffled copies.
5. **The causal estimators came last, and lost.** That is not a verdict against causal inference. Football's knockouts are rare and confounded, so a clever estimator on a bad comparison stays bad. The causal results PCF does have all came from **designs**:
   - movers (F441, F442, P33);
   - matching on form (I603: the starting QB's absence costs 0.059 EPA a play and 3.1 points; the plain before-and-after understates it, F633);
   - the scorekeeper's road-only rates (F621).

### Applying it to bigger projects: a proposed protocol (a workflow change; the CEO accepts, edits or rejects)

**The dossier ladder**, for any project that aims at a complex or causal method:
1. **The dossier first:** findings, hunches and open ideas that bear on it; the named limits; how others solve it; each causal design matched to the limit it attacks (VOE's §5-§8). This happens before any test.
2. **Decide the design before the estimator:** what is measured, who gets the credit, against whom, over how long.
3. **A cheapest-first ladder,** one change a rung, with a pass rule before each.
4. **Every causal number needs two designs that agree,** for example matching and movers, plus a placebo (fake event dates, shuffled copies).
5. **Confirm on seasons that didn't pick it.**
6. **The complex estimator is the last rung.** Neural nets, double machine learning and synthetic control enter only once the design is right, and must beat the simple version (rule k).

**The record behind it:**
- P34: new designs and new targets pay; new methods on old columns are running dry.
- P4: methods tie or lose.
- VOE: the design carried the gain.

---

## 4. What the record says about each complex method

| Method | Where PCF tried it | Result |
|---|---|---|
| Neural nets (MLP) | VOE's fifth look (H92), retro 1 | Lost to the lasso (F47). Season-level rows were too few |
| Diffusion models | H85; stabilization | Worse on all 11 outcomes; lost to a ridge on its own inputs |
| Boosted trees | VOE's build, dline-play, aging, td-expert | Lost or tied, except players' next-game touchdowns (td-expert) |
| Double machine learning | VOE's build, rotators (I77) | Lost: repeats 0.07, adds nothing (F452) |
| Synthetic control | VOE's build, long absences (I78) | Lost to a plain before-and-after (F453) |
| Propensity weighting | I93 (night batch N7) | Graduated in part: the calls' propensities hold as a description, but weighting by them failed (P2) |
| Instruments ("Mendelian randomization") | I97 | Never run: the free data mark 9 random QB absences (killed by its data check) |
| **Case-crossover matching** | I603 (D9) | **Graduated:** the QB's matched cost (F633) |
| **Movers as a natural experiment** | Throughout | **PCF's cleanest ownership findings** (F10, F441, F442, P33) |
| **Difference-in-differences** | Scorekeeper's moves; play-callers who change teams | **Held:** the stadium's scorer (F621); habits follow the coach (P1, F385) |
| **Earlier-seasons fits** | W27 | **Caught look-ahead** that changed a verdict (H178 → I453) |

**Read plainly:** the designs that compare like with like have paid. Heavy estimators on season-level rows haven't. Neural nets haven't yet been tried where the rows are: the play level.

---

## 5. Pitches: a sophisticated causal project

These are W34-style pitches. Each joins findings and ideas we already hold, names the gap it fills, brings a causal design, and says what it would feed. They name gaps and methods, never hunches, so they don't anchor yours. They come unranked, and a pick still goes through the kickoff.

### A. PCF WAR: what every player is worth, in points and wins, checked by knockouts
- **Joins:**
  - VOE's job values (F440-F443);
  - qb-talent's value in points (an average starter is worth +4.6 points a game);
  - line-play's and dline-play's unit ratings;
  - availability's games-played forecast;
  - the matched-absence design (I603, F633);
  - replacement level (F445).
- **The gap:** one currency across positions. Today we can't say a pass rusher is worth X points a game against a receiver's Y.
- **The design:**
  - Credited values are turned into points through a team model.
  - **Validated by knockouts:** when a player out of the lineup was worth X, the matched-absence design should find the team losing about X.
  - Movers check that it travels.
  - Unannounced absences (F590) give a third, cleaner design. Two of the three must agree.
  - Neural nets at the play level could sharpen the "expected" that values are measured over.
- **Feeds:** dynasty and fantasy values; injury pricing for the market (H202's lean); the game simulator. Cadence: retrospective, plus an in-season prior.
- **Limits:** offense's value is partly the unit's (L4), so linemen and backs come out as unit shares, and the QB dominates.
- **Odds:** 70% a go; 40% it ships something used downstream.

### B. The draft-slot discontinuity: what a draft pick causes
- **Joins:** aging (years in the league is the clock: F140), player-opportunity, availability, P13 (bodies and usage hold) and P34 (new designs pay).
- **The gap:** we can't say whether a player's snaps come from his play or from what the team paid for him. That matters for rookies, dynasty and second contracts.
- **The design:** a regression discontinuity at the round boundaries (the last picks of round 1 against the first of round 2: similar players, different contracts), with a difference-in-differences over years 1-4, and placebo cutoffs inside rounds. Economists have found sunk-cost effects like this in the NBA (Camerer and Weber, 1999).
- **Feeds:** prospects, player-opportunity, dynasty values. Cadence: offseason events.
- **Limits:** about 10 players a side of each boundary a year; snaps start in 2013, so the outcome window is 2013-2024.
- **Odds:** 65% a go; 35% it ships.

### C. Coaching choices as treatments: what a play-caller's decisions cause
- **Joins:**
  - P1 (habits follow the play-caller), F385;
  - F409 (safe calls and winning are linked only through the game's course);
  - environment's wind effects (F150-F155), the coaches table;
  - I400 (tendencies within down bins).
- **The gap:** we know how coaches call games, not whether calling them differently would win more. The game simulator will need a calling policy, and the "should" part is untested.
- **The design:**
  - matching on situation for fourth-down and two-point choices (win probability after the call);
  - wind as an instrument for the pass rate;
  - coordinator changes as event studies;
  - double machine learning at the play level, where the rows exist.

  Romer (2006) is the classic case that coaches under-go on fourth down.
- **Feeds:** the game simulator's calling policy, play-caller, betting on coach-change games. Cadence: retrospective, plus in-season.
- **Limits:** the game's course confounds everything (that's why it's causal); the market may already price coaching changes (P31).
- **Odds:** 60% a go; 25% it ships.

### D. One learned expectation for every play: neural nets where the rows are
- **Joins:** context-live and context-retro's expectations, VOE's smoothed EPA (H178, I453), xYAC, and every "over expected" in PCF.
- **The gap:** a dozen separate "expected" models, each fit its own way. A better shared one would lift every over-expected measure at once.
- **The design:** a neural net on 874,000 plays (434,000 with personnel), fit on earlier seasons only, against boosting and the current models. **Its test is downstream:** does every over-expected measure repeat better and forecast better with it? It's not causal by itself. It's the "expected" that causal designs subtract.
- **Feeds:** context, VOE, PCF WAR (A), opportunity quality. Cadence: retrospective, plus in-season.
- **Limits:** P4 (methods tie); a better fit may not mean better leftovers.
- **Odds:** 55% a go; 20% it ships.

### The tempting but bad one: one deep network over every expert, straight to fantasy points (or to beat ECR)
- **The appeal:** it uses everything at once, and it's the most "AI."
- **Why it's bad:**
  - the target has few rows once history is required;
  - the experts' outputs are collinear;
  - stacked outputs leak easily (rule e);
  - the record says it loses to a lasso (F47, P4).
- **Worst of all, it can't say why.** It's the opposite of causal. It's the version that looks sophisticated and teaches nothing.

---

## What it would take from the CEO

- Which pitch or pitches go to a kickoff. That's a taste call, and the kickoff still comes first: the usual way, analogies, the data menu, then your hunches.
- Whether the dossier ladder becomes how complex projects run.
- Anything this page left off the limitations.
