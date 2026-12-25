# The family tree: reviewed before scoring

2026-12-25, the strategy chat. The frozen forecasts are on `claude/chain-tree-c0c30e` (c77bb9a1, not merged). **Cleared to score once.** No final outcome was compared with anything.

## Checked with separate code
- I rebuilt four of the frozen forecasts from the tables and git's commit times: the kind's past rate, family only, difficulty only, and both. All 155 final rows and 86 open rows match to five decimals.
- The sealed forecasts' hashes match. None of the 32 left-out rows is in the final part. Claude's odds match the lists.
- No row's words were saved in the same commit as its verdict, or later.
- I read the sealing, tuning, fake-tree and scoring code. The fakes go through the whole pipeline, as they should.
- Not checked: whether words were edited after a result was known but before it was written down. Git can't show it.

## What a miss will mean, settled now
"Moves the chance by 20 points" is read as a 20-point gap between easy and hard ideas. The session wrote that down before running the check, so it stands.

| Planted 20-point gap | Found |
|---|---|
| Family | 2% |
| Difficulty | 12% |

**A miss on either question is "unclear", not "failed".** Only 42 of the 155 final rows have any settled parent or sibling to learn from. This test can only surprise us with a yes.

## Extra readings, fixed now (they don't change a verdict)
1. Difficulty only against the kind's past rate, on the final rows.
2. The share that held among the easy, middle and hard thirds of each score, over all settled rows, inside hunches and ideas apart. This describes our past; it's not a test.
