# haiku-1 notes (memory direction)

Each try: one idea, written before scoring, then the score and one sentence on what it suggests.

## 1. decay: exponentially decayed recent share (`haiku-1_decay_share.py`)
Idea: replace the flat last-3 average with an exponentially weighted share of team targets and carries over every past game, so recent games count more but none is cut off. Football reason: a role changes gradually (a new starter, an injury to a rival), and a hard 3-game window throws away useful older games and gives the last 3 equal weight. Expected small gain at most.
Result: targets +0.03% (-0.01 to +0.08), carries -0.25% (-0.53 to +0.06), both -0.15% (-0.29 to -0.01); copies beaten targets 19, carries 0, both 1. Fails the low bar. Reading: the recent-share signal is already in the shipped forecast, and weighting older games more evenly adds nothing; the carry side gets worse, so a memory of a whole season drags on backfield roles that change fast.

## 2. shrink: share pulled toward the position average when games are few (`haiku-1_shrink_share.py`)
Idea: the player's own recent share is shrunk toward his position's average share, with the weight on his own share rising with games played (games_played in `now`). Football reason: axiom 3. A rookie or a player back from injury has three games of evidence, not thirty, so his one-game spike should count for less. Expected: a gain on the young and returning, nothing elsewhere.
Result: targets +0.18% (+0.06 to +0.31), carries +0.13% (-0.15 to +0.41), both +0.25% (+0.02 to +0.46); copies beaten 19, 19, 19. PASSES the low bar. Reading: pulling a short sample toward the position average helps where the evidence is thin (WR carries in 2020 +2.96%); it is weaker than the team-pie baseline on carries, so it would have to be added on top of e4 to matter.

## 3. phase: last season's share early in a season, this season's once it has games (`haiku-1_phase_share.py`)
Idea: at the start of a season the player's role is best read from last season's share, and as this season's games pile up, this season's share takes over. The weight on this season is games-this-season over games-this-season plus a fixed prior. Football reason: axiom 1 says how he is used travels with him, so last year's role is the best guess in week 1, but a new coach or a new depth chart shows up within a few weeks. Expected: a gain in the first half of each season.
Result: targets +0.07% (-0.05 to +0.19), carries -0.13% (-0.37 to +0.12), both -0.06% (-0.26 to +0.14); copies beaten 19, 0, 1. Fails the low bar. Reading: last season's role is a weaker guide than the shipped forecast's own recent window, and the early weeks of this season aren't where the memory gain sits; the phase idea doesn't pay on free data here.

## 4. confirm: a role change counts only when the last two games agree (`haiku-1_confirm_change.py`)
Idea: a single game off a player's usual share is noise, but two games in a row well above (or below) his long-run level is a role change. Use the last two games only when both sit beyond his long-run spread, otherwise keep the long run. The "spread" is his own standard deviation of share, so no constant is tuned. Football reason: sudden role changes (a starter hurt, a new slot role) show up as two games at a new level, and one-game spikes (a garbage-time target pile-up) mislead. Expected: a small gain on carries, where the backfield changes quickly.
Result: targets +0.04% (-0.14 to +0.21), carries -0.31% (-0.76 to +0.18), both -0.24% (-0.52 to +0.06); copies beaten 19, 0, 0. Fails the low bar. Reading: a two-game confirmation rule reacts too slowly or too often; the carry side loses most, so the backfield's change is better caught by the shipped forecast's own short window than by a gated switch.

## 5. volume: each past game counts by how much the team threw or ran that day (`haiku-1_volume_share.py`)
Idea: a player's share is averaged over past games, but each game is weighted by the team's total targets (or carries) that game, so a 55-throw game counts for more than a 20-throw game. Football reason: the share of a high-volume game is measured on more plays, so it is less noisy and says more about the role. Expected: a small gain on targets, where the pass game's volume varies most.
Result: targets +0.15% (+0.01 to +0.29), carries -0.30% (-0.75 to +0.16), both -0.24% (-0.59 to +0.11); copies beaten 19, 0, 0. Fails the low bar. Reading: weighting by team volume helps targets a little (the only target gain above zero in the five), but the carry side and the combined result go the wrong way, so the volume of a game does not carry a backfield role.

## 6. travel: a player who changed teams keeps his career share as his memory (`haiku-1_team_travel.py`)
Idea: when a player's team in `now` differs from his last past team, his team-specific recent share is replaced by his career share across all past games, otherwise the shipped recent share stands. Football reason: axiom 1, how he is used travels with him. A team-bound window carries the old offence's role into a new one, and the career share is the better guess for the first games. Expected: a gain on movers, nothing elsewhere. Builds on no other try.
Result: targets -0.01% (-0.06 to +0.03), carries +0.05% (-0.10 to +0.25), both -0.01% (-0.16 to +0.15); copies beaten 13, 18, 12. Fails the low bar. Reading: movers are too few for the switch to register, and the career share is no better a guide than the team-bound window, even for players who changed teams.

## 7. stale: a long gap since his last game pulls his recent share toward his career (`haiku-1_stale_pull.py`)
Idea: weeks since his last played game (the gap in `gw`) set a weight that decays with a fixed half-life of six weeks; the forecast mixes the shipped share with his career share by that weight. Football reason: a memory of eight games is stale after a long injury, and a returning player's role is uncertain. The career share is the safer anchor. Expected: a gain on returners. Distinct from shrinkage, which pulls toward the position average by game count, not by time.
Result: targets +0.09% (-0.03 to +0.24), carries -0.33% (-0.73 to +0.06), both -0.24% (-0.52 to +0.02); copies beaten 19, 0, 0. Fails the low bar. Reading: the pull helps targets a little but loses on carries, so a returning back's recent carry share is still the better guide than his career carries, even after a gap.

## 8. availability: a player's expected share is his share when he plays, times how often he has played lately (`haiku-1_availability_memory.py`)
Idea: forecast share = (share in his last eight played games) × (fraction of the team's last eight games he played), so a player who missed half his team's games gets half his role. Football reason: axiom 2, playing time is forecastable; availability is a memory of missed games, not of usage. Risk: `now` already has p_active, so this may repeat part of the shipped forecast; the reading will say so if it fails.
Result: targets -0.10% (-0.17 to -0.02), carries +0.06% (-0.01 to +0.14), both +0.00% (-0.05 to +0.06); copies beaten 0, 19, 16. Fails the low bar. Reading: the availability rate hurts targets outright (2019 WR and TE most), which fits its likely overlap with p_active already in the shipped forecast; the carry side is only slightly positive, and only in 2020.

## Summary (memory direction, eight scored tries, haiku stage 2019-2020)

| try | idea | targets | carries | both | copies beaten (t/c/b) | low bar |
|---|---|---|---|---|---|---|
| decay_share | exponentially decayed share | +0.03% | -0.25% | -0.15% | 19/0/1 | no |
| shrink_share | share pulled to position average when few games | +0.18% | +0.13% | +0.25% | 19/19/19 | PASS |
| phase_share | last season early, this season later | +0.07% | -0.13% | -0.06% | 19/0/1 | no |
| confirm_change | role change needs two games in a row | +0.04% | -0.31% | -0.24% | 19/0/0 | no |
| volume_share | games weighted by team volume | +0.15% | -0.30% | -0.24% | 19/0/0 | no |
| team_travel | movers keep their career share | -0.01% | +0.05% | -0.01% | 13/18/12 | no |
| stale_pull | a long gap pulls the share toward career | +0.09% | -0.33% | -0.24% | 19/0/0 | no |
| availability_memory | share when played times games played lately | -0.10% | +0.06% | +0.00% | 0/19/16 | no |

Only the shrinkage try passes the low bar, out of eight. None of the three added here builds on e4 or another session's try, so there is no added-beyond figure to report. It is a plain additive gain, not a replacement for the team-pie baseline (e4: carries +0.72%, both +0.34%), so the next step would be to test it stacked on e4.
