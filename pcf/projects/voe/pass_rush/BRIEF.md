# VOE's pass rush: a better credit, with the play lab's evidence (brief, 2026-12-31)

**The CEO, 2026-12-31:** "can you start the voe pass rush optimization? I would love it if you were able to take some evidence from the early findings of the play lab to apply to the voe pass rush fix."

**Question:** which way of paying a pass rusher follows him best, first team to team, then game to game, and does it forecast the next season's defense at least as well as VOE version 4?

**Today:** VOE v4 pays sacks and quarterback hits (a sack usually counts twice, F1603), against his position group, pulled toward average with a weight of 300 snaps. It uses no pressures.
**Why now:** last season's plain pressure and hit rates beat VOE for rushers who moved, 0.449 against 0.363 (F1851). The outcome there was those same two rates, so whether this is *value* is untested.

## What the play lab offers
| Lab evidence | Real or sim | What it suggests for VOE | Idea |
|---|---|---|---|
| Only 26% of pressures end in a sack; 10% scramble, 8% throwaway, 56% thrown (`play-lab/pocket_shape/pressured.txt`, 2023-24). What lasts in a sack rate is mostly the passer's (F1785) | Real | Pay the pressure. How it ends is mostly the quarterback and luck | I1983 |
| With the same time to throw, six rushers get about 19 points more pressure than four (F1802) | Real | Grade a man against the number of rushers sent | I1984 |
| Pressure climbs from 6% (ball out under 2 s) to 62% (4 s or more) | Real | Grade him against how long the quarterbacks he faced usually hold it | I1985 |
| Ends get more than tackles, and taking position out made VOE worse (F1940) | Real | Keep the present groups. Don't go finer | fixed |
| Pocket 1.0 gets four-man pressure, sacks and sacks per pressure about right (its 30 settings disagree on timing) | Sim | A place where the truth is known: plant good and bad rushers and see which credit rule ranks them best | I1986 |

**Sim results never enter VOE as numbers.** The lab picks between rules; real seasons decide.

## Order
1. **Look at the data first** (counts only): PFR pressures start in 2018 and may exist only by game, not by play; the pressure flag is blank or biased on sacks before 2023 and changed source in 2023 (F34, F1803); time to throw is blank on nearly all sacks (3% filled). If I1984 or I1985 can only be done from a game's mix or from the passer's other games, write that down as the design. Never use a play's own time to throw where sacks are blank.
2. **Commit rules and odds before any result.** Then the planted check: how big a gain can each test see? `play-lab/position_rates.py` read a pass rush change of -2.04 with a range of about 2 points either way, so a gain under 2 to 3 points on next season's defense probably can't be seen. Say so rather than "no effect".
3. **The lab test (I1986),** pocket 1.0, four rushers, all 30 settings. Two checks must pass first: a planted strong rusher raises his team's pressure, and equal rushers get no repeatable ranking. Experiment C failed exactly these (`play-lab/run/EXPERIMENT_C.md` and I1880), so stop there if they fail. One season's worth of snaps per man, position by position. Time a small run first; keep the whole test under about 20 minutes.
4. **The real tests,** one step at a time from v4: plain rates (I1982), then I1983, I1984, I1985, each kept only if it earns its place over the simpler step.
5. **The causal check:** when he sits in the same game, which version best sizes the drop in his team's pressure (F1190's and F1710's design)? Same men, same games for every version.

## Scoring, in the CEO's order
1. **Team to team:** movers, 2018-2023 into 2019-2024. Two outcomes: his own next pressure and hit rates, and something that isn't the same stat (his new team's pressure and points allowed a dropback with him on against off). Report both; the first alone can't win it.
2. **Game to game.**
3. **Next season's team defense,** VOE's own test (`rct.gain`, `rct.versus` against v4), seasons 2019-2024.

90% ranges by team, gains by season, a shuffled copy that must gain nothing. Count every version tried.

**2025 Weeks 1-16 are open** (decision 0157). Use them once, for the one chosen version, after its recipe is committed. The movers' rates there were already read for I1674, so call it a second look. Nothing from 2025 Week 17 on, nothing from 2026.

## What counts as a win
- Ahead of v4 for movers on both outcomes, and not worse on next season's defense.
- A real but uneven gain is reported as small, not killed. A tie goes to the simpler version.
- **Nothing ships from this session.** A winner is written up as a candidate version 5 with its case against. WAR reads VOE's job values pinned at version 3, so nothing in WAR changes; leave that pin alone.

## Odds (Claude, 2026-12-31, before any test)
In `IDEAS.md`, I1982 to I1986.
