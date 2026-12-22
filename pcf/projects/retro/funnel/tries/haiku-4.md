# haiku-4: the team as a pie (notes)

Baseline to beat: `e4_pie` (targets -0.07, carries +0.72, both +0.34, copies 19/19, haiku stage).
Every try below keeps e4's two columns, `t_pie` and `c_pie`, and adds its own.

- **pie_active**: the team total re-split only among teammates likely to play, by each one's last-6 share of the team's targets and carries. Idea: when a teammate is out, his share should go to the active ones in proportion to their history, not to the shipped shares that still count him. Football says the roster's pecking order is stable and the redistribution is what a missing WR1 actually does. *Result (haiku, 2019-20): targets +0.51% (interval +0.19 to +0.83), carries +3.84% (+2.51 to +5.15), both +2.61% (+1.87 to +3.38), copies 19/19, low bar PASS. Beyond e4 (both +0.34): about +2.3 points on both. Suggests re-splitting a missing teammate's share among the active ones by history is where the pie was losing.*

- **pie_goalline**: carries split by each back's share of his team's goal-line carries (inside the 5) over his last 8 games, times the team's carry forecast. Idea: the goal-line back gets the touchdown carries, and a team's carries per game don't tell you who gets them. Football says goal-line roles are sticky within a backfield. *Result (haiku, 2019-20): targets -0.07% (e4's own number, so no new target signal), carries +1.00% (+0.29 to +1.73), both +0.44% (+0.03 to +0.86), copies 19/19 on both, low bar PASS. Beyond e4 (both +0.34): about +0.10 on both, +0.28 on carries. Suggests goal-line work is a small real addition to the carry pie, mostly RB 2020.*

- **pie_oppscale**: the pie's team totals scaled by the opponent's allowed-targets and allowed-carries (last 8, against the average of this week's slate). Idea: a team throws more against a leaky pass defence, and the team total should move before the split. Football says the matchup moves the total more than the split. *Result (haiku, 2019-20): targets -0.12%, carries +0.69% (+0.42 to +0.98), both +0.27% (+0.09 to +0.46), copies 10/19 on targets and 19/19 on both, low bar PASS. Beyond e4 it adds nothing: both is below e4's +0.34%, so the two extra columns hurt the fit. Suggests opponent-allowed numbers are already in the shipped team forecast and don't move the total again.*
- **pie_posmix**: the team's target total split first by position (last 8 weeks' share of the team's targets from RB, WR and TE), then each position's players by the e4 shares. Idea: a team's target mix between backs, wideouts and tight ends is steadier than any player's share, so it's the first cut of the pie. Football says a team's personnel shape is set by coaching more than by who is healthy. *Result (haiku, 2019-20): targets +0.42% (+0.22 to +0.63), carries +0.72% (+0.47 to +0.99), both +0.98% (+0.67 to +1.31), copies 19/19 on both, low bar PASS. Beyond e4 (both +0.34): about +0.64 on both, and targets go from -0.07 to +0.42. Suggests the team's position mix is steadier than player shares, and splitting by position first helps the target pie.*

## Summary

Four scored tries, all in the team-pie direction (the rule's minimum). Each contains e4's `t_pie` and `c_pie`.

| try | both (vs shipped) | targets | carries | copies beaten (both) | beyond e4 (both +0.34) |
|---|---|---|---|---|---|
| pie_active | +2.61% (+1.87 to +3.38) | +0.51% | +3.84% | 19/19 | about +2.3 |
| pie_posmix | +0.98% (+0.67 to +1.31) | +0.42% | +0.72% | 19/19 | about +0.6 |
| pie_goalline | +0.44% (+0.03 to +0.86) | -0.07% | +1.00% | 19/19 | about +0.1 |
| pie_oppscale | +0.27% (+0.09 to +0.46) | -0.12% | +0.69% | 19/19 | below e4 (no add) |

Rules: `--stage haiku --by haiku-4` only; no sonnet or final stage, no 2021+ data, no outcomes files opened. Tries were written from the HAIKU brief and the e4 example. No constants from results were put in any try.

## Round 2: four more scored tries (pie direction, chosen against score.py --list)

Overlaps avoided: rank curves (haiku-5 rank_share), rookie/newcomer arrival (haiku-8), who-is-out (haiku-8 top_role_split), per-snap rates (haiku-5), defence-side pies (haiku-7).

- **pie_redzone**: the team's targets inside the 20 (at the league's red-zone rate) split by each receiver's last-8 share of his team's red-zone targets. Idea: red-zone targets concentrate on a few receivers and tight ends more than whole-game targets do. Football says the red-zone target goes to the matchup and the scheme's go-to player, so the 20 is its own pie. *Result (first run, WITHOUT e4 columns, a rule miss by me; logged): targets +0.08% (-0.04 to +0.20), both +0.05% (-0.05 to +0.14), copies 19 on targets, low bar PASS. Re-run below with e4's t_pie and c_pie added.*
- **pie_redzone (re-run with e4 columns)**: same idea, with `t_pie` and `c_pie` added. *Result: see the re-run line below.*
- **pie_sharp** (try 7 of 8): each receiver's recent share squared, then the team total split on those weights, beside e4's columns. Idea: target shares are top-heavy, so the WR1 or the lead tight end takes more of the team's targets than his average share says. Football says a team's targets run through its best option far more than a flat share allows. *Result (haiku, 2019-20): targets +0.44% (+0.13 to +0.73), carries +0.72%, both +0.64% (+0.45 to +0.81), copies 19/19, low bar PASS. Beyond e4 (both +0.34): about +0.30 on both and +0.51 on targets. Suggests target concentration is under-forecast, mostly at WR.*
- **pie_recvback** (try 8 of 8): the team's carries split by each back's last-8 carry share, discounted by his last-8 share of targets, beside e4's columns. Idea: a back who catches passes has a smaller carry role, so the carry pie should not give him the full share of rushes. Football says a third-down back's carry share is smaller than his share of touches. *Result (haiku, 2019-20): targets -0.07%, carries +4.91% (+3.41 to +6.52), both +3.10% (+2.28 to +4.04), copies 19/19 on both, low bar PASS. Beyond e4 (both +0.34): about +2.8 on both, mostly RB carries. Suggests a back's carry share falls as his target share rises. Large for one run on two seasons; the next check is a spot-check of the discount, not a claim.*

## Round 2 table

Round 2 is the four-more request from the strategy session. Only three new ideas could be scored under the eight-try cap, because the first red-zone run counted before its e4 columns were added.

| try | idea | targets | carries | both (interval) | copies (both) | beyond e4 (both +0.34) | low bar |
|---|---|---|---|---|---|---|---|
| pie_redzone (run 1, no e4 columns: rule miss) | red-zone targets split by history | +0.08% | n/a | +0.05% | 19 | n/a | PASS |
| pie_redzone (run 2, with e4) | red-zone targets split by history | +0.01% | +0.72% | +0.39% (+0.23 to +0.56) | 19 | about +0.05 | PASS |
| pie_sharp | receiver shares squared, target concentration | +0.44% | +0.72% | +0.64% (+0.45 to +0.81) | 19 | about +0.30 | PASS |
| pie_recvback | carry share discounted by target share | -0.07% | +4.91% | +3.10% (+2.28 to +4.04) | 19 | about +2.8 | PASS |

Not run: a snap-momentum pie (never scored, out of cap). Other sessions had already tried rank curves, rookie arrival and who-is-out, so I avoided those.
