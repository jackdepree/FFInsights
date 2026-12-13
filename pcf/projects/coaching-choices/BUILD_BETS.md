# coaching-choices: build bets

Written 2026-12-13, before any run of the build. Claude's gut odds. The odds already in `IDEAS.md` and `HUNCHES.md` stand; where this file splits a claim into parts, the parts are new bets. Definitions: [decision 0097](../../docs/decisions/0097-coaching-choices-build.md).

"Log loss" below is the error of a forecast of a call (lower is better); gains are the percent of it removed. "r" is a correlation from -1 to 1.

| Bet | Claim | Odds | Middle (80% range) |
|---|---|---|---|
| **I752 (gate)** | As run: the newcomer's card tracks the new season better than the team's last season, for readability **and** aggressiveness | **40%** (IDEAS: 65%, written before the both-must-hold form) | |
| I752, readability | the gap in r | 60% | +0.20 (-0.05 to +0.45) |
| I752, aggressiveness | the gap in r | 50% | +0.10 (-0.10 to +0.35) |
| I752, head-coach changes alone, readability | the gap in r is above zero | 70% | +0.25 (-0.05 to +0.55) |
| Card: pass rate over expected | repeats to the coach's next season | 95% beats copies | r +0.45 (+0.35 to +0.58) |
| Card: go rate over expected | the same | 95% | r +0.45 (+0.35 to +0.55) |
| Card: readability | the same | 97% | r +0.55 (+0.48 to +0.60) |
| **I750** | decision value repeats beyond copies | 55% | r +0.25 (+0.05 to +0.45) |
| I750, pays | log loss of game results beside the pregame win chance | 10% | +0.00% (-0.15% to +0.20%) |
| **Rung 1** (baseline) | the coach's average beats the league model alone, pass or run | 97% | +0.6% of log loss (+0.3% to +1.2%) |
| **Rung 2 / I748** | coach slopes beat rung 1, pass or run | 70% | +0.3% (+0.0% to +0.8%) |
| Rung 2, go or kick | the same | 20% | -0.1% (-0.6% to +0.3%) |
| **Rung 3** | hierarchical beats rung 2, pass or run | 35% | +0.05% (-0.15% to +0.35%) |
| **Rung 4** | trees on the card beat the rung shipped so far, pass or run | 25% | -0.1% (-0.6% to +0.4%) |
| **I400** (forecast part) | coach effects by down and distance bin beat one coach average | 55% | +0.15% (-0.05% to +0.5%) |
| **I749** | readability follows a man from coordinator to head coach (pooled r above zero and copies) | 55% | r +0.40 (+0.10 to +0.65) |
| **H225** | the matchup combination on the margin beyond the spread | 10% | +0.00% of squared error (-0.15% to +0.15%) |
| **I751** | the two cards on the margin beyond the spread | 10% | -0.02% (-0.20% to +0.20%) |
| I751, below the margin | the two cards on a game's fourth-down attempts | 75% | +2.5% of squared error (+0.8% to +5%) |
| I751, below the margin | on a game's pass rate over expected | 97% | +8% (+4% to +14%) |
| Earlier seasons | the shipped rung reverses on 2010-2018 | 4% | |

## Scored (2026-12-13, after the build)

| Bet | Odds | Result |
|---|---|---|
| I752 as run | 40% | failed |
| I752 readability / aggressiveness | 60% / 50% | -0.13 (below range) / -0.04 (inside) |
| Head coaches, readability gap above zero | 70% | +0.12: held on the point, interval includes zero (inside) |
| Card: PROE / go over expected / readability | 95 / 95 / 97% | held: r +0.55 / +0.46 / +0.56, all inside |
| I750 repeats / pays | 55% / 10% | held +0.27 (inside) / failed +0.11% (inside) |
| Rung 1 beats league | 97% | held, +0.24% (below range) |
| Rung 2: pass or run / go or kick | 70% / 20% | held +0.08% (inside) / failed -0.06% (inside) |
| Rung 3 / rung 4 ship | 35% / 25% | failed / failed (inside) |
| I400 | 55% | held +0.23% (inside) |
| I749 | 55% | held, r +0.33 (inside) |
| H225 | 10% | failed -0.27% (below range) |
| I751 margin / fourth downs / pass rate | 10 / 75 / 97% | failed +0.15% (inside) / failed -0.72% (below) / failed -0.88% (below) |
| Shipped rung reverses on 2010-2018 | 4% | no |
| Coach beats team at rung 1: pass or run / go or kick | 40% / 35% | failed -0.06% (inside) / failed -0.37% (inside) |

## Backlog ideas that fit (every build runs them)

- **Run here:** I748, I749, I750, I751, I752 (named by the brief), and I400's forecast part (left with `play-caller`, which this expert replaces).
- **Not run:** I93 (a call's effect given when it's chosen: play action and blitzes, not this build's choices); I381, I382, I384, I411, I419 (homed in `team-strength`'s build, which hasn't run); I264 (`kicker-dst`).

## Added after the gate, before the card and the ladder ran (decision 0097, call 8)

The gate had been read: it failed (readability gap -0.13, aggressiveness -0.04). These bets come after that result, and before any ladder run.

| Bet | Claim | Odds | Middle (80% range) |
|---|---|---|---|
| Key | the coach's average beats the team's own earlier seasons at rung 1, pass or run, 2019-2024 | 40% | +0.0% of log loss (-0.3% to +0.3%) |
| Key | the same, go or kick | 35% | -0.1% (-0.6% to +0.3%) |
