# Brief: Outcome distributions v1 (`outcome-distributions`)

**Status:** agreed 2026-12-22 (the CEO: "yeah, I agree with the outcome distributions brief") · **Layer:** composite, plus one small product (the stacking tool) · **Cadence:** in_season

> Drafted after the [kickoff](KICKOFF.md) and both [exploration](EXPLORATION.md) rounds. The numbers below are from them unless said.

## The usual way
Professionals get a player's range by simulating games, by fitting the quantiles directly on past outcomes, or by reading prop prices. Ranges are judged by whether they hold (does the 80% range catch 80%?) and by how narrow they are once they hold.

## Analogies
- **Weather ensembles.** A raw forecast is too confident; its spread is fitted on its own past misses.
- **Portfolio risk.** What matters for a lineup isn't only each player's swing, but which players swing together.

## CEO hunches
The CEO gives confidence only. Full words and tests are in [HUNCHES.md](../HUNCHES.md).

| # | Claim | CEO | Claude | Verdict |
|---|---|---|---|---|
| H277 | Roles and archetypes say who has a high floor and ceiling | 30% | 20% | **Failed** |
| H278 | Some roles on a team move opposite ways | 40% | 75% | **Real** (two backs share the carries, -0.15); **doesn't pay** |
| H279 | Some receivers are hedged by the game script | 15% | 20% | **Unclear:** true of the average receiver, no player shown to keep it |
| H280 | A dominant defense gives its back more work | 60% | 85% | **Held** (+0.9 carries after halftime); doesn't forecast |
| H281 | Offense-and-defense role pairings change the spread of outcomes | 15% | 7% | **Failed** |
| H282 | How an offense's pieces combine explains floors and ceilings | 35% | 20% | **Failed** |
| H283 | Cleaning past weeks with the passing game narrows the range | 25% | 20% | **Failed** |
| H285 | Stacking a QB with his tight end does at least as well as with his WR1 | 30% | 30% | **Held** (at least level; not shown better) |
| **H286** | Stacking a QB with a **cheap** tight end beats an expensive one | 35% | 40% | **Open: tested here** |
| **H287** | A hot QB facing a bad defense, whose salary hasn't caught up, beats his salary | 20% | 25% | **Open: tested here** |

## Methods
1. **Ranges fitted on past misses, moving smoothly with the projection.** Simple and proven here. Assumes next season's misses look like past ones.
2. **Simulated stat lines** (draw volume, then yards, then touchdowns). Tested and dropped: its ranges came out too narrow (68%).
3. **Exploratory: a flood engineer's curve for the far tail** (I1018), which smooths the rare 95th and 99th percentile weeks instead of counting them. Small and real (+0.13%).

## What we expect
**A weather office's flood desk.** `fantasy-projections` says how much rain to expect. This says how bad the bad days get, and which rivers rise together. It doesn't redo the middle.

- **Lesser-known players get clearly better ranges; the top 30 get the same as today.** The exploration's whole gain was below the top 30.
- **It won't help beat ECR.** Better ranges lifted ECR's forecast as much as ours.
- **Stacking reaches top scores more often,** by less than the exploration's +43%, because real prices differ from our stand-in.
- **No input about roles, matchups or script moves a range.** They tied, so they aren't rebuilt.

Reports explain in detail only what goes against this.

## The noise ceiling
- **A player's own width:** about 0.55% of the range score, and only in hindsight. Chosen on half his games, it made the other half worse.
- **Tying a QB to his receivers:** +0.74% on their summed points, which is all there was to win.
- **Fit noise:** 0.10%. Read any gain under about 0.15% as noise.
- **Stacks:** the matched swap sees a real effect of about +9% or more on the top-1% rate.

## The question
For every quarterback, back, receiver and tight end next week: how low and how high could he go, and which players should be put together to reach a top score?

## Why it matters
- **Waivers, deep leagues and late best-ball rounds** use exactly the players whose ranges are weakest today. The CEO, 2026-12-22: "Yes better ranges for lesser-known players if worth shipping."
- **Tournament lineups:** the CEO stacks by habit; the tool does it by a tested rule.
- `fantasy-projections`, start/sit and later the props board read these ranges.

## Terms
- **Standard:** range score, coverage, walk-forward history, vault, ECR, planted effect ([glossary](../../docs/GLOSSARY.md)).

| New term | What it means |
|---|---|
| **Tier ranges** | Today's: one width per position and volume group |
| **Smooth ranges** | The floor, middle and ceiling follow the projection along a fitted line, by position |
| **Split ranges** | Tier ranges for the top 30 at each position, smooth ranges below (I1031) |
| **All-in range** | A range that includes the chance he doesn't play, counted as zero (I1029) |
| **Stack** | A QB with one or more of his own receivers or tight ends |
| **Matched swap** | The same lineup with the stacked player swapped for one at a like price and projection from another game |
| **Top-1% rate** | How often a lineup reaches the score the best 1% of random valid lineups reached that week |
| **Salary-implied points** | What a player at that salary and position usually scores, fitted on earlier seasons |

## Builds on
| Project | What we use | Why |
|---|---|---|
| `fantasy-projections` | Its forecast and past misses, once built. Until then, the exploration's R1 | The middle the ranges sit on |
| `availability` | The chance he plays | All-in ranges |
| `td-expert` | Expected touchdowns | The QB's touchdown share (I1017) |
| `odds-collection`, ECR | Not inputs. ECR is a bar only | |

**No cycle.** This expert is a function: it takes any forecast and its past misses, and returns ranges. `fantasy-projections` calls it. It never reads the product's code.

**Already tried, don't repeat:** a boom-or-bust rating per player, roles, matchups, script, wild-week carry-over (F932), tying opponents, simulated stat lines, tied draws for picking lineups.

## Assumptions
- Next season's misses are shaped like past ones. *Tested on 2020-2021.*
- 2014-2021 salaries behave like today's. *Checked against the few weeks the CEO saves by hand.*
- Random lineups stand in for real opponents. *Not testable for free, so no claim about money is made.*

## What the build tests
Odds and ranges are the rows' own.

| Row | Claim | Odds | Expected (80% range) | Pass rule |
|---|---|---|---|---|
| **I1031** | Split ranges beat smooth ranges everywhere | 65% | +0.3% (0% to +0.7%) | 2020-2021, which the split wasn't chosen on: interval above zero. A tie goes to smooth everywhere, the simpler one, **unless** the top 30 get clearly worse |
| **I1029** | All-in ranges, brought inside the band | 75% | +9% on all listed players (+3% to +12%) | Interval above zero, and 80% ranges hold 75-85% |
| **I1032** | Tie opponents at the ceiling only | 30% | +0.3% on the ceiling (-0.6% to +1.2%) | 2020-2021 first; interval above zero and above 19 shuffled copies |
| **H286** | Cheap tight end stacks beat expensive ones | CEO 35%, Claude 40% | -3% relative (-25% to +20%) | Real salaries, 2014-2021, same total salary: top-1% rate, interval above zero. Then each against its own matched swap |
| **H287** | The hot, underpriced QB against a bad defense beats his salary | CEO 20%, Claude 25% | +1.0 points (-0.6 to +2.4) | Real salaries, 2014-2021: points above salary-implied, against other QB-weeks at the same salary; interval above zero |
| **I1061** | H287's plain twin: does any one part help alone? | 45% | +0.3% (-0.2% to +0.9%) | Each part added to salary alone, scored on later seasons |
| **I1078** | FanDuel's price adds to DraftKings' own | 45% | +0.3% of squared error (0% to +0.9%) | The test in `retro/dreams14/final.md`, 2014-2021 |
| **The salary model** (the CEO's lasso) | It beats round one's price curve | 85% | misses by 20% less (5% to 35%) | Typical miss in dollars on 2021, fitted on 2014-2020. If it loses, the curve stays |

- **A planted effect is found first** (W37), before any null is trusted.
- **H286's power is reported before its result.** If the test can't see a difference of about 20%, a miss is "unclear", not "failed".
- **The backlog rule applies:** any other open idea that fits is run or listed with a reason.

## Tests
Half-PPR range score, 90% intervals that resample weeks, gains per season. VALIDATION's bars don't change.

| Piece | Ships if | Otherwise |
|---|---|---|
| **Ranges below the top 30** | On 2020-2021 the gain over tier ranges is clear below the top 30, 80% ranges hold 75-85%, and the top 30 lose nothing clear | Tier ranges stay |
| **All-in ranges** | I1029 passes | Ranges stay "if he plays", with the chance beside them |
| **QB-and-receiver totals** | Their combined range still holds 75-85% on 2020-2021 | Left out |
| **The stacking tool** | The matched swap is clear on 2014-2021 with **real** salaries | The tool waits; the finding is written up |

- **The bet for ranges below the top 30:** +2% there (80% +0.5% to +4%), 80% sure it clears. Not cut to a fifth (W38), because it changes the rule's shape rather than adding an input, and it was level across three seasons. The case against that: it was measured on the seasons it was chosen on.
- **The ECR bar gets the same ranges as ours** (the CEO: "We should try to beat the strongest version of ecr").
- **The vault:** 2025 opens once, at the end, for the ranges only. The tool has no free 2025 salaries.

## Inputs and outputs
**Inputs:** a walk-forward forecast and its past misses, the chance he plays, expected touchdowns, RotoGuru's 2014-2021 salaries (research only, never published).

**Outputs**
- **Ranges:** player-game q05, q10, q50, q90, q95 and q99, plus the chance of a dud and a boom, in the standard schema. The far tail uses I1018's curve; QBs use their touchdown share (I1017) if it still helps on 2020-2021, since 2023 carried it.
- **QB-and-receiver totals:** a range for the pair.
- **The stacking tool:** give it a week's salary file and it returns lineups that stack the QB with his best receiver, then fill by projection. It offers a second receiver as a riskier choice. With no salary file it ranks the week's stacks instead.

**Salaries stay manual.** DraftKings' terms bar automated collection, so the tool reads a file the CEO saves; nothing fetches one.

## How it will be used
Start/sit and waivers read the floors and ceilings. The tool is for **tournaments**. In head-to-head contests stacking showed nothing, and two receivers cost a little. It never promises a profit.

## Plan
One build session, overnight, after `fantasy-projections` v1 so the ranges sit on its final forecast. If this one runs first, it uses R1 and is refitted later.
1. The range function in `composites/`, with leakage checks.
2. 2020-2021, then I1031, I1029, I1032 and I1017's recheck.
3. Real salaries: the salary model, the matched swap, H286, H287, I1061, I1078.
4. The stacking tool in `products/`.
5. The vault once, then RESULTS.md with the interface card and the case against.

**Left out of v1:** tied draws, ranges per stat for props, best-ball drafting, contest payouts, kickers and defenses.

**The case against, to carry into RESULTS:** the headline gain is in bench players; round two's stacking edge fell each season (+54%, +41%, +34%); real contests are full of stacks, so the edge there is likely smaller.
