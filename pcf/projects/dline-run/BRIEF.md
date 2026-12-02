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

## Next

1. **The CEO's hunches,** recorded word for word, each with a confidence.
2. Then Claude's view, the expectation frame, the methods (one exploratory) and the pass rules, written before the exploration.
