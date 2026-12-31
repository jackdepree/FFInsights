# VOE's pass rush: rules and odds, written before any result

2026-12-31. Brief: [`BRIEF.md`](BRIEF.md). Seen before this file: column names, the data counts in
[`counts.txt`](counts.txt), the play lab's write-ups and its simulator's code, and one timing run of
the simulator (500 and 4,000 plays at one setting). **No rating has been compared with any outcome.**
Code: [`core.py`](core.py) (tables, credits, statistics).

## What the data allows
- **A rusher's own pressures exist only by game** (PFR, from 2018). Play-level pressure says only
  that someone got there. So every per-man adjustment is made from the game's mix.
- Pressure is blank on sacks before 2023: a sack counts as a pressure (F34). Time to throw is blank
  on 97 to 100% of sacks: a play's own time is never used.
- Rushers sent is filled on every sack and 95 to 100% of other dropbacks.

## The versions
One credit a defender, per pass snap, less his group's rate (DL, LB, DB as VOE has them), shrunk
with VOE's 300 snaps. Only the credit changes.

| Name | Idea | Credit (a man-season) |
|---|---|---|
| `v4` | shipped | sack 1, half sack 0.5, quarterback hit 1 (a solo sack counts 2) |
| `plain` | I1982 | half his hit-or-sack plays, half his PFR pressures (pressures rescaled by the season's league ratio, so both halves are in the same units) |
| `press` | I1983 | his PFR pressures alone, rescaled the same way: a pressure is a pressure, sack or not |
| `press_n` | I1984 | the kept credit, less what an average man of his group would gain or lose from the games' mix of rushers sent |
| `press_n_hold` | I1985 | the same, also from how long the passers he faced usually hold the ball |

- Before 2018 (and for a man with no PFR id) the hit-or-sack plays stand in. No test season's rating
  uses a season before 2018, except the training years of the next-season defense fit.
- **Rushers sent:** each pass snap gets the season's league pressure rate at that number sent
  (3 or fewer, 4, 5, 6 or more); a man-game gets the mean over his snaps.
- **Hold time:** each pass snap gets the passer's mean time to throw over his **other** games that
  season, non-sack dropbacks only (league mean if under 30 of them); a man-game gets the mean.
- **The slope** (how much a man's own rate moves with the mix): front men (DL and LB), games of 10+
  pass snaps, seasons with 100+, within man and season, seasons 2018 to the rated season, as a share
  of the average rate. Expected shift = group rate x his snaps x slope x (mix less the season mean).
  It assumes a man's chance of a pressure rises in proportion with the unit's.

## Population
Front men: DT, NT, DE of 280+ lb (interior); other DE and OLB of 240+ lb (edge). 150+ pass snaps in
season S and S+1. Ratings are set in spreads within season and edge or interior. **Mover:** a new
main team. S = 2018-2023, outcomes 2019-2024: 966 pairs, 241 movers.

## The tests
| | Test | Outcome | Score |
|---|---|---|---|
| A | Team to team, his own rates | S+1 hit-or-sack plays and PFR pressures a pass snap | mean of the two correlations, movers |
| B | Team to team, his team | S+1, new team, the games he played: the unit's pressure (less its down-and-distance rate) and points saved (minus EPA over expected) a dropback, with him on less off | mean of the two correlations, each mover weighted by on x off / (on + off); 150+ on and 50+ off (236 movers) |
| G | Game to game | each S+1 game of 10+ pass snaps: the two rates | mean of the two correlations, weighted by the game's snaps; movers, then all |
| C | Next season's team defense | VOE's own (`rct.gain`, columns rush and run_d), seasons 2019-2024 | `rct.versus` against v4, points of last season's error |
| D | When he sits, same game | the war/onoff judge's pass-rush design, its saved rows, 2019-2024 | points of pressure per spread of the rating gap, and each version less v4 |

90% ranges resample whole teams (the new team in A, B, G; the judge's own two-way errors in D).
Gains by season for every test. **Shuffled copies** (ratings dealt again within season and group):
A, B and G must read zero; in C the shuffled rush column must add nothing over no rush column.

## Keeping a step, and winning
- A step is **kept** over the simpler one only if its A or B range is wholly above zero, and none of
  its A, B or C differences is wholly below. Otherwise it is a tie and the simpler one stays. A gain
  that leans one way with a range over zero is reported as small.
- Order: `plain` against `v4`; `press` against `plain`; `press_n` against whichever of those two is
  kept (`press` if kept, else `plain`); `press_n_hold` against `press_n` or, if that isn't kept,
  against the same base.
- **A winner** (candidate version 5) is ahead of v4 on A with its range above zero, ahead on B by the
  point, and not wholly below v4 on C. Nothing ships either way.
- **Versions tried:** v4 and four. For the chosen one only, shrink 150 and 600 are reported on A
  as a sensitivity, after the choice; they can't change it.

## The lab test (I1986)
Pocket 1.0, four rushers, all 30 settings. 32 teams of four fixed men (speed and power each drawn once,
standard normal, in the lab's own units), 500 dropbacks a team, blockers drawn fresh each play.
Truth: the lab's own blend of speed and power for his spot; ranks are within edge or interior.
Credits: **sacks** (who got him down; the lab has no quarterback hits, so this stands for v4),
**pressure** (first man to pressure him, or the man who sacked him), **plain** (the mean of the two).

- **Check 1:** one man +2 units in both traits, the rest at 0, against all at 0 on the same dice: the
  team's pressure rate rises in at least 27 of 30 settings, for an edge spot and an interior spot.
- **Check 2:** all men at 0: odd plays against even plays, each credit's correlation across men within
  position, averaged over settings, is within 0.10 of zero.
- **If either fails, the lab part stops.** Score: rank correlation with truth, pressure less sacks, per
  setting; "pressure ranks better" needs a positive difference in at least 27 of 30.

## Planted checks before the real tests
No real outcome is joined to a rating. A, B, G: outcomes made up on the real rows and ratings, so
that v4 correlates 0.40 (B: 0.20) and the other version 0, 0.02, 0.05 or 0.10 higher (as far as two
ratings that alike allow). C: last season's fit plus reshuffled leftovers plus a planted part that
only the new version holds. D: the judge's own (a planted 0.9 point a spread). A test that finds the
expected size less than 60% of the time is reported as **can't see it**, never as "no effect".

## 2025 weeks 1-16
One run, `v4` and the single chosen version, A and B, ratings from 2024. Recipe committed first. It
is a **second look** at these movers' rates (I1674). No C (2025 has no situation model). Nothing from
week 17 on, nothing from 2026.

## Odds (Claude, before any result)
Sizes are the version less the one it is compared with. "Range above 0" is the chance the 90% range
clears zero.

| Claim | Test | Point ahead | Range above 0 | Middle (80% range) |
|---|---|---|---|---|
| I1982 `plain` over v4 | A | 95% | 80% | +0.055 (+0.020 to +0.085) |
| | B | 60% | 12% | +0.010 (-0.040 to +0.060) |
| | G, movers | 90% | 60% | +0.020 (+0.000 to +0.040) |
| | C | 35% (I1982's) | 7% | +0.5 points (-1.0 to +2.0) |
| | D, points a spread | 60% | 20% | +0.05 (-0.15 to +0.30) |
| I1983 `press` over `plain` | A | 35% | 15% | +0.010 (-0.030 to +0.040) |
| | B | 50% | 8% | 0.000 (-0.030 to +0.030) |
| I1984 `press_n` over its base | A | 25% | 8% | +0.005 (-0.020 to +0.030) |
| I1985 `press_n_hold` over that | A | 20% | 5% | +0.003 (-0.020 to +0.020) |
| Some version wins | A, B, C | | 45% | |
| The chosen over v4, 2025 movers | A | 50% | 10% | 0.000 (-0.070 to +0.080) |
| I1986 checks pass | lab | | 45% | |
| I1986 pressure ranks better, if they pass | lab | 85% | | +0.10 (0.00 to +0.20) |
