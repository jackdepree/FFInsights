# New ideas for VOE and WAR, ranked by the chain and then tested

2026-12-25. The CEO: "Can you make new ideas related to voe and war? Then pass these new ideas through the best version of our chain analysis to predict the first ones to test. Then we will test them." Written before any ranking or test. A later change gets a date and a reason here.

**Done the same day:** [`IDEAS_REVIEW.md`](IDEAS_REVIEW.md).

**What they share:** VOE rates a job on one thing (sacks and hits, tackles for loss, points a target). Each idea adds **one ingredient the value leaves out**. The question: does it tell his next season's job value beyond the value we already publish?

## The ideas
Claude's odds are for the main test below. The middle and range are the link's size (0 = adds nothing; 1 = perfect).

| # | Idea | Players | Job value | Ingredient | Way | Odds | Middle (80%) | Known already |
|---|---|---|---|---|---|---|---|---|
| I1222 | Pressures belong in the pass-rush value | DL, LB | `rush` | pressures a pass-play snap (PFR, 2018 on) | more is better | 80% | +0.25 (+0.10 to +0.38) | VOE credits only sacks and hits. **Partly seen:** pressures tell next year's sacks (F112, the link grid) |
| I1223 | Missed tackles show a poor run defender | DL, LB, DB | `run_d` | missed-tackle rate (PFR, 2018 on) | more is worse | 25% | -0.03 (-0.10 to +0.03) | VOE credits tackles for loss and never charges a miss |
| I1224 | Stops short of the sticks steady the run value | DL, LB, DB | `run_d` | run stops a run-play snap (tackles that leave the offense short of a successful play) | more is better | 45% | +0.07 (-0.02 to +0.16) | Stuffs **instead of** tackles for loss failed (I451). This is beside them |
| I1225 | One job speaks for the other | DL, LB | `run_d` | his published pass-rush value | more is better | 40% | +0.06 (-0.03 to +0.14) | VOE rates the two jobs as if two men did them. The grid says most links are one talent seen twice |
| I1226 | Special-teams work marks the lesser defender | LB, DB | `rush and run_d` | share of special-teams snaps | more is worse | 35% | -0.05 (-0.13 to +0.03) | The coach's opinion, from a place we haven't looked. Playing time itself added nothing (I82, I818) |
| I1227 | Earning throws belongs in the receiver value | WR, TE | `receiver` | targets a pass play on the field | more is better | 40% | +0.06 (-0.03 to +0.14) | VOE rates points a target, never how often he earns one. Close to F1012, which was not shown |
| I1228 | First downs a target steady the receiver value | WR, TE, RB | `receiver` | receiving first downs a target | more is better | 30% | +0.04 (-0.05 to +0.12) | Chain-moving without the big-play luck |
| I1229 | Separation belongs in the receiver value | WR, TE | `receiver` | average separation (NGS) | more is better | 25% | +0.03 (-0.06 to +0.11) | It follows him to a new team. As part of a rebuilt offense value it added nothing (F513); not tried on his own next season |
| I1230 | Drops are the receiver's own fault | WR, TE, RB | `receiver` | drop rate (PFR, 2018 on) | more is worse | 20% | -0.02 (-0.09 to +0.05) | They barely repeat (0.25) |
| I1231 | Broken tackles belong in the back's value | RB | `back` | broken tackles a carry (PFR, 2018 on) | more is better | 35% | +0.06 (-0.05 to +0.17) | What he does alone, apart from his line |
| I1232 | Getting stuffed is the back's, not only the line's | RB | `back` | share of carries for no gain or a loss | more is worse | 25% | -0.03 (-0.13 to +0.07) | If the line owns it, it adds nothing |
| I1233 | A QB whose receivers dropped the ball was better than his value | QB | `qb` | his receivers' drop rate (PFR, 2018 on) | more is better | 20% | +0.03 (-0.11 to +0.17) | Bad luck that VOE charges to him |
| I1234 | Success a dropback steadies the QB value | QB | `qb` | success rate a dropback | more is better | 40% | +0.08 (-0.07 to +0.22) | Big plays and interceptions swing points; success swings less |
| I1235 | Sacks taken show next year's QB value | QB | `qb` | sack rate | more is worse | 35% | -0.06 (-0.19 to +0.08) | Sacks taken repeat better than points |
| I1236 | A lineman's flags belong in his value | OL | `line plus-minus` | penalties a snap | more is worse | 20% | -0.02 (-0.09 to +0.05) | The one number charged to him by name (own trait, +0.22 three seasons on). Adding flags to a lineman's play value made it noisier (H234); this is his flag rate beside it |

**Tempting but left out, because we've already lost there:** bigger nets, new ways to split a play's credit, playing time as a talent signal, contracts, leverage weights, sizing absences, coverage in the sum.

## Step 1: the ranking
**The chain's best version is the simple rule.** Our trained model only tied it ([`../maps/chains/REVIEW7.md`](../maps/chains/REVIEW7.md)). It forecasts a link from three things: how well the ingredient repeats, how well the job value repeats, and how the two go together in the same season.
- Use the rule as frozen: its form in `chosen.json` and the training links it learned from. Don't refit it to these ideas.
- The job value going in is the player's **own single-season rate**, unshrunk, as VOE defines it (`voe/values.py`). Ingredients are defined as in the grid's `stats.csv` where they're there.
- Several positions: a forecast for each, and the idea's number is their average weighted by season pairs. I1226 averages its two jobs.
- **Rank by the forecast's size in the direction the idea says.** The wrong direction ranks last.
- Beside it: a ranking by Claude's odds.
- The ranking program must never read an ingredient beside a *later* job value. **Freeze and commit the ranking before any test runs.** Then go on.

**What the rule can't judge:** it was built on stats that aren't made from the same plays. I1222, I1224, I1228, I1232, I1234 and I1235 overlap their job value, so mark them. It knows nothing of luck, so I1233 is a fair fight between it and Claude.

## Step 2: the tests
All 15 are tested, the top five first. The top five are the picks; the other ten show whether the ranking was any good.

**Main test.** Same player, back-to-back seasons, first seasons 2016-2023 (2018 on for PFR stats), both at VOE's floors for the job (`FLOOR`), 60+ pairs a position. The link between the ingredient this season and his job rate next season, with **his published VOE value** (three seasons, shrunk) and his one-season rate held fixed, centred on position and season. 90% range from 1,000 draws of whole players.
- I1236 has no published job value. Hold his line plus-minus as WAR reads it (one season), and forecast next season's.
- **Holds if** the range is clear of zero in the direction the idea says, and it survives a 10% false discovery rate across the 15. Pooled across positions, with each position shown.

**Beside it:** movers and stayers apart; the chain's own reading (one-season rate alone held); walk-forward squared error, last season's published value alone against it plus the ingredient, test seasons 2020-2024.

**Team test, for a top-five idea that holds:** put the ingredient into the value (weights fit on earlier seasons only, shrunk), and run VOE's roster-change test and WAR's weekly gate with the new value in place of the old. **It pays if** either gain has a 90% range above zero and the other isn't clearly worse. Then 2017-2018, as a check for a reversal, where the ingredient reaches that far.

**Never 2025.**

## Was the ranking any good?
Rank agreement between each ranking and the measured sizes in the stated direction, with a 90% range: the rule against Claude's odds against 1,000 random orders. Also the top five's average size against the other ten's. **With 15 ideas this can only show a big difference.** I1222 was partly seen, so show it with and without.

**Claude's odds:** at least two of the top five hold, 65%; the rule's order beats Claude's, 45%; any idea pays at the team level, 25%.

## Checks before any real test
- **Planted:** a fake ingredient with a link of 0, 0.05, 0.10 and 0.20 beyond the published value, on the real players. It must come back. Report the smallest size found 80% of the time, for each job.
- **Shuffled:** ingredients swapped among players of the same position and season give links near zero.
- **Rebuild:** the published values join one to one, and the one-season rates match VOE's own code.
- **Leaks:** a value for season s uses plays up to s only.

## The order, with a commit at each stop
1. Method note, code and checks.
2. The ranking, frozen.
3. All 15 tests.
4. The team test for the top-five ideas that hold.
5. `REPORT.md`. Verdicts are proposed; the strategy chat checks and closes them.

## What it can't say
A link isn't a cause. A player who has two seasons kept his job. Nothing here changes VOE or WAR as published: a new version is a build, with the CEO's sign-off.
