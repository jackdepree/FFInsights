# The link grid: its rules (I1219)

2026-12-25, before any link is measured. The CEO: "Please start the link grid, then start the tests of these hunches too." The why is in [`NEXT.md`](NEXT.md). A change after the method is committed is written here with its date and reason.

## A link
An ordered pair of stats (A, B) for one position. **Its value: the partial correlation of A this season with B next season, with B this season held fixed.** Both are centred on position and season. So a link says "A tells you something about next year's B that B itself doesn't".
- **Stats:** the 222 in `grid_model/stats.csv`, with their definitions, floors and positions, on whole-season rates. Reuse `tables.py` and `measure.py` where they fit. Positions: QB, RB, WR, TE, OL, DL, LB, DB. Teams are left out.
- **Who:** the same player in back-to-back seasons, movers and stayers together, with A and B at their floors in the first season and B at its floor in the second. 60+ pairs of seasons, else the link isn't measured.
- **Seasons:** main era 2016-2024. Check era 2006-2015, for stats whose source reaches that far, measured the same way and **sealed for all links** until the surprise list. Never 2025.
- **Noise:** a standard error from 200 draws of whole players. Weight `1 / (se^2 + 0.05^2)`.

**Left out of every score:** pairs in the same family; and pairs where one stat's events are part of the other's (tackles and sacks, target share and catches a pass play), marked by rule from the definitions before measuring. They're counted and shown apart.

**The CEO's three links are kept apart too:** a rusher's other tackles to sacks and tackles for loss (H348), target share to receptions per pass play (H349), QB hit rate to sack rate (H350). They and their near-copies never enter training or tuning. The model freezes a forecast for each. Another session measures them: **don't open its branch or results.**

## The split
A new one, by family, 50% train, 20% tune, 30% final by family count, balanced on *planned* links and never on values. The old grid's split doesn't carry over: these are new values.
- **Final links: both ends in final families.** Tune links: both ends in tune families, or one in tune and one in train. Train: both ends in train.
- **Half-new links** (one end final, the other not) are sealed as well, and scored apart as a second reading.
- Sealed values go to a file by the one measuring program. Only row counts are printed.

## What the model may know about a sealed link
The spelling of A and B; how well each repeats (within a season, and next season); how A and B go together in the same season; the sample size. **Never** any correlation of A with a later B.

## The rivals
1. **No link:** zero. (Multiplying the same-season correlation by B's repeat, the plain rule in `NEXT.md`, comes to exactly this once B's own past is held fixed. So that rule is replaced by this one.)
2. **The average link** for that position.
3. **The smart simple rule,** the one to beat: a straight-line fit on the two repeats, the same-season correlation and its products with them, fit on training links. The first grid was nearly tied by a rule like this, so it's a rival from the start.

## The models, simplest first
Ridge on the simple rule's inputs plus both spellings; a low-rank match of A's parts with B's parts; boosted trees; a small network trained from scratch. A bigger one replaces a smaller one only if its gain on tune is clear of zero. **Only the chosen one counts.** The others are frozen for a reading.

## It works if
On the final links, the chosen model's weighted squared error beats **all three rivals**, each with the 95% interval clear of zero. Resample families at **both ends** (a pair's weight is the product of its two families' draws). It must also beat all 19 copies trained with the spellings shuffled among stats.

Also shown: the best possible score given the noise; results by position; half-new links; and the final error with 10%, 30% and 100% of the training links (five random draws each), for the CEO's question about computing.

**Is a link real?** Main era, 10% false discovery rate across all open links. Report how many open links are real and the 20 largest, in plain words. Repeating in the check era waits for the surprise list.

## Checks before any real link
- **Planted:** fake stats on the real players and sample sizes, with links of 0, 0.05, 0.10 and 0.20 beyond B's past, and with A and B sharing a season's luck. The measured value must land on the planted one; if a known bias remains (a noisy B this season leaves room for A), measure it and say so.
- **Shuffled:** A swapped among players of the same position and season gives links near zero.
- **Leaks:** no column built from a sealed link reaches a model. A test in `pcf/tests/` checks it.

## The order
1. `METHOD.md`, stat list, overlap marks, split and code: committed. Counts only.
2. Checks run: committed.
3. Links measured, sealed ones to their file.
4. Train and tune. Freeze forecasts for the final links, half-new links and the CEO's three, with every rival and the 19 copies: committed.
5. **Stop. The strategy chat checks for leaks.**
6. Open the final links once and score.
7. **The surprise list (I1221), on its own go-ahead.** The 20 biggest misses measured in noise units, beside 20 random links, checked in the sealed check era.

## What it can't say
**A link isn't a cause.** Players with two seasons are the ones who kept their jobs. It fills in links between stats we wrote down; it can't invent a stat. A forecast is never logged as a finding.
