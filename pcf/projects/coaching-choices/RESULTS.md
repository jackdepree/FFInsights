# Results: Coaching choices (`coaching-choices`)

**Date:** 2026-12-13 · **Brief:** [BRIEF.md](BRIEF.md) · **MLflow experiment:** `coaching-choices`, run `2f4aaa9eb54740dbbf18842de6ef5631` · **Champion:** none registered (read from `history_runs`) · **Full output:** [build_run.txt](build_run.txt) · **Bets:** [BUILD_BETS.md](BUILD_BETS.md) · **Technical calls:** [decision 0097](../../docs/decisions/0097-coaching-choices-build.md)

## In short

**The causal gate failed**, so this ships as a **descriptive coach card**, not as treatment effects. When a team changes head coach or offensive coordinator, the new man's calls from his earlier job predict the team's new season no better than the team's own last season does.

The card itself is a real, repeating description of head coaches (pass rate over expected, readability, go rate, and a little for decision value). The calling policy beats the league situation model by **0.3% of log loss** on pass or run and **2.6%** on go or kick, but two thirds of the go-or-kick gain is the league going for it more, not the coach. **The matchups add nothing** to the margin, the total or the game's calls (H225 fails).

"Log loss" is the error of a forecast of each call (lower is better); a gain is the percent of it removed. "r" is a correlation from -1 to 1.

**Against the frame** (a poker player's tell): matched in the main (readability is real and repeats, fourth-down readability barely, cards cost or pay little). Against it: decision value repeats more than a fourth-down habit should (r +0.27), and the new-coach case runs the wrong way (a coach's own average does worse than the league in his first season with a new team, pass or run).

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal (copies) | Card: every tested trait beats 19 signal-free copies. Policy: pass or run beats the league copies (best -0.01%) and the rung-below copies (best -0.00%); go or kick beats its copies (best -0.04%) |
| No noise (the brief's target) | Pass or run: rung 2 beats the coach's average by +0.08% (+0.04 to +0.13). Go or kick: nothing beats the average |
| Earlier seasons (2010-2018) | No shipped rung reverses. Rung 3 did (-0.06%, -0.08 to -0.03) and is blocked |
| Calibration | Pass or run and go or kick pass (error under 1 point, slope 1.00 and 0.99). Simulator: win chance slope 1.01, conversion 0.91, field goals 0.97 |
| Range coverage (80% ranges, 2019-2024) | Pass rate over expected 81-82%, readability 77-79%: pass. **Fail:** go rate 70-71%, go rate over expected 62-63%, decision value 74% |
| Leakage | Later seasons deleted, the situation chances and card forecasts don't move; test labels scrambled, the policy doesn't move. 2025 never read |
| Football sanity | Passes (below). CEO review: fourth-down grading questioned (answer 4; I783) |
| CEO spot-check | I752, done 2026-12-13 ([SPOT_CHECK.md](SPOT_CHECK.md)): the gate stays failed; re-hired head coaches carry their habits (a lead) |

## The gate (I752)

Across 132 changes (77 head coach, 55 offensive coordinator), 2006-2024. "Gap" is the newcomer card's r minus the team's own last season's r; the gate needed it above zero for both.

| | Newcomer's card r | Team's last season r | Gap (90%) |
|---|---|---|---|
| Readability, all | +0.16 | +0.30 | **-0.13** (-0.33 to +0.07) |
| Aggressiveness, all | +0.25 | +0.29 | **-0.04** (-0.25 to +0.15) |
| Readability, head coaches only | +0.28 | +0.16 | +0.12 (-0.11 to +0.34) |
| Readability, coordinators only | +0.00 | +0.48 | -0.47 (-0.72 to -0.14) |

A changed team does move more than an unchanged one (readability: 1.02 league sds after a new head coach, 0.74 with none), so something changes; the newcomer's old card doesn't win the race against the team's past. (The spot-check, [SPOT_CHECK.md](SPOT_CHECK.md), finds that with the team's past held fixed, a head coach's earlier head-coaching card does carry; coordinator-era cards don't.) Efficiency doesn't follow either (-0.14). Defensive coordinators (5+ rushers, 19 changes) lean the CEO's way but are far too few (readability gap +0.30, -0.12 to +0.84).

## Hunch verdicts (proposed; the CEO closes)

| # | Hunch | Verdict | Evidence |
|---|---|---|---|
| H225 | Aggressive and unreadable against safe and readable | **Failed** (15%; Claude 10%) | Margin beyond the spread -0.27% of squared error (-0.57 to +0.04), slope against the aggressive side; total, fourth-down attempts, pass rate and plays all tie or lose |

H222-H224 keep the exploration's proposed verdicts.

## The card

One row per head coach, team and season (also offensive coordinators, and a defensive card from 2016), with an 80% range. Head coaches, season to the next, 567 pairs:

| Trait | Repeats r | League level removed | Odd against even weeks | Best of 19 copies |
|---|---|---|---|---|
| Pass rate over expected | +0.55 | +0.55 | +0.77 | +0.06 |
| Readability (pass or run) | +0.56 | +0.55 | +0.52 | +0.06 |
| Go rate (plain) | +0.53 | +0.33 | +0.34 | +0.39 |
| Go rate over expected | +0.46 | +0.42 | +0.34 | +0.12 |
| Decision value | +0.27 | +0.24 | +0.20 | +0.09 |
| Readability (fourth down) | +0.12 | | +0.06 | +0.10 |

**Decision value** is the win chance of each fourth-down call minus the league's usual call there, both priced with league-average execution. Per call, coaches average +0.05 win-chance points above the usual call and leave 0.69 points against the best option. It shares a lot with plain aggressiveness (r +0.50 with go rate over expected), and it doesn't forecast game results beside the market (+0.11% of log loss, -0.14 to +0.35).

**Football sanity** (head coaches with 4+ seasons from 2018): most aggressive on fourth down Campbell, Sirianni, Kingsbury, Stefanski, LaFleur; least Bowles, Belichick, Tomlin, Shanahan, Carroll. Pass-heaviest Reid; run-heaviest Vrabel, Harbaugh. Highest decision value Quinn, Kingsbury, Sirianni, Harbaugh, Stefanski; lowest Belichick, Tomlin. Nothing defies football.

## The ladder

| Rung | Method | Result vs the shipped rung below (2019-2024; 2010-2018) | Takeaway carried forward |
|---|---|---|---|
| 0 | League situation model | — | The situation explains most of a call |
| 1 | + the coach's (or team's) average | pass or run +0.24%; +0.30%. Go or kick (team) +2.56%; +0.25% | Pass or run keys on the coach, go or kick on the team (chosen on 2010-2018) |
| **2** | + slopes on margin, clock, field position | pass or run **+0.08% (+0.04 to +0.13)**; +0.06%. Go or kick -0.06% | **Ships for pass or run** |
| 3 | + coordinator, hierarchical | +0.03% (+0.00 to +0.06); **-0.06%** | Blocked: reverses on earlier seasons |
| 4 | Trees on the card | -0.44%; -0.35%. Go or kick -3.35% | Trees lose |
| side (I400) | Effect per down and distance bin, against rung 1 | pass or run **+0.23% (+0.20 to +0.27)**; +0.11%. Go or kick +0.09% (tie) | Bigger than rung 2; untested together (I780) |

**Shipped:** pass or run, rung 2 (+0.32% on the league model, +0.24 to +0.39). Go or kick, rung 1 (+2.56%, +2.01 to +3.10). A league-wide average alone already gets +1.69% of the go-or-kick gain; the team's own part is +0.88% (+0.38 to +1.37), and a tie on 2010-2018 (+0.11%).

### Gains per season (percent of the lower side's log loss)

| | 19 | 20 | 21 | 22 | 23 | 24 |
|---|---|---|---|---|---|---|
| Pass or run, shipped vs league | +0.23 | +0.33 | +0.53 | +0.52 | +0.20 | +0.10 |
| Go or kick, shipped vs league | +2.84 | +4.18 | +4.36 | +0.72 | +2.06 | +1.05 |
| Go or kick, shipped vs league drift | -0.16 | -0.34 | -1.23 | +4.30 | +1.79 | +0.81 |

All seasons and the matchup tests are in `gains.parquet` and [build_run.txt](build_run.txt). The go-or-kick team part is carried by 2022-2024.

## Other tests

- **I749 (coordinator to head coach): holds.** Readability follows a man: r +0.33 (+0.07 to +0.55) over 57 pairs (29 from coordinator), copies' best +0.22.
- **I751 (the two cards, added): fails.** Margin beyond the spread +0.15% (-0.03 to +0.33; copies +0.16); total -0.17%; fourth-down attempts -0.72%; pass rate -0.88%; plays +0.09%. The cards' forecast of the spread itself gains +0.88% (+0.28 to +1.49): better coaches' teams are favoured, which the market already knows.
- **A read, not a claim:** within a season, the two coaches' summed aggressiveness correlates +0.14 with the game's fourth-down attempts on 2019-2024. The pre-registered forecast still lost.

## Findings

| # | Finding | Confidence | Applies to |
|---|---|---|---|
| F720 | A new head coach's or coordinator's calls from his earlier job predict the team's new season no better than the team's own last season | suggestive (wide interval) | team-season, offense, 2006-2024 |
| F721 | A head coach's pass rate over expected, readability and go rate over expected repeat (r +0.42 to +0.55 with the league's level removed) | strong | head coach |
| F722 | Fourth-down decision value repeats weakly (r +0.27) and doesn't forecast results beside the market | moderate | head coach |
| F723 | A coach's situational slopes add +0.08% on his average; down-and-distance bins add +0.23%; hierarchy and trees don't ship | strong (small) | pass or run |
| F724 | Two thirds of a team average's gain on go or kick is the league's trend; a go-or-kick forecast needs a recent league level | strong | fourth down, 2019-2024 |
| F725 | In a head coach's first season with a new team, his own average forecasts pass or run worse than the league (-0.27%), the team's better (+0.22%) | moderate | new-coach seasons |
| F726 | Readability follows a man from coordinator to head coach (r +0.33) | suggestive | 57 pairs |
| F727 | Coach cards add nothing to a game's margin, total or calls beyond the lines and the league's level | strong (no gain) | games 2019-2024 |
| F728 | A coach trait compared across seasons must be read against the league of its time: the trend alone made fourth-down attempts look 11% better | strong (method) | any cross-season trait |

## The case against

- **The gate's failure is weak evidence of "no effect".** With 77 head-coach changes the gap's interval is about ±0.22. The head-coach readability gap is positive (+0.12), and the exploration found readability follows the head coach (stayers on the same team with a new coach +0.06, movers +0.65, 11 pairs). The pooled test was pulled down by coordinator changes, where the head coach stayed and kept the team's habit.
- **The gains are tiny.** 0.3% of log loss on pass or run is real but won't move a fantasy or betting number by itself.
- **Go or kick is mostly the trend**, and its team part ties on 2010-2018.
- **Decision value rests on my simulator.** One step deep, league-average outcomes, conversion rates that include third downs. On 4th and 1 from deep in a team's own half it favours going more than I'd expect from published work. It hasn't been compared with any outside fourth-down model.
- **Three fixes came after seeing results** (decision 0097, calls 10, 13, 14): the matchup cards' trend, the "pays" input's scale, and the win-chance model. [build_run_first.txt](build_run_first.txt) has the first run.
- **The policy keys on the coach for pass or run**, although the gate failed and the team key was slightly better on the held-out seasons (+0.06%). The key was chosen on 2010-2018 by a rule written first.

## Pitfalls

- A league-wide trend (go rate) looks like a coach trait in any cross-season comparison. Subtract the league's level.
- A walk-forward history must not carry the season's actual value beside its forecast.
- Boosted trees on a game result are overconfident at light regularisation: plays in one game share the label.

## Not looked at

- Two-point tries. Play-callers other than the head coach (who calls plays isn't known). Weekly in-season updating of the card. Slopes and down bins together (I780). A league drift term in the situation model (I781).

## Could be improved

1. A recent league level inside the situation model (I781), mainly for fourth downs.
2. Down bins and slopes together (I780).
3. The simulator checked against an outside fourth-down model.

## Don't redo

- The matchup combination, or the two cards on the margin (H225, I751).
- Trees on the card for the calling policy.
- The newcomer's-card treatment test on the same data; a retry needs play-caller labels.

## Interface card

| | |
|---|---|
| **Inputs** | `play.pbp`, `play.participation` (defense, 2016 on), `game.schedule` through the gateway; the coordinators table; `play.leverage`'s cached fits |
| **Outputs** | `outputs/coaching-choices/<run_id>/`: `history.parquet` (walk-forward: season, team, coach, measure, mean, q10/q50/q90; `key_kind` team or hc), `cards.parquet` (what happened, per coach-season), `policy.parquet` with `league_models.pkl` (effects on the league model's logit, for 2025), `decisions.parquet` (each fourth down graded), `matchups.parquet` (not a validated forecast), `gains.parquet` |
| **Level of detail** | team-season forecast; coach-season card; play-level decisions |
| **Interval** | once a season; no weekly updating yet |
| **Cadence** | retrospective; offseason_events (the forecast row for a season's opening coach) |
| **Known at** | the card: March after its season; a forecast row: September of its season |
| **How to use it** | Description and a small input to a calling policy. For a **new** head coach use the `team` rows, not the coach's own. Trust the ranges for pass rate over expected and readability only |
| **Feeds** | `game-simulator` (calling policy); the offseason board |

## The CEO's answers (2026-12-13)

1. **H225 closed as failed** ("1; yes").
2. **Coaches stay descriptive for now** ("I think we can keep it as descriptive for now, add a note for future exploration"). **Note for future exploration:** a retry of the treatment frame with play-caller labels (who calls plays each season, a new source by hand or from Wikipedia, needs the CEO's sign-off), and the spot-check's lead that a head coach's earlier head-coaching card carries while coordinator-era cards don't (I782).
3. **A new head coach in the simulator** ("the game simulator should lean towards the new coaches tendencies but should also be aware of the team's past tendencies before the new coach"): a blend of the coach's card and the team's past, leaning on the coach. The spot-check says the lean fits a coach whose card was built as a head coach; for a first-time head coach the team's past should weigh more. Tested in `game-simulator`'s build as I782.
4. **The fourth-down grading** ("that seems pretty early, it would depend on a lot of other conditions like score differential and offensive success"): the simulator already carries the score and the clock; it prices every call with league-average execution, so a weak offense going on 4th and 1 deep in its own half is graded as an average one. I783 prices calls with the offense's own conversion chance, in `game-simulator`'s build. Until then, read decision value as "the call, for an average offense".
5. **No vetoes** on decision 0097's calls.
6. **Spot-check: I752** ([SPOT_CHECK.md](SPOT_CHECK.md)). I752 stays killed by its pre-registered race, but the build's reading was too strong: with the team's past held fixed, a head coach with an earlier head-coach card carries his habits (n 43, a lead); coordinator-era cards don't. F720 and F725 are reworded; nothing shipped changes.

## Open questions for the CEO (answered above)

1. **Close H225 as failed?**
2. **The gate failed pooled, but head-coach changes alone lean your way.** Do you want a retry that needs play-caller labels (a new source: who calls plays each season, by hand or from Wikipedia pages), or leave coaches as description?
3. **For the simulator, a new head coach: the team's habits (what the numbers favour) or the coach's (your treatments frame)?**
4. **Does the fourth-down grading look right to you?** In particular, going on 4th and 1 from a team's own 10 to 20.

## Correction: Miami 2022's defensive coordinator (2026-12-31)

The staff table named Vic Fangio; it was Josh Boyer. The table is corrected (the CEO, 2026-12-31). Defensive coordinators enter this build in two places only, and both were recomputed. **No verdict changes:** the gate, the head coach and offensive coordinator cards, the walk-forward history and the calling policy never read them.

- **Coach card:** one row of 230 belongs to the wrong man. Miami's 2022 rate of five or more rushers (+8.1 points over expected, 693 dropbacks) is Boyer's, not Fangio's. The published `cards.parquet` still says Fangio.
- **New defensive coordinators, five or more rushers (19 cases, already unclear):** readability gap +0.28 (-0.11 to +0.82), was +0.30; aggressiveness gap +0.36 (-0.23 to +0.78), was +0.13.
