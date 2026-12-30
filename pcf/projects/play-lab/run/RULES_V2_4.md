# Running lab, version 2.4: rules and odds (written before the code, 2026-12-30)

One rule, one new setting, `MISS_P`. Everything else stays at 2.2 (`WIDE_SIX` stays off).

## The trace ([`trace_v24.txt`](trace_v24.txt), lab now; set 103 is alike)
| Runs that end before 5: who makes the play | Box 6 | Box 7 | Box 8 |
|---|---|---|---|
| A man given no blocker | 0% | 8% | 25% |
| A man whose blocker never got there (late) | 30% | 21% | 26% |
| A man who beat his block | 38% | 57% | 39% |
| A man still blocked | 32% | 13% | 10% |

- A free man's try ends the run 57 to 64% of the time. **He already misses about 4 times in 10.**
- What differs is how many get a try: a free man comes within 2 yd of the back 0.9 times a play in a box of 6 and 1.9
  to 2.1 times in 7 and 8. Two chances seldom both fail.
- Of runs that get through in a box of 6, 58% never had a free man within 2 yd.

## The rule
Before the play each defender rolls once. With chance `MISS_P` he misses the play (wrong gap or bad angle): **while free
or after beating his block he makes no tackle try or lunge.** He still runs and takes up room, and a tackle through a
block is unchanged. The same chance in every box. **A dice roll standing in for something the lab doesn't model.** Its own
dice stream, so at 0 every play is the same as 2.2.

## What the trace does not support
The rule can only let more runs through. A box of 6 already lets through too many (57% against 40%), so it can only pass
if faster block beating pulls the box of 6 down while the miss chance lifts 7 and 8.

## The search
Four settings: `MISS_P` 0 to 0.7, `BEAT_RATE` 0.03 to 0.20, `LB_BEAT` 0.10 to 0.80, `TACKLE_P` 0.18 to 0.60. Everything else
as the lab now. 200 settings, 300 plays a box; the best 15 again at 1,000 a box on fresh plays. **Planted setting first:**
one screened setting is the pretend truth and must come back among those kept. **Held out:** who makes the tackle.

## Bars (each box by itself, at 1,000 plays a box)
| Target | Box 6 | Box 7 | Box 8 |
|---|---|---|---|
| 5+ yards, within 8 points of | 40 | 36 | 31 |
| Stuffed, within 5 points of | 14.5 | 16.7 | 20.0 |

And each extra man costs between 0 and 1 yard of mean gain, 6 to 7 and 7 to 8. All must hold in one setting.

## Bets
| Bet | Odds |
|---|---|
| The planted setting comes back | 85% |
| Some setting meets all bars | 3% |
| Box 7 and box 8 alone meet their 5+ and stuffed bars somewhere | 45% |
| The box that fails in the best setting is 6 | 90% |
| Teammate backs: true spread in success 4 points or less | 85% |
