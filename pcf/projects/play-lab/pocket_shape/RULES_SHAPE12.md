# Version 1.9: what the quarterback does under pressure (rules and odds, before any code)

The strategy chat's brief under the CEO's standing instruction. The CEO's answer of 2026-12-29 is in `QB_UNDER_PRESSURE.md` (main). One switch, `decide` (`choose` was already taken), on top of pocket 1.0's switches; off reproduces 1.0.

## Step 1: what real quarterbacks did ([`pressured.py`](pressured.py), [`pressured.txt`](pressured.txt))
Four rushers, screens left out, regular season. **2023-2024 only:** 2021-2022 keep no scrambles with their rushers, and 2021 has no throwaway flag.

| Pressured dropbacks | Share | Ball out, middle | Out of the pocket |
|---|---|---|---|
| Sacked | 26% | not recorded (3%) | 24% |
| Scrambled | 10% | not recorded (5%) | 90% |
| Thrown away | 8% | 4.6 s | 76% |
| Thrown | 56% | 3.1 s | 33% |

Unpressured throws: 2.4 s. **What the data can't show:** whether a rusher was free, what the quarterback saw or chose, when pressure started, and when sacks and scrambles happened. Intentional grounding is left out with the other penalties.

## The lab today (checked first)
The throw time already answers pressure: at first pressure the drawn time is replaced by one random wait (rate `lr`, searched). So it is not drawn beforehand, but he has no choice of what to do, and most of the 400 settings wait a long time (`lr` under 0.8), which gives 56% sacks per pressure.

## The rule
At first pressure he chooses once. A **decisions trait** `q` mixes the CEO's two lists; 0.5 is average and is what the search uses.

| Choice | Good (q = 1) | Bad (q = 0) | What happens |
|---|---|---|---|
| Throw early | 70% | 12.5% | Ball gone `quick` s later, or at its planned time if sooner |
| Step up or slide | 22.5% | 0 | Steps 1 yd forward and 1 yd away from the man; throws 0.5 s + `quick` later |
| Bail or throw it away | 7.5% | 65% | Runs away from the man toward the sideline and back to 12 yd deep; ball gone (thrown away or run) 0.5 s + a random wait later, `bail` s on average in all |
| Holds it (eyes on the rush) | 0 | 22.5% | Today's behaviour (`lr`) |

The percentages are the middles of the CEO's ranges. **Judgments** (not the CEO's):
- The CEO spoke of a free rusher. When the pressure comes from a **blocked** man, throwing early and bailing are half as likely, and the difference goes to stepping or sliding.
- If the quarterback has **not seen** the man, there is no choice: today's behaviour.
- "Ball gone" by a bail is not split into scramble and throwaway: the lab counts no yards yet.

## The search
The same 1,000 combinations as 1.0 (same seed, same `late`, `psf`, `bust`), plus `quick` (0.1 to 0.8 s) and `bail` (1.0 to 3.5 s), drawn with seed 112. Everything else as [`RULES_SHAPE11.md`](RULES_SHAPE11.md): the ten numbers, the bars, the keep rule, the planted check, five-rusher numbers held out.

**One more number held out, from step 1:** the middle time the ball leaves on pressured plays that were thrown or thrown away, **3.3 s**; the kept settings' middle must be within 0.3 s. It leans on the same throw times as the fitted curve, so it is a weak check.

## Odds (Claude, 2026-12-30, before any code)
| | Bet | Odds |
|---|---|---|
| I1946 | At least one combination fits all ten | 20% |
| I1947 | Sacks per pressure, middle of the combinations with both 2.5-4 s windows right, falls to 35% or less (now 53%) | 45% |
| I1948 | The lab's middle pressured ball-out time (kept settings, or the closest one) is within 0.3 s of 3.3 s | 40% |
| I1949 | If a page is drawn, the CEO calls 5 or more of 6 believable | 45% |
