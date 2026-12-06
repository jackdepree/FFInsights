# Player opportunity, second round: the odds (written before any result)

> Claude, 2026-12-06, before any second-round run. The CEO approved the round the same day ("Ok let's build player opportunity's second round"). Sizes are a middle and an 80% range (W15, W19): a method on the same data has a low end below zero; a new column of information has a high end at least twice its middle. Gains are in percent of the rung below's (or the baseline's) squared error unless said. "Clear" means the interval's low end is above zero. I145 is not run (it changes the yardstick; it waits for the CEO's yes).

## What the round forecasts

- **Rest of season (ROS):** for every rostered running back, receiver and tight end at each Saturday run (weeks 1-14), his opportunities (targets, carries) per team game over the rest of that regular season, unconditional (a missed game counts 0). Test seasons 2019-2024, walk from 2016; earlier-seasons check 2014-2015 on the stand-in form.
- **Next season:** for every player rostered the season before, his opportunities per team game in the next season, made at 1 March (retrospective cadence). Test seasons 2019-2024 (walk from 2016), earlier-seasons check on 2015-2018 where the history allows.

## The ladders

ROS: R0 his last-8 counts × share of games he played; R1 participation's `snap_share_rest` × his pulled share per snap × the team's last-8 volume; R2 R1 with rung 2's team volume; R3 R2 reconciled to the team (I149); trees only if R3 beats R2.
Next season: N0 last season's opportunities per team game; N1 his last two seasons pulled toward the position (linear); N2 aging's next-season snap share × pulled opportunities per snap × the team's last-season volume; N3 N2 with role drift (I152); trees only if N3 beats N2.

## The bets

| # | Bet | Odds | Size |
|---|---|---|---|
| S1 | R1 beats R0 on ROS opportunities (every test season) | 85% | +12% (80% +6 to +18) |
| S2 | R2 clears R1 on ROS opportunities | 50% | +0.8% (80% −0.3 to +2) |
| S3 | R1's per-snap rate and R2 count on the ROS yardstick boards beside participation (receiving_rest, rushing_rest): receiving | 55% | +0.9% (80% +0.1 to +2.2) |
| S4 | The same on rushing_rest | 65% | +2% (80% +0.3 to +4.5) |
| S5 | **I149:** reconciling players to the team's forecast (MinT weights) beats the unreconciled R2 on ROS opportunities | 45% | +0.4% (80% −0.5 to +1.5) |
| S6 | I149: MinT weights beat plain proportional scaling | 35% | +0.05% (80% −0.1 to +0.2) |
| S7 | I149 on the ROS receiving board (yardstick), beside participation | 35% | +0.3% (80% −0.2 to +0.9) |
| S8 | **I412:** backups' ROS snap share after a bye is over-forecast by 1 point of share or more, clearly | 30% | the step, if shipped: +0.2% (80% −0.2 to +0.6) |
| S9 | ROS 80% ranges cover 75-85% per position | 55% | |
| S10 | A shipped ROS rung reverses on the earlier seasons (W14) | 10% | |
| N1 | N1 beats N0 on next season's opportunities | 80% | +4% (80% +1 to +8) |
| N2 | N2 (aging's share × rate × team volume) beats N1 | 45% | +1% (80% −1 to +3) |
| N3 | **I203:** aging's snap share added beside the pulled rate clears for opportunities, beating 19 copies | 40% | +0.6% (80% −0.3 to +1.8) |
| N4 | **I152:** role drift (the change in his last two seasons' role numbers and opportunities per snap) adds beside the level to next season's opportunities | 35% | +0.7% (80% −0.5 to +2) |
| N5 | I152: the drift's gain is larger for players under 26 than for the rest | 50% | 2× the older players' gain |
| N6 | **I250:** the QB room's rotation (one less the top QB's share of his team's QB touches) adds to the QB's next-season touch share beside aging's shipped rung, on 2016-2024 | 45% | +1% (80% −0.3 to +3) |
| N7 | **I413 (a):** a receiver's or back's target share carries through a QB change within 0.05 of r of the stayers' | 55% | |
| N8 | I413 (b): the share drops more after a coordinator or head-coach change than after a QB change | 35% | r drop 0.05 more (80% 0 to 0.12) |
| N9 | I413 (c): an owner-change shrink (the prior pulled toward the role's when the owner leaves) adds to next season's targets | 25% | +0.3% (80% −0.2 to +0.9) |
| N10 | **I184:** next-season ranges with forecast attempts (N2's opportunities) in the noise term improve the range score over last season's attempts plus a scale | 45% | −2% of the range score (80% −5% to +0.5%) |
| N11 | Next-season 80% ranges cover 75-85% per position | 50% | |
| N12 | N2 or N3 reverses on 2015-2018 (W14) | 10% | |
| G1 | **I340:** a dispersion per usage tier brings backs' carries and opportunities coverage to 75-85% (randomized) | 60% | range score −1% (80% −3 to +0.5) |
| G2 | **I341:** the line counts beside the shipped Saturday forecast on the receiving or the rushing board | 55% | +0.25% (80% −0.1 to +0.6) |
| G3 | I341: it still counts beside opportunity-quality's yards a chance | 35% | +0.1% (80% −0.1 to +0.4) |
| G4 | **I342:** a rookie prior from draft capital clears on rookies' next-game opportunities | 40% | +0.8% of rookies' squared error (80% −0.3 to +2) |
| G5 | **I343:** qb-talent's next-game forecast made for every rostered QB (before Saturday) passes `coverage_check` | 80% | |
| G6 | I343 (I246's test): that input counts on the passing board beside participation, beating 19 copies | 55% | +0.8% (80% +0.1 to +2) |
| G7 | **I258:** H144's chances with this season's role tie or beat the counts in place of them | 25% | |
| G8 | I258: beside the counts, summed chances add | 30% | +0.4% (80% −0.2 to +1.0) |
| G9 | Every shipped rung beats its 19 shuffled copies and adds no noise (range score) | 90% | |
| G10 | The ROS and next-season outputs pass the point-in-time checks (every state from games strictly before; as_of ≤ kickoff; train_end ≤ as_of) | 95% | |

## Open ideas this round considered, and the ones it won't run

Run: I149, I152, I184, I203, I250, I258, I340, I341, I342, I343, I412, I413 (above). I246 runs as G6 (I343's test). Fit but not run here, with the reason, are listed in RESULTS.md. I145 waits for the CEO's yes.

## Addendum, 2026-12-06 (before I191's rest-of-season run; written after the rest-of-season, next-season and next-game runs above, which it doesn't touch)

I191 (usage momentum, homed here for the rest of season: the brief's second-round list) was left off the table above by mistake, and the odds below are written before it is run. Input: the change in his snap share over his last 6 games played (mean of the last 3 minus the mean of the 3 before), made before each Saturday.

| # | Bet | Odds | Size |
|---|---|---|---|
| M1 | **I191:** the trend adds to rung 2's ROS opportunities (walk, 19 copies) | 25% | +0.2% (80% −0.2 to +0.6) |
| M2 | I191 counts on the rushing rest board beside participation (`score_input`, 19 copies) | 40% | +0.3% (80% −0.1 to +0.9) |
| M3 | I191 counts on the receiving rest board beside participation | 25% | +0.15% (80% −0.1 to +0.5) |

## Addendum 2, 2026-12-06 (the CEO: "Yes please run the control first and then ship"), written before the control's run

The control C: per target, least squares per position on his last-8 counts × share of recent games played, participation's rest-of-season snap share, and their ratio form (counts × rest snap share / his last-8 snap share), plus the history flag. Scored as R1 and R2 were (ROS opportunities per team game, 2019-2024, team-seasons resampled, per season; the rest boards beside participation with 19 copies; 2017-2018 earlier seasons).

| # | Bet | Odds | Size |
|---|---|---|---|
| C1 | C ties R1 on ROS opportunities (R1's edge over C has an interval including 0) | 55% | R1 over C +0.3% (80% −0.5 to +1.2) |
| C2 | R2 still beats C | 65% | +2.0% (80% +0.5 to +3.5) |
| C3 | C captures at least 90% of R1's +11.6% over R0 | 70% | |
| C4 | On the rest boards, R2 adds beside participation and C (the board's own gain over C) | 50% | receiving +0.6% (80% −0.2 to +1.5), rushing +1.5% (80% −0.3 to +3.5) |
| S11 | The reconciliation's sign flip is mostly row weighting: it loses on low-usage rows (participation rest share under 0.3) and wins on regulars | 65% | |
