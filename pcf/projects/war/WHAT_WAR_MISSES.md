# What WAR doesn't know (the CEO, 2026-12-26)

Asked "What else about a game does WAR not know?" Word for word:

> 1. Weak-Link vs. Strong-Link Thresholds
>
> Standard WAR models treat talent as linear: adding +0.10 WAR at left guard is valued the same whether your other four linemen are All-Pros or practice-squad backups.
> - Offensive line (Weak-Link): Pass protection is only as strong as its worst blocker. If four linemen hold their blocks for 3.0 seconds, but the fifth gets beaten in 1.5 seconds, the play is dead. A simple additive model overvalues an elite guard on a terrible line and undervalues upgrading the worst starter from "terrible" to "average."
> - Pass rush & receivers (Strong-Link): Conversely, a single elite edge rusher or WR1 creates a disproportionate spike in value because one player winning instantly breaks the opponent's structure.
>
> 2. Schematic Gravity and Option-Value
>
> Box-score and play-by-play models credit players for what happened, not what the defense had to give up to prevent something else from happening.
> - Defensive allocation: An elite deep threat (like a peak Tyreek Hill) or a dominant nose tackle forces the opponent into specific shells (e.g., two-high safeties or double-team slides). The WAR model sees the running back get 6 yards against a light box and credits the RB and O-line, missing that the WR's alignment created the light box in the first place.
> - Play-call suppression: If a defense has a shutdown cornerback, the opposing coordinator removes half the playbook before the game starts. WAR struggles to measure the value of plays that were never called because of a defender's reputation.
>
> 3. Multi-Player Chemistry and Communication
>
> Two-way interaction terms (like QB + WR1) miss three- and four-way dependencies that take months to build and vanish immediately when a single piece changes.
> - Line stunts and zone handoffs: Passing off a defensive line twist between a center and guard, or passing off a crossing route between a nickel corner, linebacker, and safety, relies on shared instincts and verbal communication. Replacing one veteran communicator with a physically talented rookie often causes a temporary collapse in neighboring players' grades that looks like individual regression.
> - Play-action and RPO marriage: The value of a running back's vision or a quarterback's ball-handling isn't isolated; it depends on how identical the run and pass action look to second-level defenders—a synergy between the play-caller, O-line, RB, and QB.
>
> 4. Survivorship Bias and Volume Distortion
>
> WAR scales per-play efficiency by snap volume, which creates structural distortions depending on a team's overall quality.
> - Garbage time and game script: A pass rusher on a team that constantly leads by two touchdowns gets far more pure pass-rush snaps (3rd-and-long, 4th-quarter dropbacks) than an equally talented rusher on a team that always trails and faces 35 runs a game.
> - Target/carry cannibalization: On a stacked offense, two great receivers split targets, capping each other's raw WAR accumulation compared to a good receiver who gets force-fed 160 targets on a bad roster with no other options.
>
> Summary of Methods by Problem
>
> | Modeling Hurdle | Causal Method | What It Solves |
> |---|---|---|
> | Non-linear teammate/scheme confounding | Double Machine Learning (DML) | Separates player talent from complex game-state and alignment effects |
> | Collinear starters (QB + OC, DT + Edge) | Injury / Rotation Natural Experiments | Uses sudden lineup shocks to observe true replacement drop-off |
> | Off-ball value & non-targeted defenders | Tracking "Ghost" Counterfactuals | Simulates replacement positioning to credit spatial deterrence |
> | Situational snap bias | Conditional ATE (CATE / Causal Forests) | Weights each snap by its specific leverage and down-distance context |

## What we already know, and what is new

| Claim | So far | Now |
|---|---|---|
| Pass protection is its worst blocker | **Failed:** the worst of the five beside their average, -0.02% (H137). Runs the same (H337) | Settled on our crude measures of a lineman |
| One star rusher spikes the rush | **Leans the other way:** the front's average beats its top two by 8.2% (H149) | Settled |
| One star receiver spikes the passing game | New | H381 |
| A deep threat lightens the box | New for receivers. A two-way tight end does it: 0.13 fewer men (F1284) | H382 |
| A shutdown corner removes plays | **Held in part:** 1.45 points fewer of the throws to his side (H250). WAR gives him nothing for it | I1521 |
| Time together matters on the line | **Held:** 1.8 points less pressure (H138). A QB's history with his receivers doesn't (H249) | |
| A new man makes his neighbors look worse | New | H383 |
| Play-action and RPO marriage | Not tested as a player's value | Kept here: the league charts play action from 2022 only |
| Leading teams hand their rushers more snaps | New | H384 |
| Two good receivers cap each other | New | H385 |

| Method | So far |
|---|---|
| Double machine learning | Tried for teams: small, then a tie (H42) |
| Natural experiments | **Our best tool:** a missing quarterback, resting linemen, halves of the team's part (F633, F1142, F1190) |
| Tracking ghosts | Big Data Bowl files only, for experiments, never live |
| Causal forests | Not tried: I1520 |
