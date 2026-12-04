# VOE dossier: everything we know before the reopening (2026-12-03)

The CEO, 2026-12-03: "Yes please compile the dossier before any tests." This page gathers the record so the reopening starts from it. No test has run since. Detail lives in [`EXPLORATION.md`](EXPLORATION.md) and [`BRIEF.md`](BRIEF.md).

## 1. The five looks in one table

| Look | What changed | Result |
|---|---|---|
| 1 | A shrunk plus-minus (H69), a player against whoever plays his spot (H70), injury exits (H72) | Plus-minus repeats a little (H69 held in part); H70 and H72 failed |
| 2 | Each player's own ratings plus the play's plus-minus sum (H75) | The lasso on plain sums is the best VOE so far: **+7.9%** on the roster-change test |
| 3 | Games missed, to size the ratings (I73) | Absences give sizes, but they're noisy and the starters rarely miss |
| 4 | Success instead of EPA as the outcome (H89) | Failed: EPA wins on both yardsticks (F35) |
| 5 | Predictable plays (H90), a below-average counterexample (H91), a simple net (H92) | All failed (F46-F48) |

The bottom line of the five looks: **the play is the problem, not the model.** We changed the outcome, the inputs, the reference, the weights and the model, and nothing got past the noise of a single play.

## 2. The findings that bear on VOE

- **F10:** a lineman's on-field pressure number is his line's, not his. Stayers repeat at 0.28, movers at 0.00.
- **F20:** sacks per dropback follow the QB more than the line.
- **F35:** EPA beats success as VOE's outcome.
- **F36-F38** (player opportunity):
  - efficiency earns opportunity;
  - efficiency per chance is mostly luck;
  - the kind of chance adds nothing beyond the count.
- **F46:** training on predictable plays makes VOE worse.
- **F47:** a free net and learned interactions lose to the lasso.
- **F48:** replacement level moves the sizes toward absence costs, but costs forecast.
- **F415-F416** (dline-run):
  - the ball carrier's own rating is real and predicts each run;
  - credit can be split between a unit and the player it faces.

## 3. The hunches

| Status | Hunches |
|---|---|
| Held in part | H69 |
| Tested | H73, H75, H76 |
| Failed | H70, H72, H89, H90, H91, H92 |
| **Open** | H71 (a latent space of 22 players), H74 (other experts as confounders and similarity) |

## 4. The open ideas and their homes

| Idea | What it is | Home |
|---|---|---|
| I77 | A rotating player's on-field value, by double machine learning | N9 (unrun) |
| I78 | Each long absence sized by synthetic control | N9 |
| I82 | Playing time as a skill signal (coaches see film) | N9 |
| I97 | Quasi-random absences as instruments | Open |
| I98 | The sorting test for VOE | Open |
| I99 | Value on each job's nearest outcome, composed upward | N8 |
| I443 | The rusher's rating, for the game simulator | Open |
| I444 | The rusher's rating, for fantasy projections | Open |

## 5. The known limits, and how each could be beaten

| # | Limit | What it does | Way past it |
|---|---|---|---|
| L1 | **Noise:** EPA per play is mostly luck | Player values barely repeat | Denser outcomes nearest each job (I99); priors from box stats; multi-season windows |
| L2 | **Collinearity:** starters play together | Credit can't be split | Ridge or lasso priors; movers and rotators (I77) |
| L3 | **Overlap:** starters play about 95% of snaps | No "without him" plays to compare | Absences (I78, I97); a replacement level |
| L4 | **Selection:** who plays isn't random | Absences come with injuries and bad teams | Instruments (I97); synthetic control (I78) |
| L5 | **Participation is post-season only** | Live VOE can't see who was on the field | `voe-retro` as a prior for `voe-live` |
| L6 | **No tracking** (Big Data Bowl is off the table) | No routes, separation or blocks | Charting from FTN; roles and archetypes |
| L7 | **The team carries it** | A player's number is his unit's | Unit first, then the player within the unit (F10, F416) |

## 6. The causal toolbox, matched to the limits

| Method | Question it answers | Limit it attacks | Its catch |
|---|---|---|---|
| DML (I77) | What a rotator adds on his snaps | L2, L4 | Needs within-game variation; useless for 95% starters |
| DiD and synthetic control (I78) | What a team lost when a starter left | L3 | Few clean absences; injury confounds them |
| Instruments, "Mendelian randomization" (I97) | The effect of an absence that came by chance | L4 | Weak instruments; we'd need truly random absences |
| Propensity weighting | Plays with and without a player, made alike | L2, L4 | Fails without overlap (L3) |
| The sorting test (I98) | Do good players gather on good teams? | L7 | It's a check, not a value |

## 7. The outcome options

| Outcome | Strength | Weakness |
|---|---|---|
| EPA (now) | Best so far (F35) | Very noisy per play (L1) |
| Success | Less noisy | Lost to EPA (F35) |
| Each job's nearest outcome (pressure for rushers, separation proxies for receivers, yards before contact for blockers) | Dense and close to the player (I99) | One per job; needs composing upward |
| A built encoding (pressure, catch, rush) | Covers every job at once | Its weights are a choice; risks the noise of each part |

## 8. How others get past the noise in WAR

| Who | What carries the value | How they get past the noise |
|---|---|---|
| **PFF WAR** | Human film grades of **every player on every play** (−2 to +2 in steps of 0.5), mapped to wins through a team-level model | The grades are the trick. A grader judges the player's own job (did the guard win his block?), not the play's result. So the outcome is dense and close to the player, and the play's luck mostly drops out. Then it adds multi-season stability and a replacement level by position. |
| **nflWAR** (Yurko, Ventura and Horowitz, 2018) | EPA and win probability added, but credited only to the **involved** players (the passer, the target, the rusher) and the run's gap | Multilevel models with shrinkage pull small samples toward the mean. Replacement level comes from the roster's depth rank. They don't try linemen or defenders, because the free data can't credit them. |
| **Baseball WAR** | Linear weights on discrete events (single, walk, strikeout) | Each event is credited cleanly to the batter or pitcher. Many events a season, plus regression to the mean. |
| **Hockey and basketball (RAPM, BPM)** | Plus-minus over everyone on the floor | Ridge regression shrinks toward zero, a box-score prior (BPM) shrinks toward stats, and the data are pooled over multiple seasons. |
| **Football Outsiders (DYAR)** | Success-based value over replacement, adjusted for the opponent | A success scale that is less noisy than EPA. Only the involved skill players get credit. |

**The common tricks:**
1. **Credit only who was involved**, or judge each player's own job (PFF's grades).
2. **A dense, close outcome** instead of the play's distant result.
3. **Priors and shrinkage:** box stats or position averages pull small samples in.
4. **More data:** multiple seasons.
5. **Replacement level from the roster**, not from an outcome model.

**What it means for us.** Nobody beats EPA's noise per play with every player on the field. The ones who do have human grades (which we can't afford) or credit only the involved players. Our nearest free path is I99: each job's own outcome (pressure for rushers, the rusher's yards over expected for runners, targets and catch over expected for receivers), shrunk toward priors and composed upward.

## 9. The CEO's vision for VOE

From decision 0071: VOE is the "golden star", one broad model across every position. Passing first is fine, but the model must stay cohesive and broad.

## 10. What is still to decide (the CEO's)

- Which outcome to try first.
- The method hunches, each with a confidence.
- Whether N9 (I77, I78, I82) folds into the reopening.
