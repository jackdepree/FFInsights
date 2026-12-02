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

## Next

Claude's view, the expectation frame, the methods (one exploratory) and the pass rules, written before the exploration.
