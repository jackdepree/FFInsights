# Running plays, version 1.3: results (2026-12-30)

**Correction (version 1.4):** the line below saying defenders do not go round other men is wrong. They did, with the
blockers' rule; it has no heading past 80 degrees, which is why the safety stuck.

Rules: [`RULES_V1_3.md`](RULES_V1_3.md), committed before any code. Code committed before the gate. The gate ran
once for each speed, on 4 processes, with no fix after it. Full output: [`gate_v13.txt`](gate_v13.txt).
Page for review: `viewer_run_v13.html`. Play-by-play positions: `positions_v13.txt`.

## Gate: 5 of 8 at both speeds. Version 1.2's long runs are not fixed; there are more of them
| Line | Range | 4.0 yd/s | 5.5 yd/s |
|---|---|---|---|
| G1 linemen depth at 1.0 s (yd) | -0.2 to 1.5 | 0.45 pass | 0.45 pass |
| G2 linemen depth at 2.0 s (yd) | 0.5 to 3.5 | 1.41 pass | 1.41 pass |
| G3 linebacker starts to fill (s) | 0.35 to 0.9 | 2.05 **fail** | 2.00 **fail** |
| G5 man-steps over top speed | 0 | 0 pass | 0 pass |
| G6 plays with a jammed free defender | to 5% | 2.1% pass | 1.7% pass |
| G8 front-side lineman moved back (yd) | 1.0 to 3.0 | 2.14 pass | 1.96 pass |
| G9 climber meets linebacker, depth (yd) | 3.0 to 5.0 | 2.69 **fail** | 2.68 **fail** |
| G10 runs of 30 yards or more | to 5% | 21.7% **fail** | 25.9% **fail** |

## Reported, not gated
| | 4.0 | 5.5 | Version 1.2 (2.75) |
|---|---|---|---|
| Reached the line | 58% | 70% | 29% |
| Time to the line, median (s) | 2.80 | 2.55 | |
| Zone plant, median (s) | 2.20 | 2.10 | 3.25 |
| Stuffed (0 yd or less) | 29% | 19% | 54% |
| 10+ yards | 23% | 26% | 18% |
| 30+ yards | 22% | 26% | 16.5% |
| Median / mean yards, box of 6 | 3.6 / 12.5 | 4.3 / 14.3 | 0.6 / 8.2 |
| box of 7 | 0.6 / 6.1 | 1.4 / 6.8 | -1.0 / 3.6 |
| box of 8 | 0.6 / 3.3 | 1.5 / 5.3 | -0.8 / 2.1 |

Version 1.2 columns come from its own seed, so small gaps are noise.

## What each change did (1,000 plays, seed 99, a check and not the gate)
| | 30+ | Stuffed | Front men 1.5 yd deep, per play | Blockers 3 yd deep, per play |
|---|---|---|---|---|
| v1.3 at 4.0 | 22.3% | 29% | 0.13 | 0.015 |
| v1.3 at 5.5 | 23.8% | 19% | 0.11 | 0.006 |
| v1.3 at the old speed, 2.75 | 20.8% | 49% | 0.21 | 0.035 |
| 4.0, old block beating (0.18) | 21.1% | 30% | 0.18 | 0.015 |
| 4.0, blockers may go deep | 22.3% | 29% | 0.13 | 0.018 |
| 4.0, no lunge | 30.0% | 26% | 0.16 | 0.031 |
| 4.0, back not told the call | 21.0% | 31% | 0.12 | 0.011 |

- **Item 3:** front men deep fell from about 0.28 a play in version 1.2 (same seed, 900 plays) to 0.13. The slower
  block beating is part of it.
- **Item 4:** blockers deep fell from about 0.08 a play to 0.015. The y = -2 floor itself did almost nothing.
  The lunge takes 30+ runs from 30% to 22%.
- **Gap runs** carry much of the rise in long runs: 10% of them in version 1.2, 22% now. Speed, the knowledge of
  the call and block length each explain little alone. That leaves the second look before the line, by
  elimination; it was not switched off by itself.

## What lets the long runs through (item 5)
From the gate plays (217 long runs at 4.0, 259 at 5.5):
- **He gets outside** (78% to 80%), and by 5 yards downfield no free defender is left ahead (90%).
- **The deep safety is behind him** by then (92%). He is the last man, and he breaks more of his tries than anyone
  else does.
- **The safety runs into bodies and stands there.** Found after the gate, not fixed: defenders do not go round
  other men, only blockers do. On seed 99 the safety spends half a second or more stuck against a body in 30% of
  long runs at 4.0 (20% at 5.5), against 6% (2%) of other plays. This looks like a plain fault and the first
  thing to fix next.

## What else looks wrong
- **5 of the 12 runs on the page go 30 yards or more.** Version 1.1's page was held back at 4 of 6.
- The kicked end stays "held" in the back's mind on a gap run even if the puller never reaches him, until the end
  beats the puller.
- Linebackers still start to fill at about 2 s (G3).

## Bets
| Bet | Odds | Result |
|---|---|---|
| I1835: at least one speed passes all eight lines | 6% | No. 5 of 8 at both (middle 6) |
| I1836: the CEO picks 5.5 in more plays than 4.0 | 65% | Open until graded |
| 30+ runs at most 5% at either speed | 25% | No. 22% and 26%, far above the range (4% to 16%) |
| Share reaching the line at 5.5 above 50% | 55% | Yes: 70% |

## The case against
The two speeds are not a clean test of speed. The back also decides where to go from the same rules at both, and
4.0 and 5.5 change who is where when he gets there, so "which back looks right" may really be "which run happened
to look better". Six plays cannot separate the two.
