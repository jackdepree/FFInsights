# Player style, the build: the odds (written before any run)

> Claude (the build session), 2026-12-09, before any run of the build code. The CEO started the build ("please start building player-styles expert", 2026-12-09). The first three bets are copied from the brief's "Odds (Claude, before the build)"; the rest add odds for each rung and each check. Sizes are a middle and an 80% range (W15, W19): a method on the same data has a low end below zero; a new column of information has a high end at least twice its middle. Gains are **points of the squared error removed**: the share of the target's squared error (each season's average out) that a forecast removes, and a gain is the difference between two forecasts' shares. "Clear" means the 90% interval (resampling players) sits above zero. A tie goes to the simpler, faster model (rule k).

## What the build tests

**The table:** one row per player and season, each portable measure as a raw rate and its denominator, a shrunk rate with its 80% interval, and its share kept across moves by position group. Which measures are portable is decided by re-running the sort on the build's own training seasons (the movers design, `pcf.validation.owners`: stayers repeat ≥0.2, movers keep ≥50% of it, movers' interval above zero), in a walk: the cell list for a row's season uses pairs ending before it (rule e).

**The no-noise target (approved by the CEO, 2026-12-08):** a mover's next-season yards in the crude yardstick's units, each season's average out: receiving yards a dropback for pass-catchers (WR, TE), scrimmage yards a snap for RBs, EPA a dropback for QBs. **The baseline:** his own last-season value of that target plus roles-archetypes' role table (`t0`-`t5`) and coordinates (`z0`-`z5`, run `696a3f0b`), in one ridge. Movers whose next season is 2021-2024 are held out; stayers are reported beside. Defenders have no yardstick yards target, so they enter only through the per-measure checks (kept, the held-out re-check).

**The ladder:**
1. The last season's **raw rate**.
2. The **shrunk rate** (empirical Bayes: the player's seasons up to the row's, weighted by sample, toward the position-and-role mean).
3. **Ridge** with the baseline's inputs plus the shrunk table, on the no-noise target.
4. **Structured:** the table as extra coordinates in a refit of roles-archetypes' offensive latent space (`SPACE["offense"]` plus the table's columns), the refit coordinates in place of `z0`-`z5`, scored against roles-archetypes as it is. A test only.

**Checks on every rung:** the shuffled null (rows permuted within position and season, 19 copies; the real gain must clear zero and beat every copy's), five fitting seeds where a fit has a seed (decision 0083; ridge has none, the structured rung's PCA has none either, so five seeds go on the shuffles and the resampling), the earlier-seasons check (W14: movers with next season 2018-2020 from the same walk), the held-out re-check that each portable measure still follows on 2021-2024, and gains per season (W13).

## The bets

| # | Bet | Odds | Size |
|---|---|---|---|
| **B1** (brief) | The table beats its shuffled null on held-out movers (clears zero and beats all 19 copies, rung 3) | 70% | |
| **B2** (brief) | Size: the table adds beside the baseline on held-out movers (rung 3) | | +2 points (80% −0.5 to +5) |
| **B3** (brief) | The structured rung beats the ridge rung | 40% | +0.5 points (80% −2 to +3) |
| B4 | Rung 2 (shrunk) beats rung 1 (raw) on forecasting each portable measure's own next-season rate, in a clear majority (more than half) of the portable cells | 85% | +6% of squared error (80% +1 to +15) |
| B5 | Rung 2 beats the position-and-role mean alone (a cell's shrunk rate is worth more than no player information) in at least half of the cells | 75% | |
| B6 | Shrinking (rung 2 as the ridge's input) beats the raw rate (rung 1 as the ridge's input) on the target for movers | 55% | +0.5 points (80% −1 to +2) |
| B7 | The re-run sort on the build's training seasons keeps at least 8 of the 10 starting cells (WR depth, screen, deep, YAC and YACOE; TE YAC; RB depth; QB scramble, air; DB and DL assisted road-read) as portable | 65% | |
| B8 | At least one new cell outside the starting table becomes portable in the build's sort and survives the held-out re-check | 40% | |
| B9 | Each portable measure still follows (stayers ≥0.2, movers keep ≥50%, movers' interval above 0) on the held-out seasons: all of them | 20% | |
| B10 | The same, at least three quarters of them | 70% | |
| B11 | The table's gain on held-out movers is larger than on stayers (per row; the table is a mover feature) | 55% | movers +1 point more (80% −1.5 to +3.5) |
| B12 | The gain is carried by one position (WR, RB, TE or QB) for most of its size (more than half) | 60% | |
| B13 | The gain on the earlier seasons (movers 2018-2020) does not reverse (interval not wholly below zero) | 85% | |
| B14 | The table adds to the **crude yardstick's** receiving board beside participation (the deployed use) | 30% | +0.1% of squared error (80% 0 to +0.4) |
| B15 | The 80% intervals on the shrunk rates cover the next season's measured rate in 70-90% of rows | 50% | |
| B16 | The table adds noise to nothing: its range score on the target is no worse than the baseline's (VALIDATION §5) | 80% | |
| B17 | A shipped output is the table as a feature table for roles-archetypes and player-opportunity (not a replacement of their outputs) | 90% | |

## What would count as the table failing

As the brief says: no gain beside the baseline on held-out movers, or a gain carried only by the flagged RB cells. Then the table ships as a descriptive table for roles-archetypes only (B17). I add one rule of my own before the run: **a gain that vanishes when the RB cells are dropped is reported as the RB cells' gain, not the table's.** The RB personnel cells (shotgun, 11 and heavy personnel) stay out of the table (the brief), so the RB cells in play are depth and YAC; the check drops RB.

## Open ideas this build considered, and what it won't run

- **Run here:** none beyond the brief's bets; no open idea outside D10's list is homed in `player-style`.
- **Not re-run (D10's, by the task):** I670, I671, I672, I673, I674, I675, I676, I677, I678. D10 runs them tonight; when it finishes, the build chat sends its results and any that change the table are folded in.
- **I173** (a movers' pull and where the new team adds) is skill-over-expected's idea, homed on team-owned traits; the table holds only portable measures, so it is not run here (reason in RESULTS.md).
- **I591** (job values beside efficiency in next-season targets) is homed in `player-opportunity`'s next round, not here.

## Technical calls made before the run (for the CEO's veto at the merge; they go in decision 0093)

1. **The no-noise target is computed from the player-season sums** (not from the 48-variant crude forecaster's boards): the yardstick's yards, in its units (receiving yards a dropback, scrimmage yards a snap, EPA a dropback), per player-season. The deployed yardstick check (B14) reads the crude board separately.
2. **Shrinkage constants come from the split halves of the training seasons:** within-player noise from odd against even weeks, between-player spread from the season rates, one k per cell, from seasons up to the row's season only.
3. **The portable list is walk-forward:** the cell list a row's season uses is the sort on pairs ending before that season (from 2018 on; the first walk season's list comes from the 2016-2017 pair). The shipped live list is the sort on all pairs.
4. **Data is read through the gateway,** a season at a time, retrospective view. The 2025 vault stays sealed.
