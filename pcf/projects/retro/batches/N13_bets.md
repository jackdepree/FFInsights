# Night batch N13 (dline-play v3): the odds (written 2026-12-06, before any result)

Branch `claude/n13-dline-play-v3-95307a`. Every script calls `seal()` first (decision 0079); every read stops at 2024.

## The build, fixed before any result

- **The rusher's rating:** his stuffs over last season's down-and-distance rate, over every earlier designed run known before the kickoff, divided by (carries + 100). Dline-run's rule (100 carries), on stuffs because the stuff rate stays the target.
- **The candidate (v3):** dline-play's run inputs rebuilt on runs net of that rating: `d_sn` (the adjusted last-8 window) and `prior_sn` (last season's net rating), in place of `d_st` and `prior_st`. Targets, windows, pulls (refit the same way) and the walk are v2's.
- **Only this candidate can ship.** One side variant is reported and cannot ship: dline-run's own form (the front's success over expected to date, net of the rusher), as a column.

## Pass rules

- **Ships as v3** only if on `front_run_next_game` (target `fst`, 2018-2024) the candidate's gain over v2 has its 90% interval above 0, it beats all 19 shuffled copies, it doesn't reverse on 2008-2015, and team-strength's drop-one isn't clearly worse than with v2's rating. A tie goes to v2.
- **Drop-one:** team-strength's bottom-up margin, 2021-2024, leave one season out, with the run column taken out (the base), with v2's, and with v3's.
- **I511:** the step is the absence effect per missing DL starter in 2021-2024 less that before 2021 (2016-2020; PFR 2018-2020), 90% from resampled team-seasons. It "shows there too" if the step is negative on both sack rate and PFR's pressures a dropback, and at least one interval is below 0.
- **I444:** the yardstick's `score_input`, 19 copies, rushing yards next game.

## Odds

| Bet | Odds | Size (middle, 80% range) |
|---|---|---|
| **I442a** v3 ties or beats v2 on `front_run_next_game` (point or interval not below 0) | 60% | +0.05% of squared error (−0.3% to +0.4%) |
| **I442b** v3 clearly beats v2 (so it can ship) | 15% | (as above) |
| **I442c** with v3's column, bottom-up no longer loses to no run part (interval not wholly below 0) | 20% | −0.7% against no run part (−1.2% to −0.2%) |
| **I442d** v3 reverses against the league average on 2008-2015 | 3% | n/a |
| **I511** the 2021 step shows on sack rate and PFR's pressures | 45% | step on sack rate −0.5 points a man (0 to −1.5) |
| **I444** (added here: the rating is now in the package) the carrier's stuff, success and yards ratings add to next game's rushing yards | 35% | +0.2% of squared error (−0.1% to +0.7%) |

I444's own row (45%, +0.3%) stands in `IDEAS.md`; the 35% is today's, lowered because the crude board already holds the back's yards a carry (F512's lesson).

**What we expect (W16):** v3 ties v2 and v2 stays pinned; the drop-one still costs; the sack step is too noisy to clear, so I511 comes out "not shown" more often than not.
