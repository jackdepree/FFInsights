# The family tree test: forecasts frozen, not scored

2026-12-25. Rules: [`../TREE_RULES.md`](../TREE_RULES.md). Method and judgment calls: [`METHOD.md`](METHOD.md). **The final part has not been scored.** `score.py` has never been run, not even on made-up data (it was only parsed).

## Read this before scoring
1. **Family can't really be tested here.** A planted 20-point family effect was found 2% of the time (40 points: 12%). A miss on family will be "unclear".
2. **Difficulty is nearly as weak, and one reading of the rules decides what a miss means.** "Moves the chance by 20 points" could be a 20-point gap between easy and hard rows (±10), or ±20 each way. The first was fixed in METHOD.md before any run: found 12%, so a miss is **unclear**. The second: found 62%, just over the 60% line, so a miss would be **failed**. Please settle this before scoring.
3. **The full model is the simple one**, so "family" here means the parents' and siblings' held record only. Steps, finding parents (tuned weight 0) and the other family inputs are not in it.

## Tuning (173 rows, 12-10 to 12-15; error is squared error of the chance, lower is better)
| Model | Error |
|---|---|
| 0. The kind's past rate (rival) | 0.2134 |
| **1. Rival plus records (picked)** | 0.2121 |
| 2. Logistic | 0.2144 |
| 3. Logistic plus nearest rows | 0.2130 |
| 4. Graph network | 0.2246 |

No rung beat model 1 with its interval clear. Model 1 against the rival: +0.0012 (-0.0056 to +0.0044), so no difference.

| Version of model 1 | All tune rows | Rows with a parent (60) |
|---|---|---|
| neither (the rival) | 0.2134 | 0.1782 |
| difficulty only | 0.2136 | 0.1787 |
| family only | 0.2123 | 0.1750 |
| both | 0.2121 | 0.1754 |

On the 162 tune rows with Claude's odds: **Claude 0.1836**, full plus Claude 0.1845, full model 0.2065, rival 0.2084.

Train held rate 36% (385 rows), tune 30%. Several settings landed on the edge of their grid (rival strength 50, the logistic's smallest C, the difficulty ridge's smallest penalty). The grids were not widened.

## The checks
**Fakes, on the tuning part** (the final comparison is in `score.py`): the real tree beat 12 of 19 fake trees, and the real difficulty scores beat 11 of 19 shuffles. That is what no signal looks like.

**Planted effects**, 50 draws each, whole pipeline. "Found" = both intervals clear and all 19 fakes beaten.

| Planted | Gap between good and bad | Found | Intervals clear only | Mean gain |
|---|---|---|---|---|
| nothing | 0 | 0% | 2% | -0.0007 |
| family | 10 points | 0% | 2% | -0.0010 |
| family | 20 points | 2% | 6% | +0.0013 |
| family | 40 points | 12% | 12% | +0.0055 |
| difficulty | 10 points | 0% | 4% | 0.0000 |
| difficulty | 20 points | 12% | 14% | +0.0034 |
| difficulty | 40 points | 62% | 62% | +0.0194 |

**What the final part can detect:** difficulty only if it is about a 40-point gap (±20). Family not even then. "The tree works" (full model against the past rate) was clear in 54% of draws at a 40-point difficulty gap, and 12% at a 40-point family gap.

**Why family is so weak:** the tree is thin. About 3 in 10 final rows (48 of 158) have any parent or sibling verdict written before their words, and the typical one has one or two.

## What is frozen
- `forecasts_final.csv`: 155 rows; neither, family, diff, both, rival, Claude, full plus Claude, 19 fake trees, 19 shuffles.
- `forecasts_open.csv`: 86 open rows, 8 marked not fresh. H342 was closed after `nodes.csv` was built (the last commit message says so), so its open forecast isn't fresh either.
- `frozen.json` holds their SHA256; `score.py` refuses if they changed.

| Final rows | Count |
|---|---|
| frozen (some are unclear or untested and will drop at scoring) | 155 |
| with a usable parent | 73 |
| with Claude's odds | 148 |
| quoting a first look | 3 |

The final part has six verdict dates with rows, not seven. The full model's forecasts differ little from the rival's (0.024 on average) and a lot from Claude's (0.17).

## Leak checks
`python test_leak.py` passes. It checks that every record a row sees was written before the git time of its pre-test words; that changing any later verdict changes nothing a row sees; that links are `usable` and parents came first; that fake and planted worlds keep the same clock; that the gate blanks every final outcome; and that sealed files are unchanged.

Stricter than asked: `nodes.csv` gives the latest verdict class, so `seal.py` rebuilt each verdict as it read at each date from the lists' git history (all 1,499 first-verdict times match `nodes.csv`).

I didn't open the five forbidden lists and saw no final row's verdict. My own scripts read the lists' history and print no outcome. `seal.py` is the only one that wrote final outcomes, to `sealed/`. `nodes.csv` still holds them.

## Judgment calls
1. Verdicts read as they stood at the row's time (above).
2. Model 0 is the rival only, not a candidate for the full model: it has nowhere to put either block.
3. Model 1 takes difficulty as a fitted shift on its log-odds.
4. `steps` is in the family block, so "difficulty only" holds nothing from the tree.
5. "Level" is `grain` (`level` is blank on every hunch and idea). `project`, compute columns, `n_inputs` and `method` are not inputs.
6. Date is `first_date`, not `pre_date`.
7. Weights fitted on train only, not refitted on train plus tune.
8. The planted effect is a gap (point 2 above); which final rows are scorable was drawn at random.
9. "Nearly the same date" for fake parents is within 2 days.
10. Family on rows with a parent needs 30 scorable rows.
11. Grouping by project: blank for most ideas, so the commit that wrote the verdict stands in.

## Still unsure
- Words may have been edited after a result was known but before it was written down. Git can't show that.
- The difficulty scores were made with the project's memory index loaded (REVIEW2).
- Some parent ids were renumbered and may point at the wrong row.
- The interval test clears on very small gains now and then (2% with nothing planted); the fake trees are what stop those.
