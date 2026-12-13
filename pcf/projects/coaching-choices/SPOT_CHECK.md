# Spot-check: I752, the causal gate (the CEO's pick, 2026-12-13)

The CEO picked I752 ("6; please spot check I752"). Script: run in the build's worktree with the build's own `gate.frame`, 2025 sealed, 132 changes 2006-2024 (77 head coach, 55 offensive coordinator). Each trait is in league sds; intervals are 90%, from 2,000 resamples of the changes. "Shuffled" is 500 copies with the newcomers' cards permuted within season.

## What the gate asked, and what it didn't

The gate asked whether the newcomer's old card forecasts the new season **better than** the team's own last season (a gap in r above zero). That is a race: a newcomer who moves the team halfway still loses it, because last season carries the roster, the quarterback and the coordinator who stayed. A treatment can be real and still lose the race. So the check asks the plainer question beside it: **with the team's last season held fixed, does the newcomer's card add anything?** (B: the newcomer's weight in one regression of the new season on both, all three standardised.)

## The rows

| Changes | n | Trait | A: the gate's gap | B: newcomer's weight (90%) | B: shuffled 95th | Team's own weight |
|---|---|---|---|---|---|---|
| All | 132 | readability | -0.14 | +0.12 (-0.02 to +0.28) | +0.09 | +0.28 |
| All | 132 | aggressiveness | -0.04 | **+0.26 (+0.12 to +0.38)** | +0.18 | +0.30 |
| Head coaches | 77 | readability | +0.12 | **+0.26 (+0.03 to +0.47)** | +0.18 | +0.07 |
| Head coaches | 77 | aggressiveness | +0.01 | +0.26 (+0.07 to +0.45) | +0.30 | +0.26 |
| Coordinators | 55 | readability | -0.47 | +0.05 (-0.13 to +0.26) | | +0.48 |
| Coordinators | 55 | aggressiveness | -0.11 | +0.24 (+0.05 to +0.42) | | +0.36 |
| **Head coaches with an earlier head-coach card** | 43 | readability | **+0.32** | **+0.43 (+0.19 to +0.63)** | +0.33 | -0.01 |
| **Head coaches with an earlier head-coach card** | 43 | aggressiveness | **+0.38** | **+0.56 (+0.34 to +0.71)** | +0.46 | +0.21 |
| Head coaches whose card is from coordinator jobs | 34 | readability | -0.09 | +0.03 (-0.29 to +0.39) | | +0.19 |
| Head coaches whose card is from coordinator jobs | 34 | aggressiveness | -0.51 | -0.15 (-0.39 to +0.13) | | +0.27 |

Both eras (2006-2014, 2015-2024) give the same picture: aggressiveness's newcomer weight +0.29 and +0.23, readability's +0.05 and +0.17.

**A trap I checked and threw out (C):** "does the change from last season point toward the newcomer" gives r +0.52 to +0.73 everywhere, which looks strong, but shuffled newcomers give +0.45 to +0.59. It is mostly regression to the mean: an unusual team drifts back toward average, and the average newcomer sits near average. Only the re-hired head coaches clear the shuffled copies on it (+0.67 against +0.64; +0.73 against +0.68), and narrowly.

**The bar the newcomers faced (E):** a team with no change repeats its own readability at r +0.56 and aggressiveness +0.51, against +0.30 and +0.29 for a changed team. So a change does break the team's habit; the open question was only what replaces it.

## Verdict

**The gate's "failed" stands as pre-registered: I752 stays killed.** Its rule was the race, written before the run, and the pooled race is lost.

**But the build's reading of it, "the newcomer's old card just doesn't say what changes" (F720), is too strong.** With the team's past held fixed:
- **A head coach who was a head coach before brings his habits with him.** His old card outweighs the team's past on both traits (readability +0.43 against -0.01; aggressiveness +0.56 against +0.21), and both clear the shuffled copies. These 43 also win the gate's own race (+0.32 and +0.38).
- **A card from a coordinator job doesn't transfer**, for head coaches (34) or for coordinators (55, readability). That fits the football: a coordinator's calls belonged partly to his head coach, so his "card" was partly someone else's.
- **Aggressiveness carries a little across all changes** (+0.26, above the shuffled +0.18), less than the team's past.

**The case against this reading:** the split by where the card came from was made after seeing the results, at n 43, so it is a lead, not a finding to ship on. The shuffled copies were not run for every row. And the earlier-head-coach group is the established coaches (re-hires), whose cards rest on more seasons and so carry less noise. Part of their edge may simply be a better-measured card, not a different kind of coach. Both point the same way for the simulator, though: trust a card built in the same job.

## What it changes

- **F720** is reworded: the pooled race fails, but a head coach's earlier head-coaching card carries (lead, n 43) and coordinator-era cards don't.
- **F725** ("his own average forecasts worse than the league in his first season") pools both kinds of new head coach; the split suggests it holds for first-time head coaches and not for re-hires. Noted on its row.
- **The CEO's answer to question 3** (lean toward the new coach, aware of the team's past) matches the numbers for a re-hired head coach (roughly 2 parts coach to 1 part team on aggressiveness). For a first-time head coach whose card comes from a coordinator job, the numbers say to lean the other way, toward the team's past. New idea **I782** tests that blend in `game-simulator`'s build.
- Nothing shipped changes: the shipped policy already keys pass or run on the coach, and the card stays descriptive (the CEO's answer to question 2).
