# D13 brief: how Opus, Haiku and Sonnet dreamed (2026-12-21)

Written by the build chat for the CEO ("D13 was our first attempt to use models other than opus and I would like a brief on how and why the different models performed as they did"). It covers every retro 13 dream that has run, in D13 or in N24. Sources:

- the four `D13_*.md` write-ups and N24 groups 1 and 2;
- `dreams13/scores.md` (the blind read) and `dreams13/blind_key.csv`;
- the odds in `IDEAS.md`.

The by-model score belongs to retro 14. This is the read for now.

## The scoreboard

| Model | Dreams written | Run | Measurable | Paid | Expected to pay (sum of its odds) | Sizes inside its own 80% range | Blind test quality (of 6) |
|---|---|---|---|---|---|---|---|
| Opus 5.5 | 9 | 5 | 3 | **0** | 1.6 | 3 of 4 | 4.7 |
| Haiku 5.5 | 9 | 5 | 5 | **1** (I924, held by its pre-written rule; the CEO, 2026-12-21) | 1.3 | 4 of 5 | 4.7 |
| Sonnet 5.5 | 9 | 9 | 8 | **0** | 2.1 | 7 of 8 | 5.8 |
| All | 27 | 19 | 16 | **1** | 4.9 | 14 of 17 (82%) | |

- **Not run yet:** Opus's I900, I903 and I904, and Haiku's I921, were homed in N21, but N21 had already run without them. Haiku's I920 waits in `game-simulator`.
- **Closed before running:** I906 (a duplicate of I940), I925 and I926.

## How close each dream got

The table is ordered by how near the result came to the dreamer's own middle.

| Dream | Model | Odds | Middle (80% range) | Result | Bar to pass |
|---|---|---|---|---|---|
| I947 times through the order | Sonnet | 20% | −0.01 EPA a play (−0.04 to +0.02) | **−0.0115**: on the middle | 0.02 worse |
| I944 linemen out plus a stuffing front | Sonnet | 35% | +0.3% (−0.3 to +0.9) | **+0.27%**, positive in 3 of 6 seasons | +0.3%, 4 of 6 seasons |
| I941 prop line's late move | Sonnet | 12% | +0.3 points of share (−0.4 to +1.0) | +0.16 | 0.5 |
| I942 missing cornerback or safety | Sonnet | 25% | +0.02 EPA (−0.01 to +0.05) | +0.008 | 0.02 |
| I945 ranges widen after a wild week | Sonnet | 30% | +0.6% (−0.4 to +1.8) | 0.00% (passing +0.9%, matched by shuffled copies) | +0.5% |
| I948 weak kicker and fourth down | Sonnet | 15% | +0.2% (−0.2 to +0.8) | +0.075% | +0.3% |
| I907 Spearman-Brown for coach traits | Opus | 60% | gap 0.06 (0.02 to 0.15) | 0.156, just outside; 1 of 4 traits | 3 of 4 within 0.10 |
| I905 fired coaches go for it | Opus | 12% | +2 points of go rate (−2 to +6) | +0.36 | +4 |
| I940 college share beside the pick | Sonnet | 30% | +2% (−0.5 to +6) | −0.26% | +1% |
| I924 pressure is one charter's habit | Haiku | 30% | r 0.65 (0.45 to 0.80) | r 0.90, above the range | r 0.6 |
| I908 TEs against defenses adding a DB | Opus | 20% | +0.2% (−0.4 to +0.8) | −0.13% | above zero |
| I902 receiver × new coach's pass volume | Opus | 25% | +0.3% (−1.0 to +1.5) | −0.02%; the test can't see it | |
| I928 jersey-number band | Haiku | 25% | +2% (−1 to +5) | +0.07% | |
| I927 rushing OLBs and stuff rate | Haiku | 25% | +1.0% (−0.3 to +2.5) | −0.01% | 2% |
| I923 injury aftershocks | Haiku | 25% | +2% (−1 to +6) | 0.00% | 2% |
| I922 new starter's time to throw | Haiku | 25% | +2% (−1 to +5) | −0.24% | 5% |
| I943 end-of-season job values | Sonnet | 30% | +0.5% (−1 to +2) | −2.88, below the range | |
| I946 F3 attacked (clutch) | Sonnet | 10% | +0.02% (−0.15 to +0.2) | not measurable; F3 stands | |
| I901 personnel follows the TEs | Opus | 40% (rewritten) | gap +0.04 (−0.03 to +0.12) | void: the measure failed its sanity check | |

## Why they performed as they did

**1. Every model's results landed near zero, and nearly every bar sat at or above the dreamer's own middle.**
- Of the 15 dreams measured as a gain or an effect, 10 came back at under a third of their middle or below zero. The five that came near their author's middle are all Sonnet's: I947, I944, I941, I942 and I948.
- To pass, most dreams had to beat their author's own best guess. So a dream sized well still fails, as I944 and I947 did.
- The odds allowed for this: none was above 60%. Still, together the odds expected about 5 passes and got 1.
- The ranges were honest: 82% of sizes landed inside them, right at the 80% target. The middles were optimistic.

**2. The dreams mostly asked for small increments on experts that are already mature.**
- That is P38's pattern: traits keep, increments shrink.
- N24's project ideas, run in the same days, paid 5 of 18. The dreams paid 1 of 19.
- Dreams written from the same three logs tend to go where those logs have already dug. Opus and Sonnet even wrote the same dream (I906 and I940).

**3. Opus reached furthest and was most often wrong about what the data can see.**
- Its dreams were structural claims, such as who owns a coach's traits and whether personnel follows the tight ends.
- Its two highest-odds bets, I901 at 55% (rewritten to 40%) and I907 at 60%, both failed.
- 2 of its 5 run dreams couldn't be measured:
  - I901 was circular, as the blind read warned;
  - I902 had only 87 of 393 rows with a coach card.
- Opus is the boldest model, and the most confident where the data is thinnest.

**4. Haiku told mechanism stories but didn't check whether its tests could see the answer.**
- Its middles were +1% to +2% on new columns, and all four came back at about zero.
- I923's 2% bar was out of reach: even a planted +5% effect gave only +0.26%.
- Its one pay, I924, comes from the test, not from insight. The two pressure sources share sacks and hits, so they correlate at 0.90. On hurries alone, the part that would show one charter's habit, they repeat at 0.44 and 0.47.
- The pre-written rule says held, and that stands. The football claim itself (it's the charter's habit, not the rusher's) was not borne out.

**5. Sonnet was the best experimenter, not a better discoverer.**
- Its dreams were analogies from other fields (finance's volatility clustering, baseball's times through the order) and attacks on settled findings, at modest odds.
- All 9 were testable and ran cleanly, with the best blind test score (5.8).
- Its sizes were the most accurate: 7 of 8 in range, two almost exactly on the middle.
- Its middles were small (0.3%, 0.02 EPA), with bars at about the same size. That turned good calibration into near misses rather than passes.

## The earlier predictions

- **Haiku's dreams pay at least half as often as Opus's (35%):** held, Haiku 1 of 5 against Opus 0 of 3. But it rests on one pass that doesn't back its own claim.
- **Sonnet within 10 points of Opus:**
  - On payoff it held, both at 0%.
  - On test quality it failed in Sonnet's favour (5.8 against 4.7).
- **D13 pays at least 3 of its 14 (50%):** failed. D13 alone paid 1 of 15.

## What it means for "dreaming stays on Opus until D13 shows who pays"

D13 can't name a winner: one pass in 19 runs is noise. What it does show:
- Sonnet writes the best tests and sizes them best.
- Opus reaches furthest, but writes tests the data can't answer.
- Haiku's tests need the most fixing.

Since no model paid, cost and test quality are what separate them. Choosing which model dreams next is the strategy chat's call, for retro 14, with the CEO.
