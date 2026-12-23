# The pass map's tests: the plan (2026-12-23, written before any run)

**The CEO:** "Start the pass maps tests". Eighteen rows: the CEO's H313 to H323 and Claude's I1117 to I1123. The words, odds, expected sizes, tests and data walls are in [`HUNCHES.md`](../../HUNCHES.md) and [`IDEAS.md`](../../IDEAS.md). This page settles what those rows left open. The map is frozen ([`PASS_MAP.md`](PASS_MAP.md)) and isn't edited.

## Seasons: 2025 stays closed
Several rows say "2022-2025". **That was a mistake: 2025 is the vault, and a batch never opens it.** Charting rows (reads, play action, motion, blitzers, catchable and contested) use **2022-2024**; the rest use what they have through 2024. 2025 and 2026 are on disk, so filter them out when loading. One season fewer makes the mover tests thinner, and "too thin to call" more likely. The odds stand as written.

## What counts
- **Holds:** the claim's direction, 90% interval clear of zero, and beyond all 19 shuffled copies. **Fails:** the interval rules out a size worth caring about, or it points clearly the other way. **Too thin:** neither. State the smallest effect the test could have seen, from the planted check.
- **Two answers for every row:** is it real, and does it pay? "Pays" means it improves a forecast of a later game or season beside our simple forecast. Run it only where the real part holds; otherwise write "not run".
- **Planted check first, on every new test:** find a planted effect, and find nothing when nothing is planted.
- Resample whole games for single-play tests, and quarterbacks, receivers or play callers for "whose is it" tests. Never resample plays.
- Charting codes drift between seasons, so compare shares within a season.
- Fit on earlier seasons, score on later ones. When a season is the first with the charting, it is for fitting only.
- **Named players are read once, after the measure is frozen,** and never used to build it.

## Order and rulings

**1. The two calls**
- **I1117, then H313.** Same model, first the two calls added up, then with their pairs. H313 is judged on what the pairs add beyond the sum. Read what H65 did first and say what is new here; repeating it isn't a test. Coverage labels are filled in after the season, so they can explain a play and can't pay. Show the CEO's three pairings apart: a blitz against a deep throw, soft coverage against a short throw, a run look against outside throws. The first two use the throw that came out, which already answers the defense: say so.
- **I1119** (the pair of calls and the read), on the same table.
- **H321.** Play callers come from the staff table. Count the changes on each side before testing: fewer than 10 on either side is too thin, and say so without a verdict either way.
- **H319.** Two parts apart: is he more open, and does the openness carry the gain?

**2. Whose pressure is it?**
- **H320.** His time to throw comes from his other throws only. Pressure and sacks apart. "Heavily" means it explains at least a quarter of the differences between quarterback-seasons that our other inputs leave.
- **H317, H322, I1122** share one table. H317 is only the case where rushers don't outnumber blockers (five or fewer); H322 is six or more. Time is missing on about 98% of sacks, so report how many plays each test truly rests on.
- **H323.** Three parts apart: the price of a throwaway against holding on; whether how long holds end is the quarterback's own; whether held-ball interceptions say anything about the receivers.
- **I1120, I1121.**

**3. Passer and receiver**
- **H318 and I1123** together, one test on both sides of the first-down line. Hold his accuracy.
- **H316,** both parts. Good pairs are kept together, which looks like trust: compare new and old pairs of the **same** receiver or passer where there are enough.
- **H314.** The charting has no "third read". Checkdowns and scramble drills stand in, and they differ in other ways too, so the most this can earn is "held in part".

**4. Slumps**
- **I1118, then H315.** Choose good offenses by the season **without** the slump games. Bad stretches picked for being bad bounce back by themselves, so every share is read against same-length stretches drawn at random. Scheme fit goes last, fit on other seasons.

## Done looks like
- `RESULTS.md` in this folder: one table (row, the claim in plain words, the CEO's and Claude's odds, the number with its interval in football units, real?, pays?), then a short part per group, the planted checks, the case against, and what a version 2 of the map should change.
- Scripts and their printed output in `maps/pass/tests/`. Run each group's scripts so another person can repeat them.
- Hunch verdicts are **proposals**; only the CEO closes them. Don't edit `HUNCHES.md`, `IDEAS.md`, `FINDINGS.md`, the registry or the map: the strategy chat does that after its review.
- If time runs short, finish in order and list what wasn't reached.
