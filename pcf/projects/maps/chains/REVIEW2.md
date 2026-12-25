# The discovery chain: the blind ranking, reviewed

2026-12-25, the strategy chat. Opus scored all 905 hunches and ideas on how obvious each was, how much it built on, and how much computing it needed (branch `claude/chain-rank-0fe667`, 6e5633e3, merged 2026-12-25 into [`rank/`](rank/)). The scores feed only the second angle.

## The 55 rows it said gave away their result
Compared with their verdicts, the parts read (about the first 330 characters) quote **the first look that led to the idea**, written before its real test. Many were later killed despite a promising first number. They aren't leaks of the test, but such an idea isn't a fresh guess either.

## A real gap, missed in REVIEW1
REVIEW1 searched for result words and looked at the last version before the verdict. It didn't compare that with the row's *first* version. Doing so: **26 rows gained a number after they were first written** (19 of them settled). Some may be a result arriving before its verdict was written down. This includes H328, H331 and H339, whose run-exam numbers the ranker saw. I didn't sort the 26 one by one.

Six pairs of ideas carry the same text under two ids.

## Rules for the second angle (its outcomes haven't been compared by any trait)
`rank_flags.csv` lists every row below.
1. The 26 rows are left out of training and scoring, and so is the later one of each of the 6 pairs.
2. The 55 rows stay in, with a yes/no input for "quotes a first look". The result is also reported without them.
3. H328, H331 and H339 can't count as fresh forecasts.

## Limits of the scores
- The second pass agreed almost perfectly (0.97 to 0.99), but Opus still had its first scores in view, so that says little.
- `computing` is bunched (spread of 12.5 points on 100), so small gaps mean nothing.
- The session had the project's memory index loaded, with a few general lines on how past claims did. It isn't fully blind to that.
- To set these rules I read the verdicts of the 55 flagged rows.
