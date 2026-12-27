# The credit debate: question and rules (2026-12-26, written before either side started)

## The question
**When a play ends, how should VOE and WAR split the credit among the players on it, and which causal method fits which credit question, using free data?**

Two parts carry the argument:
1. **Assigning credit.** What each player on a play should get, and how to know a split is right when nobody can see the true one.
2. **Assigning causal methods.** Which method answers which credit question, what it must assume, and where it breaks.

## The CEO's position, word for word (2026-12-26)
> "The sessions should argue most about how to assign credit and how to assign causal methods. I am skeptic that there is no way to parse through the noise of each play to appropriately assign credit. I am a skeptic that we can not use complex methods to discover complex interactions and conditions for each play or player."

Read here as: the CEO doubts the claim that it can't be done. They think credit can be pulled out of a play's noise, and that complex methods can find interactions and conditions. The limits side must answer this directly, with evidence. The best-case side must say what would show it, not only agree. The CEO's notes on what WAR misses: [`war/WHAT_WAR_MISSES.md`](../../war/WHAT_WAR_MISSES.md).

## The two sides
| | Best case | Limits |
|---|---|---|
| Evidence in round 1 | `held.md`, `unseen.md` | `failed.md`, `unseen.md` |
| Argues | The strongest version of what could work | What constrains it, and what would have to be true to get past that |

Both may read this file, the CEO's notes, `pcf/CLAUDE.md`, `projects/voe/BRIEF.md`, `projects/war/BRIEF.md` and the VOE and WAR code. **In round 1, neither opens the other's pack, FINDINGS, HUNCHES, IDEAS, retro files or any results or exploration file.** If one is opened by accident, say so in the case.

The packs are split by code (`packs.py`) from each row's written verdict, so a few rows may sit on the wrong side. "We couldn't see it" isn't "it's false".

## The rounds
1. **Opening case** (`case_best.md`, `case_limits.md`), at most 1,200 words, written without seeing the other's.
2. **Swap and rebuttal** (`rebuttal_best.md`, `rebuttal_limits.md`), at most 900 words. Each gets the other's case and pack, attacks the weakest points, and lists what it now concedes.
3. **Proposals.** The best-case side writes `proposals.md`: at most five, ranked. The limits side then writes `verdicts.md`: accept, change or reject each, with reasons.

Each proposal gives: the football reason; the credit question; the causal method and its key assumption; the free data and seasons; the smallest effect we could see 60% of the time, or how to find that out; what result would prove it wrong; what in VOE or WAR changes if it works; and the side's own odds that it works, as a percentage. The limits side gives its odds on the same proposals, so the tests can score both.

## Rules
- **No tests.** Reading files and code, and counting rows or missing values, is fine. Scoring an idea against outcomes isn't.
- Cite the row (F, H or I number) behind each claim about our record. A claim from outside needs a source; a web search on methods is fine, with nothing about this project or its people in it. No downloads.
- Free data only. Player tracking (Big Data Bowl) and PFF are for experiments, never for production or live use.
- Concede when beaten. Neither side is scored on winning the argument; both are scored on their odds.
- Opus checks every proposal against the full record. The CEO's football sense breaks ties. The tests decide who was right.
