# Running lab, version 2.5: results (2026-12-30): **stopped at the planted check. Building ends; the lab stays at 2.2**

Rules and odds: [`RULES_V2_5.md`](RULES_V2_5.md). Output [`search25.txt`](search25.txt), [`plant25.txt`](plant25.txt).
Nothing passed, so no 2.5: no A or B re-run, no page. `SIX_WIDTH` and `MISS_P` stay at 0, every play as in 2.2.

## The planted check failed
The hidden setting (11) placed **80th of 300** in the screen, so it was not among the 20 re-run; it needed to finish in
the best five. By the rules the search stopped there: **the real targets were never re-run or confirmed.**

Why: at 400 plays a box the screen's luck is as large as the differences between settings, and very different settings
give much the same eight numbers (the 20 closest span most of each range). The screen was too small for the check I
wrote. I did not loosen it.

## What the screen shows anyway (not the confirmed test)
No plays beyond the screen's, 400 a box, against the real bars:

- **No setting of 300 meets the bars, or misses only one or two.** The fewest missed is three.
- **No setting reaches the 5+ bar in box 7 or box 8:** highest 27% (needs 28) and 19% (needs 23).
- **No setting meets both box-6 bars** (5+ and stuffed) at once.

So a bigger screen would be very unlikely to change the answer. With the miss chance held to 40%, the width and the miss
chance together do not get the boxes right.

## Two code notes
The first run crashed after its screen on a log line of mine (a doubled escape) and was rerun with the same seeds and
rules (`8b3a36ae`). Nothing had been judged.

## Bets
| Bet | Odds | Result |
|---|---|---|
| Planted setting in the best five | 85% | **No** |
| Some setting meets all bars twice | 15% | No (not confirmed; none in the screen) |
| Some setting meets the box-6 5+ and stuffed bars | 80% | **No** (screen) |
| The best setting misses a 5+ bar in box 7 or 8 | 70% | Yes (screen: all do) |
