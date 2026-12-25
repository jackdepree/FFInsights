# The 15 new ideas, reviewed

2026-12-25, the strategy chat. The tests are on `claude/voe-new-ideas-0c8ae6` (3058616a, not merged). My separate rebuild: [`ideas_rebuild.py`](ideas_rebuild.py).

## In short
- **Two of 15 held:** pressures (I1222), and a front defender's pass rush speaking for his run defense (I1225). **Neither improved a team forecast.**
- **Checking them turned up a mistake in VOE itself.** Its run-defense value counts sacks.

## The mistake
The play-by-play names a "tackle for loss" on most sacks. VOE's run defense counted every one, but divided by run plays only. So **51% of the credit comes from pass plays, and 40% from sacks** (2010-2024). A sack counted twice: as pass rush, and as run defense.

It showed up because I1225's link (+0.43) was far too big to believe.

| | As published | Runs only |
|---|---|---|
| Run defense repeats next season | 0.55 | **0.27** |
| ... for players who moved (119) | 0.43 | 0.23 |
| Goes with pass rush, same season | 0.70 | 0.25 |
| VOE's defense test, 2019-2024 | +6.14% (+2.27 to +10.19) | **+4.56% (+1.15 to +7.96)** |
| ... 2017-2018 | +3.91% (-6.55 to +11.97) | +3.46% (-4.67 to +10.16) |
| Run defense's own part, over pass rush alone | +2.25 (-0.61 to +5.11) | +0.67 (-1.94 to +2.88) |
| WAR's weekly gain beyond VOE | +0.069 | +0.069 |

- **VOE's defense still works.** Nearly all of it is pass rush.
- **"Run defense follows the player" was mostly sacks following him.**
- Offense is unaffected. Pass rush is unaffected.
- **Nothing published was changed.** Fixing it is a new version (I1237), the CEO's call. The fix alone makes the test a little worse (-1.58, -3.52 to +0.08): probably because sacks counted twice gave pass rush extra weight (not tested).
- H348's test had already taken sacks out of tackles for loss. H346's tackles for loss include sacks. The link grid's do too.

## The ideas
Links beyond the published value; 90% ranges.

| Idea | As published | Run credit fixed | Verdict |
|---|---|---|---|
| I1222 pressures | +0.31 (+0.23 to +0.38) | same | **Held**, partly known; doesn't pay |
| I1225 pass rush to run defense | +0.43 (+0.30 to +0.54) | **+0.27 (+0.15 to +0.37)** | **Held**, smaller; doesn't pay |
| I1224 run stops | -0.06 (-0.11 to +0.01) | +0.12 (+0.05 to +0.19); defensive backs +0.37 | Failed as written; the fixed reading came after, so it's in I1237 |
| I1223 missed tackles | +0.09 (+0.01 to +0.15) | +0.08 (0.00 to +0.16) | Failed, the wrong way |
| I1226 special teams | -0.04 (-0.07 to 0.00) | -0.02 | Failed |
| I1228 first downs | +0.09 (+0.02 to +0.15) | same | Failed the false discovery step |
| I1227, I1229 to I1236 | -0.06 to +0.05 | same | Failed |

QB and running-back ideas could only have shown a link of about 0.16 to 0.20 or more. "Failed" there means "not seen".

The team tests of I1222 and I1225 were run on the published value and weren't repeated on the fixed one.

## Was the chain's ranking any good?
**It put the two that held first and second.** But so did a good guess: Claude had them first and tied for fourth. Agreement with the results was 0.40 for the rule and 0.20 for Claude; with the run credit fixed, 0.56 and 0.50. **Too close to call on 15 ideas.** The rule's inputs for run defense also carried the mistake. It was badly wrong on QBs (+0.24 forecast, +0.01 measured).

## Checked
- 14 of the 15 links rebuilt in separate code: same sizes to 0.001, same counts. I1236 (linemen) wasn't rebuilt.
- The published run-defense values rebuild exactly from the plays, sacks included. That is how the mistake is proven.
- Two ingredients rebuilt from the plays match. The rest came from the session's table.
- VOE's +6.14% and WAR's +0.069 came back before anything was changed.
