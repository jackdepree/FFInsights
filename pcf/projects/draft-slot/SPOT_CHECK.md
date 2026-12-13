# Spot-check: H217, the pick curve bending by position

**The CEO's pick, 2026-12-13** ("please spot check h217"), after the build found the position x pick slopes add +0.01% on the shipped curve against +2.1% at the exploration. Run by the build chat on the build's own walk (classes 2014-2024, each class forecast from earlier classes only; rookie year; test classes 2021-2024 unless marked; intervals resample players). Script: the build chat's scratchpad `h217_spot.py` (it reuses `pcf.experts.draft_slot`, calls `seal()`).

## The question

Your hunch (word for word in `HUNCHES.md`): some positions have their own curve across the rounds, so a receiver drafted in round 1 plays more than his round's average. The exploration said held (+2.1%). The build said the slopes add nothing. Which is right, and why did it change?

## What we ran, and the rows

Squared error of relative usage removed (1.0 = a typical starter's usage):

| | Test | Gain |
|---|---|---|
| A | Position slopes on a **straight** log-pick line (the exploration's test, in the build's walk) | **+1.36%** (+0.07 to +2.61) |
| A' | The same on the earlier classes 2017-2020 | +0.37% (−1.27 to +2.03): a tie |
| B | **One shared curve that bends** (no position slopes) over the straight line | **+2.93%** (+0.92 to +4.89) |
| C | Position slopes on that bending curve, with no position growth | −0.03% (−0.85 to +0.73) |
| D | Position slopes on the shipped curve (shrunk, as B8) | +0.01% (−0.80 to +0.72) |
| E | Position slopes **unshrunk** on the shipped curve | −0.13% (−0.95 to +0.59); earlier classes −0.42% |

Your example, receivers against their round's average (relative usage, classes 2021-2024, rookie year):

| Round | Receivers | Their usage | Round's average | Shipped forecast | Forecast without slopes |
|---|---|---|---|---|---|
| 1 | 22 | **1.02** | 0.84 | 0.92 | 0.87 |
| 2 | 20 | 0.66 | 0.68 | 0.69 | 0.68 |
| 3 | 16 | 0.52 | 0.46 | 0.52 | 0.52 |
| 4 | 11 | 0.38 | 0.41 | 0.40 | 0.40 |

The misses of the curve without slopes, against log pick, tilt little by position (from −0.08 for TEs to +0.04 for edge rushers per log pick), with mixed signs.

## What it says

1. **The exploration's effect was the curve's bend, seen through a straight line.** On a straight line, letting each position have its own slope helps (+1.4% here, +2.1% at the exploration). But one shared curve that bends helps twice as much (+2.9%), and once the curve bends, position slopes add nothing (C), whether or not position growth is in (C, D) and whether or not they're shrunk (E). Positions sit in different stretches of the draft (QBs and edge rushers bunch early, specialists late), so a straight line per position mimics a single bent curve. It isn't shrinkage hiding the effect, and it isn't the growth terms soaking it up.
2. **Your round-1 receivers are real, and the model still under-forecasts them.** Receivers taken in round 1 played 1.02 of a starter's usage against the round's 0.84, and the shipped curve says 0.92. That's 22 players over four classes, so about ±0.1 of noise either way. Rounds 2-4 show no receiver premium in the test classes (the exploration's rounds 2-3 premium didn't repeat).
3. **The straight-line slopes don't repeat on 2017-2020 either** (A', a tie). So the general claim, that positions bend differently, fails held out twice. The specific example, round-1 receivers, holds in the rows.

## Verdict

**Held in part** (the CEO's call, 2026-12-13: "belt in part" [held in part]). The general claim (a position's own curve across the rounds) adds nothing beyond one bent curve, in either window. The CEO's own example (round-1 receivers above their round's average) holds in the rows (+0.18 of a starter's usage, 22 players), and the shipped curve covers about half of it.

## What would change the answer

- **More round-1 receivers.** If the 2026 class's round-1 receivers again play above the curve (above 0.92), a round-1 x WR term is worth one cheap test. Not homed now: under 30% odds of changing a shipped output (W28).
- **A finer curve.** The curve's knots are at picks 8, 16, 32, ... 220. A knot inside round 1 by position could catch it, but at 22 rows a position it would be noise.

**What it changes:** nothing ships differently. The shipped rung keeps its shrunk slopes (they tie, and dropping them would be a new rung, not a fix). F703 is now settled on the cause.
