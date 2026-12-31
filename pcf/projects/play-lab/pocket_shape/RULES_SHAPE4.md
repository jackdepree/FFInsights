# Version 1.3d (written 2026-12-30, before any 1.3d run)

From the CEO's [review of the 1.3c page](REVIEW_1.3c.md) and their answers. **Seen when written:** everything up to that review. **Not seen:** any 1.3d number.

## Supplied by the CEO, not measured in our data (pasted reference text)
- An edge rusher is effectively out of the play **4 to 5+ yards behind the quarterback**; he gets back only if the quarterback retreats deeper.
- Quarterbacks leave the pocket on about 15 to 25% of dropbacks, and on about two thirds to three quarters of those **keep looking to throw**. Runs need an open lane downfield. Passers and runners differ. **Not built:** tucking and running, and passer types.

## The changes (switches in `sim6.py`, numbers in `shape4.py`; the rest is 1.3c)
| Rule | What it is | Whose |
|---|---|---|
| **Turning tackle** (`turn`) | A held outside man who is carried to 2.25 yd behind the quarterback turns back; his blocker has to turn around and **loses him**. So no bull rush from behind | CEO's expectation; the depth is ours |
| **Out of the play** (`out`) | A rusher 4 yd or more behind the quarterback stops coming. He is back in only if the quarterback gets to within 2 yd of his depth | CEO's |
| **Crowding** (`escape`) | A man of either side within 1.5 yd, level with or ahead of him, moves the quarterback up to 1.5 yd sideways away. Linemen count | CEO's observation; numbers ours |
| **Leaving the pocket** (`escape`) | After 2 s, with two or more men within 2.5 yd and no live rusher within 5 yd on one side, he runs out to that side (7 yd from the middle, 4 yd/s) with his eyes downfield | CEO's observation; numbers ours |
| **Going round** (`around`) | A rusher nobody holds, moving under 2 yd/s for 0.3 s and more than 2 yd from the quarterback, steps sideways out of the jam for 0.6 s | Ours (a fault the CEO did not mention) |

## Gate: one run, no fix
The seven lines of [`RULES_SHAPE3.md`](RULES_SHAPE3.md) on the same plays. **One change, stated now:** the quarterback line counts plays not sacked **and in which he did not leave the pocket**, since leaving is now a rule. Reported, never tuned to: how often he leaves by 4 s, and "passes behind".

## The page
Seed **8353**, same rule as before: first 6 plays drawn with an edge rusher going outside, four rushers, the gate's first setting, sacks on, cut at 4.5 s. Made whether or not the gate passes; every man's depth printed and read.

## Bets (Claude, before any 1.3d run)
All seven lines pass: **20%** (middle 5 of 7, 80% 4 to 6). The CEO calls 4 or more of 6 believable: **55%** (middle 4, 80% 2 to 5). Leaves the pocket by 4 s: middle 20%, 80% 5 to 45%. No registry ids when written: I1810-I1829 were used up.

**Ids added after the run** (2026-12-30; the odds above were written and committed before it, 27f2c7f1): I1860 gate, I1861 the CEO's believable count, I1862 leaving the pocket.
