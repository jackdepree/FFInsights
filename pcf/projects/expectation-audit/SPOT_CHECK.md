# expectation-audit: proposed spot-check

The first pick, why `stabilization` kept nflverse's expected yards after the catch, is decided: the CEO, 2026-12-17, "Keep nflverse's" (decision 0101, call 2). `td-expert`'s exception is decided too: "Keep the swap" (call 8).

**Pick: H260's verdict, "failed"** (closed 2026-12-17; the evidence is still yours to read). It is your hunch, and it turns on choices I made: what "pays" means, the band's edges and one set of expectations.

What to walk through:
1. **The rows:** each expectation's R² beside whether its over-expected number helped the yardstick (`build/r2.csv`, `build/h260.csv`, read in `build/h260_read.txt`), and the three that paid at play level, by season (`build/gains_by_season.csv`): 2020 carries much of them.
2. **The alternative:** "matters" meaning something other than helping a forecast, such as telling a story about a player. Then this test doesn't settle the hunch.
3. **What would change the answer:** richer expectations that move measures across the band's edges, or the dropback measures not holding without 2020 (I881).

Another candidate: the decision to drop live-now (`build/i877.txt`).

## The spot-check's answer, 2026-12-22

The CEO: "H260; the stats that repeat and describe real traits is what I meant." The build tested something else: whether a stat's over-expected number helped a yards forecast. That verdict (failed) stands for that reading. H260 is reopened on the CEO's reading, which hasn't been tested.

**The test (written before any run; home: night batch N27):**
- **Stats:** the 18 already built (`build/r2.csv`), each as its over-expected number per play. No new models.
- **Predictability:** each expectation's R² on a single play, the CEO's "guaranteed before the snap" level. The band is 0.20 to 0.80, as worded. The game-sum R² is a second reading, reported apart.
- **Repeats:** the over-expected number's season-to-season correlation for its owner (runner, passer, receiver or team), with a minimum number of plays set before the run (`pcf.validation.consistency`).
- **A real trait:** for players, the same correlation among those who changed teams, so a team's effect isn't read as the player's.
- **Holds if** in-band stats repeat more on average than out-of-band ones, and the gap beats 90% of random re-labelings of which stats are in the band. For movers the gap must point the same way.
- **A second reading without the band's edges:** does repeating peak at middling R² (a curve over all 18)?
- **Planted check:** a fake player trait of known size added to the in-band stats must be found, and nothing found when none is added.
- **Its weak point:** on single plays only 3 of 18 stats are in the band (pass or run, a run's first down, a run's touchdown), so it can only see a large gap. If the planted check misses a moderate gap, the verdict is "couldn't see it", not "failed".

**Claude's odds, 2026-12-22:** 20% it holds as worded; the gap in repeat about -0.05 (80% -0.25 to +0.15). Pass or run is a team habit and should repeat well, but the two run stats shouldn't, while sacks, pressure and throw depth repeat and sit far below the band. On game sums, 35%.

**The CEO's confidence:** asked 2026-12-22. The first 25% was given before the two readings were told apart. The test doesn't run until it's in. It came the same day: 20%.

**The result, 2026-12-22 (night batch N27): couldn't see it**, closed by the CEO ("Yeah, you can close punch 260, that's fine"). In-band stats repeat at +0.35 against +0.39 for the rest, and the test finds a moderate gap only 40% of the time ([`N27_B.md`](../retro/batches/N27_B.md)).
