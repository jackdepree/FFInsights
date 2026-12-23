# How a pass play works: case A (2026-12-23)

**The case in one line: a pass is priced before the snap and drawn after it.** The starting thought was "mostly settled before the snap". For a single play that is wrong. For the odds, summed over many plays, much of it is right.

Labels: **[E]** our evidence, **[R]** football reasoning, **[G]** guess. Nothing was tested to write this. Only columns and missing values were checked.

## The price and the draw

**[E]** On one dropback, what we know before the snap removes very little of the play-to-play spread (squared error): pressure 4.2%, sack 1.2%, completion 4.6%, time to throw 17.5%, depth 18.5% (F25; 2023-24, including coverage read after the season). Both sides' calls add to each other, with nothing extra from the combination (H65). Chaining the steps before the snap adds nothing (F29).

**[E]** One thing that happens during the play moves much more. Once you know pressure came, a sack chance's log loss (its error score) falls 31%, against 3% from everything before the snap (F41). Time to throw and completion also become more predictable (F27).

**[R]** A low share on one play does not mean nothing was settled. A 30% pressure chance can be exactly right and still not say which snap it hits. It may also hide things free data can't see (alignment, disguise, the pre-snap read). We can't split luck from blindness.

**[E]** Even over a whole game the draw is large: at most 47% of a game's pressure rate and 23% of its sack rate can be forecast (F32).

## The chain

| Step | Owner | What we know | Strength |
|---|---|---|---|
| 1. Pass or run | Head coach, partly the QB | Pass rate over expected carries season to season (r +0.55, F721); it is +0.59 with the same QB and +0.35 with a new one (F844). A backup gets 1.7 points fewer passes and throws 0.2 yards shorter (F390) | Good |
| 2. The shape of the call | Offense; defense answers | Quick passing is a plan (repeats 0.70, F28). Play action adds 2.6 points of completion, not depth (F389). Defensive calls follow the coordinator (F391) but last season's don't move next game's yards (F387) | Fair |
| 3. Does pressure come | Mostly the offense (QB plus line as a unit) | The offense holds 71% of the true spread in pressure rate and 81% in sack rate (H153). Next game's pressure: offense alone +2.8% over the league rate, defense +1.07% beside it (F313). A lineman's number is his line's (F10). A rusher's pressures are his own (F9, F921) | Strong |
| 4. What happens under it | QB | The sack-or-escape part follows him: repeats 0.42, movers keep 99% (F40), but only on the old provider (see below). Sacks per dropback repeat in both (0.45, 0.36; F45) | Unsettled |
| 5. Where the ball goes | Receiver and QB together; volume by role | Target share and depth mostly travel with the receiver (F1, F640: depth 82% kept). Depth also travels with the QB (73% kept, F186) | Strong that both matter; split unknown |
| 6. Is it caught | Partly QB, partly receiver, a little defense | Completion over expected is partly the team's (movers keep 35%, F13). A receiver's plain catch rate is more his (F17). Coverage adds about 1 point of share for completion (F26). Defenders' coverage numbers repeat weakly (F19), though how often a defender is targeted repeats 0.80 (F591) | Weak to fair |
| 7. After the catch | Receiver | YAC share travels (75% kept, F641). It is not the QB's (F186) | Good |

**[E]** Across steps 5 to 7, how open a receiver gets is largely his (F503, F995), yet it does not forecast his yards (F503, F998). No split of a pass's credit beat simple stats for receivers who changed team or QB, in 22 designs (F1013). A QB does lift the next receiver he throws to: 0.57 yards a target for each yard of gap between the two QBs' lift (F986), though this can't be separated from his play-caller and line.

**[E]** For forecasting, the part settled before kickoff is **volume**. Snap forecast × share per snap × team volume beats recent counts by 6.9% on next game's targets (F340). Splitting targets into designed and undesigned adds nothing beside that (F345).

## Where our findings disagree

1. **Whose is the sack trait?** After the pressure (F33, F40: movers keep 99%) or in the pressure itself (F45: from 2023 the after-pressure part repeats 0.08 and the pressure part 0.47). F522 shows the participation pressure flag shifted in 2021 while PFR's did not. **[G]** F45 is mostly the new provider's definition of pressure, not football.
2. **Who owns pressure?** F33 says half the QB and half the team, F20 says the QB more than a lineman, H153 says the offense far more than the defense, F9 says rushers' pressures are a skill. **[R]** These can all hold: they use different units (player, unit, team-game). A rusher owns his rate, but a defense sends a rotation against many offenses, so as a team it varies less.
3. **Who owns depth?** Receivers keep 82% and QBs 73% after a move. Each was measured alone, so each may carry some of the other. No crossed fit of depth exists (F652 did one for EPA a target: a tie).
4. **Does the defense matter?** Its tendencies are mostly its opponents' (F129), yet within a season its faced pass rate adds to the next game (F190).

## What free data can't show

- Who blocked or covered whom (axiom 10).
- Other receivers' routes: `route` is only the targeted player's. Separation exists only for throws he got (F996).
- When the pressure arrived. It is yes/no, and time to throw is missing on 98% of sacks (F27).
- Coverage and personnel in season: participation arrives after the season. FTN charting starts in 2022 and runs one to two weeks behind.
- The QB's pre-snap read, checks and protection calls.

## Where to use the data next (tests, not run)

1. **Price against draw, over a season.** For each team-season and QB, split every pass measure into the summed pre-snap odds (walk-forward) and the leftover. Ask which part repeats and travels with movers. This is the direct test of this case, and it needs no new data.
2. **Settle the sack argument.** Redo F40's split at game level on PFR's weekly pressures (QB by game, 2018-2025) in place of the participation flag. If the after-pressure trait returns in 2023-25, the disagreement is the provider's.
3. **[G] The step we skip: the QB's read.** FTN's `read_thrown` says first read, second, checkdown, designed or scramble drill (2024: 19,497 labelled plays, against 21,140 dropbacks). We have used it for target volume and QB inputs, but not to link pressure to target. Test: given pressure, does a QB's checkdown and throwaway share repeat and travel, and is that where his after-pressure trait lives? Small sample: 2022-2025, few movers.
4. **Cross QB and receiver on depth** so each is measured with the other held.

## What I stake the case on

1. **A single dropback stays mostly open at the snap, and pressure is its biggest fork.** *Wrong if:* a pre-snap model with any free inputs removes more than 20% of squared error for pressure, sack or completion on a held-out season. The risk is that alignment data we lack would do it, which this test can't see.
2. **The price of a pass belongs to the offense first, mostly the QB:** his depth, scrambles and sack rate travel (F186, F20), and the offense holds most of the spread in pressure and sacks (H153). *Wrong if:* on 2025-26 QB movers the old team's sack rate predicts better than the QB's own, or the defense's side adds as much as the offense's to next game's pressure.
3. **[R] What a forecaster can bank before kickoff is who gets the ball, far more than how well the play goes** (F340, F1, axiom 2). *Wrong if:* an efficiency input gains more than the volume forecast on the yards yardstick.

**Weakest points of this case:** claim 1 rests on one two-season look (F25) plus F41. "Offense first" leans on team-game results that mix QB, line and play-caller, and we have not separated those three.
