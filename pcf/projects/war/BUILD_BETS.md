# WAR build: the bets, written before any build run (2026-12-14)

The build climbs the brief's ladder at the weekly gate. **The pass rule for a rung:** its new column's partial r with a game's unit value a play (offense EPA a play; defense minus it), given everything in the rungs below, has a 90% interval (resampled by team) above zero over 2017-2024. A tie goes to the simpler rung (rule k). Sizes are partial r. Odds are Claude's own.

| Bet | Passes | Middle (80% range) |
|---|---|---|
| Rung 1: gate WAR over [last value, season to date, VOE's projection], live lineup rule and snap shares (the brief's test; its bet, W38) | 75% | +0.016 (-0.01 to +0.05) |
| Rung 2: + I820's rushers (defense) | 60% | +0.015 (0 to +0.03) |
| Rung 3: + I826, in-season updating by stabilization | 45% (as logged) | +0.01 (-0.005 to +0.03) |
| Rung 4: + I827, a learned blend per group | 40% (as logged) | +0.01 (-0.01 to +0.03) |
| Rung 5: + I825, pressure plus-minus for the line (pays) | 15% (holds 45%) | +0.01 (-0.01 to +0.03) |
| Side: I828, a draft-slot prior for players with no history | 35% (as logged) | +0.005 (-0.005 to +0.02) |
| Side: I823, contracts | 15% (as logged) | +0.003 (-0.01 to +0.02) |
| Side: I829, the margin above, beside Elo and the closing line | 15% (as logged) | +0.005 (-0.01 to +0.02) |
| Side: I809, leverage-weighted WAR | 12% | +0.002 (-0.01 to +0.015) |
| I830: snap-count shares within 0.02 of participation shares, and above zero | 80% (as logged) | +0.075 (+0.05 to +0.09) |
| Rung 1 reverses on the earlier seasons (2017-2019), which would block it | 5% | |
| The player ratings' next-season ranges (q10-q90) hold 75-85% | 65% | 80% coverage (74% to 85%) |
| The season's unit-game ranges hold 75-85% | 85% | 80% (77% to 82%) |

## Second round: the board's sizing and the contract prior (written 2026-12-14, before any run of it)
**I831, sizing.** Each group's multiplier = how much a unit's next-game EPA a play moves per unit of the group's lineup-weighted rating (offense: QB, RB, WR, TE, OL fit together; defense: DL, LB, DB and rushers' hits together), fit on unit-games of earlier seasons only, then shrunk toward 1 by w = tau² / (tau² + se²), tau² = the mean of (multiplier − 1)² − se² over the nine (0 floor); multipliers below 0 are set to 0. DL and LB get the hits term at its own multiplier in both board columns.
- **Pass rule (the idea's, as written):** in games a regular misses (60%+ of the unit's plays over the 3 games before, out this game, weeks 4+, 2018-2024, the same team-season compared), the slope of the unit's loss on the board's predicted loss is nearer 1 for the sized values than for the board's values now, the difference in distance from 1 having a 90% interval (resampled by game) above zero; the shipped forecast is unchanged. The fake-date placebo is reported beside it (the second look: absences partly measure form); if the two disagree the verdict is flagged.
- **Odds** (IDEAS.md): 40%; sized slope about 0.2 to 0.6 (80% 0.3 to 1.0). The spot-check's three extra checks and odds: SPOT_CHECK.md.

**The contract prior (the CEO: contracts only as a prior for skill).** Next season's expected rate = grade × this season's rate (centred) + (1 − grade) × (a + b × contract percentile), a and b per group fit on earlier season pairs, contracts signed by the end of the rated season. It never enters a player's value.
- **Test:** squared error of next season's rate for thin-history players (grade under 0.5), test seasons 2020-24, against (1) the plain group-mean prior (now) and (2) a fitted intercept with no contract, so the contract's part is apart from the shift of players who stay. 90% intervals resampled by player.
- **Ship rule:** it replaces the plain prior in next season's rates and ranges only if it beats both with intervals above zero and the ranges stay calibrated. A tie keeps the plain prior.
- **Odds (Claude):** beats the plain prior 70%, error +4% lower (80% +0.5% to +10%); beats the intercept too 55%, +2% (80% −0.5% to +6%).

## Third round: passes split between passer and receiver in the season value (written 2026-12-15, before any run of it)
**The CEO:** "I think we should split pass value between receivers and quarterbacks". **Change:** on each targeted dropback the QB gets share a of the play's EPA and the targeted WR or TE gets 1 - a; dropbacks with no target (sacks, throwaways, scrambles) stay the QB's whole, rushes stay the runner's. It changes `season_points` for QB, WR and TE only; `forward_points`, the multipliers and the shipped bundle are untouched.
**The split a.** Baseline (simpler): fixed 50/50. Candidate: share by repeat, a = rQ / (rQ + rR), where r is the season-to-season correlation of a player's mean EPA on targeted dropbacks (players with 50+ such plays), pairs of earlier seasons only. The weighting that wins is the one with the better season-to-season repeat of the split credit and the football check; the tie goes to 50/50.
**Odds (Claude):**
- QB season value falls: 98%; mean QB points over replacement fall about 40% to 50% at 50/50 (80% range 30% to 55%); WR and TE points over replacement fall about 40% (range 25% to 55%) before the pool re-centres (replacement also moves).
- QBs still hold the top of the board by season value (the top QB above the top WR, TE and RB): 90%; the QB sd of wins 2024 stays above 1.0: 80% (middle 1.2, range 0.8 to 1.6). Top-10 players by season value include at least 4 QBs: 65%.
- The repeat-share weight differs from 0.5 by more than 0.1: 55%; and beats 50/50 on repeat with an interval above zero: 25% (so the tie rule most likely keeps 50/50).
- Football sanity: the QBs' order changes little (rank r with the old board above 0.95: 80%); a handful of receivers (Chase, Jefferson) move up relative to QBs; no kicker or lineman moves.
