# dline-run: the front's run defense, rebuilt

> **Status:** idea, kicked off 2026-12-02 in the strategy chat (the CEO: "Let us start the d-line rushing work now."). The usual way and the analogies are below; the CEO's hunches come next, before Claude gives any view.

## Why now

- **It hurts downstream.** In team-strength's limits look (2026-12-02), removing dline-play's run rating (`front_run_next_game`) from bottom-up *improved* next game's margin by +0.84% (90% +0.49 to +1.20). It was the only part that hurt.
- **It measures one narrow thing.** dline-play's run rating is built on **stuffs**: a designed run for no gain or a loss. Its gains were mostly over the league average; beside last season's team stuff rate, it added only +0.54% (dline-play RESULTS).
- **Its open question.** dline-play's results said free data's player run measures were too weak, and that FTN's charting might add run fits (RESULTS, "what could be improved", 3).
- **Unused data.** FTN charting (2022 on, play by play, about 14 days after a game) has been used for blitzers and pass rushers only. Its run fields haven't been read.
- **The CEO's direction** (2026-12-02): "look at some unused charting data and see if we can build maybe some play-by-play interaction effects or some conditions to better establish the defensive line's run rating."

## The usual way

Professionals rate run defense play by play, against what the play should have gained.
- **PFF** grades every defender on every run from film: did he hold his gap, shed the block, make the stop.
- **ESPN's run stop win rate** counts how often a defender beats his block within 2.5 seconds.
- **Next Gen Stats** sets each run's expected yards from where the 11 defenders stand at the handoff. Run defense is then yards allowed under that expectation (rushing yards over expected, flipped).
- **Teams** add the box count (how many defenders were near the line), the front's alignment, and the yards before contact, which split the line's work from the back's.

The common thread: **the outcome is set against the situation the front faced** (box, formation, down and distance, the run's direction), and credit is split between the front and the back seven.

## Two analogies to think with

1. **A goalkeeper's goals saved above expected (soccer).** Each shot gets an expected-goal value from where it came from. A keeper is rated on goals allowed under that sum, not on saves. A front is the same: each run has an expected gain from its situation, and the front is rated on yards it held below it. Stuffs alone are like counting only the keeper's spectacular saves.
2. **Frequency and severity (insurance).** An insurer prices claims as how often (frequency) times how big (severity), and the two have different causes. A run defense has both:
   - **frequency:** stuffs, losses, short gains;
   - **severity:** the long runs that get through.

   dline-play rates frequency only. The run rating may hurt because severity is what decides the margin, and it may belong to someone else (linebackers, safeties, the box count).

## The CEO's hunches (2026-12-02, word for word)

| # | The claim | The CEO's words | CEO | Claude |
|---|---|---|---|---|
| H172 | Plays sorted into categories (down first), each measured several ways, give stable, predictive run-defense features | "to me, I always have the instinct to break down and categorize plays and then create metrics for rates of various measures. I know my track record is not too great in this line of thinking. But to me, it accurately reflects the different styles, issues, and strengths of defenses (and of course offenses). So for example I would want to know the rush yards per down, the average gap between rush yards and yards to go for each down, the rate that a run reaches 20 yards or more on each down, the variance of rush yards per down. For that example I used rush yards binned by down and applied various units of measure. I am 30% confident that if we continue this pattern of categorization and measurement we will find stable and predictively powerful features." | 30% | 20%, about +0.3% (80% −0.5% to +1.0%) |
| H173 | The same categories, interacted with the opposing line's, predict each run better than averaged rushing yards | "I am also 30% confident that if we follow the same categorization and measurement pattern that we can use interaction effects to compare with the opponent offensive line to predict each rush better than overall rushing yards averaged. I think the new look at d-line expert needs to focus on bottom up transformations of the data through the play by play lens." | 30% | 15%, about +0.05% a run (80% −0.2% to +0.3%) |
| I434 | (H173's plain twin, Claude's idea) the two sides' category rates, added, beat plain yards a carry | | | 35%, about +0.1% a run (80% −0.2% to +0.4%) |

**The direction:** bottom-up transformations of the play-by-play, not another team rate. The CEO, the same day: "I think we still need to incorporate roles and archetypes into this play by play view. Plus, do we have positional data about where each lineman lines up or what gaps they cover?"

**What free data has on where linemen line up** (Claude, 2026-12-02):
- **No alignments or gap assignments.** No free source says which gap or technique each lineman plays. That takes tracking or film.
- **Where the run went:** play-by-play's `run_location` (left, middle, right) and `run_gap` (end, tackle, guard), every season. It's the ball's gap, not each defender's.
- **The box:** participation's `defenders_in_box` (2016-2025, after the season only) and FTN's `n_defense_box` (2022 on, about 14 days after the game, usable in season).
- **Who was on the field:** participation's `defense_players` and `defense_positions` (after the season only), joined to roles-archetypes' role table (2016-2024, retrospective).
- **Depth charts:** each lineman's listed spot (DE, DT, NT, OLB), daily from 2025, weekly before.
- **The only alignment source:** the Big Data Bowl's tracking (a one-time research download, part of some 2022 season weeks). Pre-snap x, y for all 22 would give each lineman's alignment. It's a new data source, so it needs the CEO's sign-off (charter).
- **Timing (rule m):** roles and who was on the field are known after the season only. An in-season run rating can read them only from completed seasons, as a prior. A retrospective run rating could use them in full.

## The CEO's answers (2026-12-02)

> I think the in-season expert can use our participation expert model that outputs probabilities for each player on each play too. So I think this expert should be both within and between seasons. No need to download the big data bowl stats. Do all three methods. I am 40% confident that there is a consistent interaction effect between the roles and archetypes values for each player and the measurements for the binned rushes based on gaps and direction of the run. We can find that when a run goes toward a defender that specializes in run defense that the run is less likely to succeed when compared to a run that went towards a player that specializes in pass rush.

- **Both cadences:** an in-season run rating (who was on the field from participation-live's chances, known the morning after; roles from completed seasons) and a between-seasons one (participation and the role table in full). Two experts or two variants, per rule m.
- **No Big Data Bowl.**
- **All three methods** (below).
- **H174 (40%):** a run toward a run-defense specialist succeeds less than one toward a pass-rush specialist.

| # | The claim | CEO | Claude |
|---|---|---|---|
| H174 | A run toward a run specialist succeeds less than one toward a pass-rush specialist | 40% | 25%, about 2 points of success rate (80% −1 to +5) |
| I435 | (H174's plain twin, Claude's idea) more run specialists on the field lower run success, whatever the direction | | 45%, about 1.5 points per sd (80% 0 to 4) |

**How "toward" is read (a technical call, for veto):** depth charts list the ends by side (LE, RE), and the play-by-play gives each run's side (left, middle, right) and gap (end, tackle, guard). The offense's left is the defense's right. A run to the end or tackle gap is "toward" that side's end and outside linebacker; a run up the middle (guard gap) is toward the interior linemen. Depth-chart sides are the listed ones, not the play's alignment (fronts flip to the strength of the formation), so this is a noisy reading, and noise pulls H174 toward zero.

**The CEO's fix (2026-12-02):** "You can also use historical rushing directions on tackles to assign where a player was during the play. I think combining both the depth chart info and the tackle+rush direction will give the correct and reliable answer to where each player lines up on the defensive line. Yes you may start the exploration". Each defender's side is read from his own past tackles: the share of his run tackles (solo, assisted, for loss) on runs to the offense's left against right, and up the middle against outside, from games before this one only. It is joined with the depth chart's listed side; where the two disagree, the tackles win once he has 10 or more run tackles (a technical call, for veto). The exploration reports how often the two agree.

## What we expect (the frame, written after the hunches)

**A goalkeeper behind a back four.** The front is the keeper: it owns the stuffs and the short gains (frequency). The long runs (severity) get past it and are the second level's: linebackers, safeties, the box count. So:
- yards under expected per run will repeat less than stuffs did (a front's stuff rate is mostly its own; yards carry the back seven's noise);
- the box count and the situation will explain more of a run than any front rating (the offense picks its runs against light boxes);
- dline-play's run rating hurt bottom-up because stuffs aren't what decides the margin; a severity-aware rating should at least tie, not hurt;
- roles will matter more on the field than by direction: who is out there (I435) more than where the run went (H174), since the listed side is a noisy guess.

## Methods (the CEO, 2026-12-02: "Do all three methods")

1. **The ladder (H172, H173, I434).** Designed runs (no scrambles or kneels), 2016-2024. Each defense's and offense's rates by down: yards a carry, yards less the yards to go, the 20-yard rate, the spread of yards. Season to date, shrunk to the league; walk-forward. Each measure's consistency (split halves, odd against even games, stepped up to a season) and its add beside dline-play's rating and each side's plain yards a carry. Then H173: front × line interactions in the same bins.
2. **Expected yards first (H174, I435).** Each run's expected yards and success from its situation: down, distance, field position, score and time, the box (participation after the season; FTN's box in season from 2022), the run's side and gap. The front's rating is then yards and success under expected. Roles join here: the run-specialist weight of who was on the field (participation-live's chances in season, participation after it; the role table from completed seasons in season), and of the defender the run went toward.
3. **Exploratory: each run's whole distribution.** One ordered model gives each run's chances of a loss or no gain, 1-3 yards, 4-9, 10-19 and 20 or more, with each front's shape (frequency and severity apart). It assumes a front's shape repeats better than its average. Cost: a session; ordered logistic, walk-forward.

**The target for "pays":** each run's success (EPA above zero) and yards, per run; and, at the game, the front's run EPA allowed (team-strength's unit check). The yardstick beside both: dline-play's `front_run_next_game` and each side's plain yards a carry. A tie goes to the simpler (rule k): plain yards a carry.

## The noise ceiling (first)

How much each run measure repeats within a season, by down; how much a run's yards a hindsight model with the box and the situation explains; the shuffled-copies size.

## Pass rules (written 2026-12-02, before any test)

| Bet | Held if | Pays if |
|---|---|---|
| H172 (CEO 30%, Claude 20%) | At least one category measure repeats (stepped-up split halves 0.5 or more) **and** clearly adds (90% interval above zero) to the front's run forecast beside dline-play's rating and plain yards a carry | The same add, on run EPA allowed at the game |
| H173 (CEO 30%, Claude 15%) | A front × line interaction in the bins is clear and beats the additive forecast per run | Clearly, per run |
| I434 (Claude 35%) | Both sides' bin rates, added, beat each side's plain yards a carry per run, clearly | The same |
| H174 (CEO 40%, Claude 25%) | The run-specialist weight of the defender the run went toward lowers success, clearly, beside the on-field weight (I435), and has the same sign in 2016-2019 and 2020-2024 | It adds to the expected-yards forecast per run, clearly |
| I435 (Claude 45%) | The on-field run-specialist weight lowers success, clearly, beside the box and the situation | The same |
| Method 3 | A report: does the distribution model's front shape repeat better than the mean (split halves), and does it beat method 2's expected success per run | |

Intervals resample season-weeks (2,000 draws), as team-strength did. Discovery only; the 2025 vault stays closed.

## The second round (2026-12-03, before any test)

> The CEO, after the exploration: "Did you test other \"binnable\" categories like win probability or yards to go or distance from goal line? We can make bins out of almost any foundational and underlying feature of football. I would like to continue to brainstorm different ways to improve dline run ratings". Then: "I love 1, 2, 3, 4, and 5. I am 60% confident that bins will give us at least one strong predictor." "We can decide how to spot check team-strength later, not now." No Big Data Bowl.

**The bets:**

| # | Claim | CEO | Claude | Held if |
|---|---|---|---|---|
| H175 | Bins beyond down give at least one strong predictor | 60% | 20%, about +0.03% a run (80% −0.01% to +0.10%) | One bin's front rate repeats 0.5 or more (stepped up) **and** clearly adds per run (yards or success) beside the base (situation, run cell, box, both sides' plain yards a carry, dline-play's rating). **Pays:** the same add at the game (the front's run EPA allowed) |
| I436 | (H175's plain twin) pooled bin adjustments | | 35%, about +0.02% (80% −0.01% to +0.06%) | At least one cut's front x bin adjustments survive the tuned shrinkage, repeat 0.3 or more, and clearly add per run |
| I437 | A severity half for dline-play's run rating | | 50% no longer hurts; 15% clearly helps; about +0.1% (80% −0.6% to +0.8%) | Team-strength's bottom-up margin (2021-2024) with stuff + severity ties or beats bottom-up without a run part |
| I438 | A shape rating | | 40%, about +0.3% at the game (80% −0.1% to +0.8%) | Clearly adds at the game beside plain yards a carry and dline-play |
| I439 | EPA prevented, weighted by leverage | | 20%, about +0.1% (80% −0.3% to +0.4%) | Repeats better than unweighted, and clearly adds at the game |

**The cuts for H175 and I436** (each tested on its own):
- yards to go: 1-2, 3-6, 7 or more;
- field position: backed up (own 1-20), open field, opponent's 21-40, red zone 6-20, goal to go or inside the 5;
- win probability (the offense's, before the play): under 25%, 25-75%, over 75%;
- the box: 6 or fewer, 7, 8 or more;
- formation: under center, shotgun or pistol;
- offensive personnel: one back and one tight end, two or more tight ends, other;
- run direction: inside (middle and guard gaps) or outside.

Each bin's front rate is measured four ways (yards a carry, yards less to go, success, the 20-yard rate), to date, shrunk to the league's rate in that bin. The repeat threshold is 0.5, the same as H172's. With 7 cuts x about 3 bins x 4 measures, about 80 rates are tried, so a single clear add is read against that count: it should also hold in both halves of the seasons (2016-2019, 2020-2024) to count as strong.

## The third round: the rusher and the schedule (2026-12-03, before any test)

> The CEO: "Have we tested or included the offense's (opposing) rushing performance? If a d-line is going up against a good rusher then we would obviously expect them to preform poorly against that offense." Then: "I am 40% confident to cover the rusher as an adjustment. Test now. Close h175 as failed"

| Bet | CEO | Claude | Held if |
|---|---|---|---|
| H176: a front's run rating should adjust for the rusher it faces | 40% | 45%, about +0.05% a run (80% −0.01% to +0.15%) | **Real:** the ball carrier's rating (his yards and success over expected to date, all earlier games, shrunk by 100 carries) clearly adds per run beside the base (the expected run, both sides' plain yards a carry, dline-play), with a gain above zero in both halves. **Pays:** the front's rating rebuilt from runs less the rusher's rating ties or beats the raw front rating at the game |
| I440: the front's rating adjusted for its schedule | | 25%, about +0.1% at the game (80% −0.2% to +0.5%) | Clearly beats the raw rating at the game |
| I441: the front's overall success to date at the game | | 55%, about +0.3% (80% 0% to +0.7%) | Clearly adds at the game beside plain yards a carry and dline-play; the cuts' success rates then add nothing |

## H177: the bins net of the rusher (2026-12-03, before any test)

> The CEO: "So does that mean the combination of our binned measures and the rusher's yards over expected will create a stronger method of binned measures when accounting for the rusher?" ... "I am 25% confident for this new hunch, please test now."

| Bet | CEO | Claude | Held if |
|---|---|---|---|
| H177 | 25% | 10%, about +0.01% a run (80% −0.01% to +0.04%) | One of the seven cuts' front rates, rebuilt from runs net of the rusher (success over expected less his rating; yards over expected less his), repeats 0.5 or more and clearly adds per run beside the base, the cut's bins as plain categories and the rusher's rating, above zero in both halves |
