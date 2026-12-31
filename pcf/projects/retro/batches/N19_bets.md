# Batch N19 bets: scheme ambiguity (H214)

Written 2026-12-31 before any team or coach is scored. The odds and the pass rule are H214's row, written 2026-12-10, and are not changed here.

## Odds (from the row)

- **CEO:** 25%, "we'll find something significant between the schemes, something that follows the scheme patterns".
- **Claude:** 35% for the whole claim. Parts: teams differ beyond shuffled copies 75%; a play-caller's ambiguity repeats about r 0.3 (80% 0.0 to 0.55); the scheme's own part is at least 0.1 of the variance 20%; margin beside Elo 5%; next-season EPA 10%.

## Pass rule (the row's words)

> a position classifier (multinomial logistic, then trees as the second rung) on v2's shipped player codes, fit walk-forward on earlier seasons only, gives each player-season the chance of his depth-chart position; **ambiguity** = 1 minus that chance, snap-weighted per team-season and side (offense under its play-caller, defense under its coordinator); precision and recall per position per team reported, as the CEO asked. Holds if (a) team-season ambiguity varies more than in all 19 copies that shuffle players across teams within position and season, **and** (b) the same play-caller's ambiguity repeats from season to season (r >= 0.2, 90% lower bound above zero) and keeps under half of that repeat after a play-caller change. Read beside it, not required: (c) whose is it, the movers split, and a side read with edge rushers merged (DE with OLB) so naming alone can't carry it

## How the words are read (fixed now)

| Term | Reading |
|---|---|
| Player codes | `a0..a7` and `v0..v7` of the PCA history (`823d8d59`), the shipped rung. Not `p` (centred within position) or `t` (the team's) |
| Position | v2's nine groups (`pos`), the label its 80-85% recovery is measured on |
| Classifier rung | Trees replace logistic only if their log loss is lower with a 90% interval above zero (players resampled). Result: **logistic** (0.355 against 0.375) |
| Scored seasons | 2017-2024 (2016 only trains). Codes for 2017-2020 come from v2's frozen 2016-2020 fit, which saw those seasons' rates (no positions), so 2021-2024 is also reported alone |
| Play-caller | The staff table's opening coordinator; none if the job changed mid-season (decision 0097). Head-coach version reported beside, not in the rule |
| Spread, (a) | Mean squared team-season deviation from its season-and-side average, **both sides pooled**, 19 copies. Each side and season beside |
| Repeat, (b) | Pearson r of that deviation, season S and S+1, same team and side, pooled sides: same coordinator, against a new one. 90% interval resampling the 32 franchises |
| "Keeps under half" | r after a change < half of r with the same coordinator |

## Power check (no real team result read; `n19_power.py`, output in `n19_power.txt`)

Each draw keeps the real rosters, snaps and coordinators, redraws every player's ambiguity (position-season mean and spread, a personal trait repeating at the real player-level r +0.34), and adds a coordinator effect. 200 draws each.

| Planted (share of team-season spread that is the coordinator's) | (a) | (b) | Both |
|---|---|---|---|
| Nothing | 0% | 19% | 0% |
| 0.2 | 49% | 61% | 30% |
| **0.3 (the size in the odds)** | 90% | 84% | **76%** |
| 0.5 | 100% | 99% | 99% |

- **What a miss means.** At 0.3 or more, a miss reads as "failed" (seen 76-99% of the time, just under the usual 80% at 0.3). A smaller effect (0.2 or less) is "couldn't see it" more often than not.
- **(a) as worded is stricter than 1 in 20.** With nothing planted it passes 0.5%, because a copy moves a player's snaps with him and makes lopsided teams. Shuffling only the values gives 5.5%. The row's rule stands; the values-only version is reported beside it.
- **(b) alone passes 19% on roster carry-over**, so a pass of (b) without (a) means little.
- **The two outcome reads can't see their planted sizes** (next-season EPA, partial r 0.15: 10%; margin, 0.5 points per sd: 6%). They are run because the row names them, and a miss there is "couldn't see it".

## Beside reads

- **Movers (c):** players who change team: does next season's ambiguity go with his own last season, or with his new side's last season?
- **Edge merged:** DE and OLB as one EDGE class (fine depth label), the whole rule again.
- **Outcomes:** walk-forward, targets 2020-2024: does last season's offense ambiguity lower squared error beside (EPA a play) and beside (Elo, for the game margin, home minus away)?
