# Running lab, version 2.5: rules and odds (written before the code, 2026-12-30)

**The lab's last building round.** 2.3's wider linebackers and 2.4's miss chance, searched together (the strategy chat's
technical call).

## The settings
- `SIX_WIDTH`, 0 to 1: how far the box-of-6 linebackers move from 2.2's spots (0, x = -1.8 and 1.8) to 2.3's (1, the
  box of 7's outside two). Replaces the `WIDE_SIX` switch.
- `MISS_P`, **0 to 0.40**. A higher value fits but isn't believable football. No number from the CEO yet for how often
  a free defender makes the tackle.
- `BEAT_RATE` 0.03 to 0.20, `LB_BEAT` 0.10 to 0.80, `TACKLE_P` 0.18 to 0.60. Everything else as the lab now.

## The search
300 settings, 400 plays a box. The best 20 again at 2,000 a box on fresh plays. Every setting that meets all bars there
is run once more at 2,000 a box on a third set of plays, and passes only if it meets them both times.
**Plant first:** screened setting 11 is the pretend truth (3,000 plays a box, its own plays). It must land in the best
**five** of the 20 re-run, or the search stops. **Held out:** who makes the tackle.

## Bars (2.4's, each box by itself)
| Target | Box 6 | Box 7 | Box 8 |
|---|---|---|---|
| 5+ yards, within 8 points of | 40 | 36 | 31 |
| Stuffed, within 5 points of | 14.5 | 16.7 | 20.0 |

And each extra man costs between 0 and 1 yard of mean gain, 6 to 7 and 7 to 8.

**If it passes** it becomes 2.5: A and B again, a six-play page, the strategy chat's review. **If it misses** building
stops, the lab stays at 2.2, and it gets a list of what it can and can't be asked.

## Bets
| Bet | Odds |
|---|---|
| The planted setting lands in the best five | 85% |
| Some setting meets all bars on both sets of plays | 15% |
| Some setting meets the box-6 5+ and stuffed bars | 80% |
| The best setting misses a 5+ bar in box 7 or 8 | 70% |
