# Part B rules: filled-in pressure (I1549). Written before any answer

**Claude's bet, unchanged (IDEAS row):** 15%; +0.3% less error (80% -0.6 to +1.4).

## Data
- Dropbacks (`qb_dropback == 1`), regular season. Pressure flags: participation `was_pressure`, 2016-2024.
- Seen before these rules: coverage and rates by season only. `was_pressure` is blank on sacks for 2016-2022, and 2016-2017
  flag less often (25% against about 30%).
- So a sack always counts as pressure, in both the truth and the fill. A non-sack dropback with a blank flag is left out.

## The filler
- Gradient-boosted trees, fixed settings (200 trees, rate 0.05, 15 leaves, 200 plays a leaf). No tuning.
- Trained on non-sack dropbacks of 2020-2024 only. Inputs: hit, scramble, air yards (blank if no throw), down, yards to go,
  yard line, quarter, seconds left in half, score gap, shotgun, no-huddle. No yards, completion or EPA.
- 2016-2019 are filled by that model, so no season it trained on scores it.

## Match (measured, decides nothing)
- Play level: AUC and Brier score against a filler that knows only hit or not.
- Season level (quarterbacks with 150+ dropbacks, pass-rush units): link with the true pressure rate within a season,
  against the plain hits-plus-sacks rate.
- How well each rate repeats from season to season (for CONSISTENCY.md).

## The forecast (decides practice)
- Target: the true pressure rate later. Baseline: hit rate and sack rate. Candidate: the same plus the filled rate.
- **Test A, as asked:** next season. Pairs 2016→17, 2017→18, 2018→19. Quarterbacks with 150+ dropbacks both seasons; pass-rush units.
- **Test B, sharper:** the next game from the trailing 8 games (4 or more), games of 2016-2019 with 15+ dropbacks.
- Everything is measured against its season's average, so the change in how pressure was flagged can't score.
- Weights are fitted on 2020-2024 only, using fills for each season made by a model that did not train on it.
- Gain: percent less squared error. 90% range from 2,000 resamples of quarterbacks or units.
- **Planted check, per test and group:** plant a gain of +0.3% along the part of the filled rate hits and sacks don't
  already hold, 100 times. Found (range above zero) under 60% of the time: "can't see it", and it is not opened.
  The smallest of 1%, 3% and 10% that would be found 60% of the time is reported. With nothing planted, under 10% may pass.

## Pass and stop
- Practice passes for a group (quarterbacks, or rush units) if an opened test has its 90% range above zero.
- Only a passing group goes on to 2006-2015. If no test can be opened, or none passes, 2006-2015 is not done.
- A filled value is a guess and never counts as extra sample.
- Secondary, decides nothing: next season's sack rate, for opened tests only.
