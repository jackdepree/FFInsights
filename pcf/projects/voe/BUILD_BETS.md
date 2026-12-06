# VOE build: bets written before the runs (2026-12-06)

Odds for the ideas born in this build, and the reading rules for the CEO's open hunches. Written and committed before any run that tests them. The CEO's hunch odds and Claude's beside them are in `HUNCHES.md` (H179-H182) and the ideas' in `IDEAS.md` (I455-I461).

## How each CEO hunch is read (the claim as worded; narrower side bets after)

| Hunch | Real? | Pays? | Held if |
|---|---|---|---|
| H179 (targets against a defender, over the receiver's usual share, show poor coverage) | the stand-in's season-to-season repeat 0.3+ for defensive backs and linebackers, movers keep 0.5+ of it | its roster sum added to the shipped defense columns: gain with a 90% interval above 0, +1 point or more | both; held in part if one |
| H180 (each lineman by simulation on and off the field) | a lineman's knockout values repeat 0.2+ season to season, movers keep half | the line's values added to offense's shipped columns: +0.5 point or more, interval above 0 | both; held in part if one |
| H181 (the ball's destination is the defense's error) | the zone rate repeats 0.3+ | added to defense's shipped columns: +0.5 point or more, interval above 0 | both |
| H182 (run gap and direction credit the lineman at that spot most) | the gap-weighted run credit's movers keep a higher share than an even split, intervals apart | the line's gap-weighted values beat even split in the roster-change test | real: kept share higher with intervals apart; pays: higher gain |

Constraint stated before running: free data names no covering defender; H179 and H181 are stand-ins (decision 0072). H180's simulation is the ridge play model's four cells, not a tree model's (the exploration found no gain from nonlinear play models, F47).

## New ideas born in the build (Claude's, odds before the run; home: this build)

| # | Idea | Claude's odds and size |
|---|---|---|
| I480 | The lasso (standardized inside each fold) on the shipped rung's columns instead of plain least squares | 70% it ties least squares (ships the simpler); about +0.0 (80% −1.5 to +1.5) |
| I481 | Offense's plus-minus pooled over three seasons (weights 1, 0.5, 0.25) instead of last season only (I445's offense gain was +3 points on raw EPA) | 40% it adds 1+ point on offense; about +0.8 (80% −2 to +3) |
| I482 | Drop the coverage column from defense (its interval reaches below zero beside rush and run defense): fewer columns | 55% it ties or beats the three-column defense (then it ships, as the simpler path); about +0.3 (80% −1.5 to +2) |
| I483 | The shuffled null on the shipped rung: values dealt at random within season and position group | 90% the real gain beats the null's 95th percentile on offense; 75% on defense |

The tree rung (boosted trees on the shipped columns) is the ladder's own: 85% it does not beat least squares (about 60 team-seasons a side).

## Not run here (named homes, rule: every build lists the fitting ideas it didn't run)

I77, I78, I82 (night batch N9: the CEO's call whether it folds in), I81, I416 (night batch N8: their own designs and data), I97, I98 (open, their own sessions).

## N9 folded into this build (CEO's call, 2026-12-06): bets written before the runs

Claude's middle and 80% range, written before any N9 code ran. The idea rows' own odds stand beside them. Each is tested against VOE's shipped sums where it can be (added to the shipped columns on the roster-change test, 2019-2024 and 2017-2018, 20 shuffled copies), else on its own test.

| # | As tested | Claude's odds (before) | Middle and 80% range |
|---|---|---|---|
| I77 | Per player-season for the rotating groups (back, receiver/TE, DL, LB: 10-70% of his side's plays): a cross-fitted comparison of plays on and off the field, each play's outcome and his on-field chance taken out against its situation cell (down, distance band, pass or run, quarter, score band, per team-season), folded by game. Plain on-off difference (same cells, no cross-fit) is its comparison. | 40% repeats 0.15+ for at least one group (EPA); 25% movers keep half; 60% it ties the plain on-off (the simpler ships); 15% it adds to the shipped sum | Added to the shipped sum: +0.3 point (80% -2 to +2.5) |
| I78 | Starters (50%+ of side plays in 6+ games, then under 5% for 4+ straight games) sized by synthetic control: donors are other teams' same-week games, weights fit on his team's 8 games before. Effect = actual minus synthetic mean EPA over expected a play. Against the player's earlier VOE rating (QB, back, receiver, DL, LB), per group, on held-out events | 40% QB effects follow the QB's earlier rating at 0.3+ (idea row: 50%); 15% any other group (idea row: 25%); 70% it ties the plain before-and-after | QB correlation +0.2 (80% -0.2 to +0.5); other groups +0.05 (80% -0.2 to +0.3) |
| I82 | The signed snap miss: a player-season's snap share less what last season's share, his earlier value, games played and a team change predict (walk-forward); against next season's job value beside his own last value; and as a column in the shipped sum. 20 shuffled copies | 20% it adds clearly (interval above 0) for at least one position (idea row: 25%); 85% it adds nothing to the shipped sum | Added to the shipped sum: +0.0 (80% -1.5 to +1.5) |

How each fails (before): I77's cells leave the lineup mix (who else is on) uncontrolled, so a back's value is his teammates' (the plain ridge plus-minus already tried this, F-series: unit term ties). I78's events are few (about 40-80 QB absences in 2017-2024) so intervals will be wide. I82's coaches read the same box score we see.
