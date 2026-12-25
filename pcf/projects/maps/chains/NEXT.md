# Where the discovery chain could go next

2026-12-25. The CEO: "How can we expand or shift our process for the chain examination of findings?" **The CEO picked option 1 the same day** ("Please start the link grid"): the rules are in [`LINK_RULES.md`](LINK_RULES.md). **It ran and failed the same day:** [`REVIEW7.md`](REVIEW7.md). The rest wait.

## What the first two models taught us
- **The grid worked and the tree didn't.** The grid learned from about 2,000 numbers that one program measured one way. The tree learned from our verdicts: under 1,000 rows, with different tests, bars and wordings behind each "held".
- **The grid only knows a stat on its own.** Does it repeat, follow him, forecast yards? It has no links *between* stats, so it can't say "given A, look at B". That was the CEO's question.
- **Difficulty was judged by reading words,** not measured.

**The shift: stop learning from our verdicts and learn from links we measure ourselves.**

## The options
| | What it does | Good | Bad |
|---|---|---|---|
| **1. The link grid** (I1219) | For every pair of stats: does A this season forecast B next season, beyond B's own past? Learn from the links we've measured and forecast the ones we haven't | Thousands of rows, all measured alike. It's the CEO's "given those three, what's next?" | Many links are near zero. Thousands of tries make lucky ones, so a link counts only if it shows up in other seasons too |
| **2. The computing ladder** (I1220) | Build each stat at rising levels: count, rate, share, over expected, a learned model. Learn from the cheap levels which stats are worth the expensive one | The CEO's "as we increase computation, what will we figure out?", with the computing measured, not judged | Slower. Our past work says the gains are often small |
| **3. The surprise list** (I1221) | Where the model is most wrong, ask why. The biggest misses go to the CEO as football questions | Turns the model into something that finds ideas. Cheap | A big miss is often just noise, so it has to repeat in other seasons |
| **4. What changes it** | A grid of causes: new QB, new coach, a teammate out | Closest to "we understand it when we know what changes something" | Few clean cases. Best after 1 |
| **5. More on the family tree** | Better text reading, a bigger model | | Same few rows. **Tempting but bad** |

## Recommended: 1, then 3, then 2
1. **Measure the links** on 2016-2024, with the older seasons kept apart. Split by family of stats at *both* ends, so a near-copy is never in training.
2. **Freeze forecasts** for the links left out, and measure them once. **Rivals:** no link at all; the average link for that position; a straight-line rule on the easy answers; the same model shuffled.
3. **The surprises:** the 20 biggest misses, checked again in seasons the model never saw, beside 20 picked at random. The ones that repeat go to the CEO.
4. **The ladder** on the links that proved real.
5. **Chains come last:** A to B to C, only through links that held twice, and only as a forecast to be tested. Correlations don't multiply (`../CHAINS.md`).

**The CEO's place in it:** before the sealed links are opened, they pick a few from football sense, scored beside the model's. H348 is already one: tackles this season, sacks next season.

**A link isn't a cause.** "Tackles forecast sacks" doesn't say one makes the other. Option 4 is where cause comes in.

**No new data is needed.** The third-angle rule ([`MODEL_RULES.md`](MODEL_RULES.md)) means this starts only on the CEO's yes.
