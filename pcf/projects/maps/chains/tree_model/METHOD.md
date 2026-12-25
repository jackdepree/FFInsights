# The family tree test: method

Written 2026-12-25, before anything was fitted. [`../TREE_RULES.md`](../TREE_RULES.md) holds; this fills the gaps. Where a rule could be read two ways, the more cautious reading is taken and listed under "Judgment calls".

## Rows and outcomes
- Hunches and ideas with pre-test words. Settled rows are split by verdict date: train to 12-09, tune 12-10 to 12-15, final 12-17 to 12-24 (no row has 12-16). Rows with no verdict date are "open".
- Out of training, tuning and scoring: the 26 `number_added_later` rows and the 6 `duplicate_text` rows. The 6 duplicates also count for nothing in any record. The 26 still count as past rows (their verdict is a fact) and get an open forecast if open, marked not fresh.
- Main outcome: held 1, failed 0. Unclear has no main outcome and is in no record. Untested and unknown are dropped.
- Final outcomes are copied to `sealed/final_outcomes.csv` (with its SHA256) by `seal.py`. `nodes.csv` itself still holds them, so every other script gets outcomes only through `common.py`, which blanks the final rows. `score.py` alone reads the sealed file.

## What a row may know
- T = the author time of the row's `pre_commit`, from git. A verdict counts only if it was written strictly before T.
- **The verdict as it read at T.** `nodes.csv` gives each row's latest verdict class, which can have been revised after T. `seal.py` rebuilds every saved version of each verdict from the lists' git history (with `build_nodes.py`'s own reader, printing nothing) into `sealed/verdict_history.csv`; a row sees the latest version written before T.
- Links: `edges.csv` status `usable` only, and the parent must have appeared before T. A parent without a verdict at T still counts as a link, with no record.
- Siblings: other hunches and ideas that share at least one such parent.

## Inputs
| Block | Inputs |
|---|---|
| Base | kind, first date, subject, grain (standing in for "level"), the first-look flag |
| Family | links to hunch/idea parents and to findings, any parent, steps, parents' held and failed, finding parents' held and failed (their own input), siblings' held and failed, the parents' and siblings' held share against the kind's past rate |
| Difficulty | obvious, builds_on, computing |

Left out because they come from the latest version or the result: `level` (blank on every hunch and idea anyway), `project`, `steps` (rebuilt here under the T rule), the compute columns, `verdict_words`, `latest_text`, `real`, `pays`, `partial`, `origin`, `source`. `subject` and `grain` are made from the pre-test claim words (`build_nodes.py`). `n_inputs` and `method` are pre-test too but aren't in the rules' list, so they aren't used.

## The models
0. **The rival:** the kind's held share among past rows, shrunk toward the overall share (strength 2, 5, 10, 20 or 50, picked on tune).
1. Rival plus records: (parents' held + ws·siblings' + wf·finding parents' + k·rival) / (the same counts + k). Difficulty enters as a ridge shift on its log-odds, fitted on train (no intercept).
2. L2 logistic on the three blocks.
3. Model 2 plus the nearest past rows by wording: TF-IDF on the blind ranking's cleaned claim words (vocabulary from train rows), the similarity-weighted held share of the k nearest past rows and the closest similarity.
4. A one-step message-passing network (torch, CPU): the row's own inputs, plus the mean of a small message from each parent, sibling and finding parent (that row's inputs and its verdict as known at T). Three seeds averaged.

- Settings are picked by tune error. Weights are fitted on train only and then fixed; only the records keep updating by date.
- **The full model** is picked among 1 to 4 with both blocks in: a bigger one replaces the current one only if it is better on tune with the 95% interval (verdict dates resampled) clear of zero. Model 0 has nowhere to put either block, so it is the rival and not a candidate.
- **The four versions:** neither, family only, difficulty only, both. Each is refitted without the block it lacks. In model 1, "neither" is the rival itself. In model 4, "no family" means no messages at all.
- **Fifth version:** the full model with Claude's log-odds added as an input, fitted on train rows that have them (in model 1, a fitted weight on them).

## The checks
- **19 fake trees:** every usable link's parent is swapped for a random row of the parent's kind whose first date is within 2 days of the real parent's (wider only if none), that appeared before the child's T. The whole pipeline is rerun.
- **19 fake difficulty:** the three scores move together between rows of the same kind and first date. Whole pipeline rerun.
- **Planted effects:** outcomes are redrawn for every row in order of T. The chance is the kind's train rate, plus or minus half the effect. Family: up if the known parents and siblings (hunches and ideas, redrawn outcomes) held more often than that rate, down if less, unmoved with none known. Difficulty: down if the mean of the three scores is above the median, else up. Sizes 0, 10, 20 and 40 points from the bad group to the good; 50 draws each.
  - "Moves the chance by 20 points" is read as a 20-point gap (±10), the harder to find. The other reading (±20) is the 40 row.
  - Which rows are scorable is drawn at random at the train-and-tune share, so the final rows' real classes aren't used.
- **Found** means what the verdict needs: "both" beats the version without the block on the drawn final rows, both intervals clear, and beats all 19 fakes (run only when the intervals clear, stopping at the first fake that does as well).

## Scoring (`score.py`, not run here)
- Squared error of the chance; totals only. 95% intervals resampling verdict dates, and resampling date-by-project groups. `project` is only used to group rows here; where it is blank (most ideas) the commit that wrote the verdict stands in. Dates won are counted.
- Readings: main; unclear as a half; `real`; without the 55 first-look rows (the same forecasts, rows dropped); only rows with a usable parent.
- **Family with a usable parent can't be judged with fewer than 30 such scorable final rows.**
- A miss on a question is "unclear" if its 20-point effect (the ±10 reading) was found under 60% of the time.

## Judgment calls
1. Verdicts are read as they stood at T, not from `nodes.csv`'s latest class (stricter than the rules).
2. `steps` sits in the family block, so "difficulty only" holds nothing from the tree.
3. "Level" is `grain`.
4. Date is `first_date`, not `pre_date`: `pre_date` is the last save before the verdict, so it hints at when the verdict came.
5. Weights fitted on train only, not refitted on train plus tune.
6. Models 0 to 1: see "The full model".
7. The other two outcome readings change only the scoring, not the fitting or the records.
8. The planted-effect reading (above), and "nearly the same date" as 2 days.
9. Known and not fixed: the pre-test words can have been edited after a result was known but before it was written in the list; the difficulty scores were made with the project's memory index loaded (REVIEW2); about a tenth of parent ids were renumbered at some point (`parent_renumbered`) and could point to the wrong row.
