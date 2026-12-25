# The discovery chain, stage 1: review

2026-12-24, the strategy chat. The tables are on `claude/discovery-chain-7ea266` (7598428a), not merged. **They're good enough to use.** No outcome was compared by any trait.

## Checked with separate code
- 40 random rows traced to the saved version they came from: all 40 found, words match, none had a verdict yet.
- No pre-test words are dated after their verdict (819 settled rows). No usable link has a parent, or a parent's verdict, later than the child's verdict (588 links).
- The ranking file: 905 rows, no verdict of its own found in a word search. Every repeat value in the grid sits between -1 and 1.
- Not checked: the session's own difficulty marks and verdict classes, beyond its 60-row hand check (1 error in the last draw, judged by itself).

## What we learned about the plan
1. **The tree is thin.** Only 333 of 819 settled ideas and hunches name an earlier result they grew from in their pre-test words. Two thirds of all links were written with the result, so they can't be used.
2. **The findings can only be parents.** All 594 were logged with their verdict.
3. **The logs don't say how much computing anything took** (97 of 1,585 rows).
4. **The logged grid is patchy:** 706 repeat numbers, 222 on movers and 140 on forecasts, over 959 stat names that don't match across lists.

## Changes to the plan (before any outcome is seen)
- **The grid's training cells are measured fresh by one piece of code,** the same way for every stat. The logged grid only tells us which stats to include and checks the new numbers. This was already the preferred route; it's now the only one.
- **Computing is measured by us:** for the tree, the kind of method (a count, a regression, a learned model, a simulation) and Opus's rank; for the grid, how many cells the model trained on.
- **The tree's verdict is read on all settled rows in the last 20% of dates (about 164), and again on those with a usable parent.** Only the second can say whether family history helps.
- **The ranker gets a folder holding only `rank_input.csv`** (local branch `rank-packet`).

Claude's odds stay as written.
