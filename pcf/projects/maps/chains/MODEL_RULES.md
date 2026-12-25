# The first working model: its rules, and the next angle if it fails

2026-12-24, before any training cell is measured. The CEO, with 35% on H342: "start a sonnet session to try to build the first working model ... If the first working session of the sonnet build fails, then try another angle". [`PLAN.md`](PLAN.md) and [`REVIEW1.md`](REVIEW1.md) still hold; this fills in the gaps.

## Angle 1: the grid
**A cell** is one stat, for one position, in one era, answering one question. **The questions:** does it repeat within a season; next season on the same team; next season on a new team; does the new man in the same seat inherit it (the team's or QB's share); does it forecast the next game beyond the position's average.

**The training data is ours:** one piece of code measures every cell the same way, from free data on disk. Aim for at least 150 stats and 2,000 cells. Eras 2006-2015 and 2016-2024, as far as each source reaches. Never 2025 or later. Each cell keeps its sample size and noise.

**The vocabulary:** each stat is spelled in parts (position, what's counted, per what, the source, how many choices sit between the player and the number). The parts are written before any cell is measured.

**The split, by family of stats, fixed before measuring:** 60% train, 20% tune, 20% final. A family is everything built from the same event (targets, yards after catch, sacks and so on). The two eras of one stat always sit on the same side.

**The frozen forecasts:** at least 30 final cells must be ones no list of ours has a number for.

**The models, simplest first:** (1) the question's average by position; (2) the stat's other answers in a ridge; (3) a matrix completion; (4) a small network over the vocabulary, trained from scratch. A bigger one ships only if it beats the smaller one on the tuning part.

**Two ways to forecast, scored apart:**
- **Cold:** nothing is known about the stat but its spelling.
- **Warm (the CEO's example):** the easy answers are known (does it repeat?), and the harder ones are forecast (does it follow him? does it forecast?).

**Rivals.** Cold: the question's average for that position. Warm: a straight line from the stat's next-season repeat. **The error** is squared, weighted by how well each cell is measured. The noise in the cells sets the best possible score, and it's printed.

**It works** if, on the final part, it beats its rival in either way of forecasting with the interval clear of zero (families resampled; 95%, because there are two ways). **It must also lose its edge** when the stats' spellings are shuffled.

**Does more computing help?** The final error with 10%, 30% and 100% of the training cells.

## Angle 2, only if angle 1 fails: the family tree
**2026-12-25: angle 1 passed, and the CEO asked for this one anyway. Its rules are now in [`TREE_RULES.md`](TREE_RULES.md).**

The knowledge graph (`nodes.csv`, `edges.csv`) with Opus's blind difficulty ranks. Rules in PLAN.md's stage 2: tune on the middle dates, open the last 20% once, face the kind's past rate, Claude's odds and 19 fake trees. The bar is a 95% interval, since it's the second try. It has its own final part, so angle 1's failure can't leak into it.

**If both fail, we stop and say so.** No third angle on the same data without the CEO: enough tries would make something look true by luck.

The rows left out are in [`REVIEW2.md`](REVIEW2.md).

## The order
1. The method, the stat list, the spellings and the split: committed.
2. The cells measured. The final part's values go to a sealed file nobody prints.
3. Train and tune. Freeze the final forecasts: committed.
4. **Stop. The strategy chat checks for leaks.**
5. Open the final part once and score it.

**A forecast is never logged as a finding.**
