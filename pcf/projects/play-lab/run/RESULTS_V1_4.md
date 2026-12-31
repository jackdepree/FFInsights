# Running plays, version 1.4: results (2026-12-30)

Rules: [`RULES_V1_4.md`](RULES_V1_4.md), committed before any code; code committed before the gate. 11 against 11.
The gate ran once for each speed, with no fix after it. Full output: [`gate_v14.txt`](gate_v14.txt).
Page for review: `viewer_run_v14.html`. Positions: `positions_v14.txt`. No grades or speed pick for version 1.3 had
come from the CEO, so both speeds are on the page.

## Gate: 5 of 8 at both speeds. Long runs halved, still twice the limit
| Line | Range | 4.0 yd/s | 5.5 yd/s |
|---|---|---|---|
| G1 linemen depth at 1.0 s (yd) | -0.2 to 1.5 | 0.45 pass | 0.45 pass |
| G2 linemen depth at 2.0 s (yd) | 0.5 to 3.5 | 1.42 pass | 1.41 pass |
| G3 linebacker starts to fill (s) | 0.35 to 0.9 | 2.05 **fail** | 2.00 **fail** |
| G5 man-steps over top speed | 0 | 0 pass | 0 pass |
| G6 plays with a jammed free defender | to 5% | 0.4% pass | 0.4% pass |
| G8 front-side lineman moved back (yd) | 1.0 to 3.0 | 2.13 pass | 1.87 pass |
| G9 climber meets linebacker, depth (yd) | 3.0 to 5.0 | 2.74 **fail** | 2.75 **fail** |
| G10 runs of 30 yards or more | to 5% | 11.4% **fail** | 11.2% **fail** |

## Reported, not gated
| | 4.0 | 5.5 | Version 1.3 (4.0 / 5.5) |
|---|---|---|---|
| Got 5 yards deep | 17% | 17% | |
| Of those, went 30+ | 68% | 66% | 95% at 4.0 (strategy session's count, 123 of 130) |
| 30+ runs | 11% | 11% | 22% / 26% |
| Stuffed (0 yd or less) | 28% | 24% | 29% / 19% |
| 10+ yards | 13% | 13% | 23% / 26% |
| Reached the line | 58% | 66% | 58% / 70% |
| Median / mean yards, box of 6 | 3.1 / 7.2 | 3.3 / 7.0 | 3.6 / 12.5 and 4.3 / 14.3 |
| box of 7 | 0.9 / 5.3 | 1.5 / 4.8 | 0.6 / 6.1 and 1.4 / 6.8 |
| box of 8 | 0.7 / 2.2 | 1.4 / 4.1 | 0.6 / 3.3 and 1.5 / 5.3 |

**Speed of the simulator:** 40 plays a second on one core (version 1.3: 78), 131 to 135 on four processes. numba is
not used.

## The second look on gap runs, on and off with the same luck
500 gap plays on seed 99. "Off": he does not choose a new lane before the line. Script:
[`second_look.py`](second_look.py); output: [`second_look_v14.txt`](second_look_v14.txt).

| Code | Speed | 30+ on | 30+ off | Added by the second look (95%) | Stuffed on / off |
|---|---|---|---|---|---|
| 1.3 | 4.0 | 22.2% | 11.4% | +10.8 points (7.1 to 14.5) | 28% / 36% |
| 1.3 | 5.5 | 21.8% | 18.2% | +3.6 (-0.5 to 7.7) | 16% / 21% |
| 1.4 | 4.0 | 10.4% | 9.8% | +0.6 (-2.9 to 4.1) | 29% / 39% |
| 1.4 | 5.5 | 12.0% | 8.8% | +3.2 (-0.3 to 6.7) | 21% / 29% |

- **The 1.3 claim holds at 4.0:** the second look alone took gap long runs from 11% to 22%. At 5.5 most of the rise
  came from something else.
- **With 11 men it matters little** for long runs, and it cuts stuffed gap runs by about 9 points. Kept on.

## What looks wrong
- **Receivers get hold of their man in only 38% to 57% of plays** (seed 99). "A block on the move can miss" is
  decided once per play, and a weak blocker misses about half the time. I tried one fix before the gate (run to
  where the corner is going); it changed nothing and was taken out.
- **So the corners do one of two things.** Held, they stand out wide for the whole play (at 2.0 s the median corner is
  16.6 yd from the middle). Free, they run in as far as 7 yd from the ball, because that is all the edge rule asks.
  Corners and the slot defender make 4% of tackles, safeties 22%.
- **30+ runs are still 11%** against a limit of 5%.
- Linebackers still start to fill at about 2 s (G3), and climbers still meet them shallow (G9).

## Correction to version 1.3
Its results say defenders do not go round other men. They did, with the blockers' rule; the rule had no heading past
80 degrees. Version 1.4 gives free defenders headings to 120 and a longer look.

## Bets
| Bet | Odds | Result |
|---|---|---|
| I1837: at least one speed passes all eight lines | 5% | No. 5 of 8 (middle 6) |
| I1838: switching the second look off takes gap 30+ down 6 points or more (1.3 code, 4.0) | 55% | Yes: 10.8 points (middle 7) |
| I1839: at 4.0, under half of 5-yard runs go 30+ | 70% | No: 68%, outside the range (20% to 60%) |
| 30+ runs at most 5% at either speed | 20% | No: 11% (middle 9%) |

## The case against
Eleven men halved the long runs, but several things changed at once: six new men, a second safety, a new safety rule
and a wider way round bodies. None was switched off by itself, so which one did the work is not known.
