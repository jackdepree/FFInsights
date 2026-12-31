# Running plays, version 1.2: results

2026-12-30. Rules, odds and seed: [`RULES_V1_2.md`](RULES_V1_2.md), committed before the code. Output:
[`gate_v12.txt`](gate_v12.txt). Page: [`viewer_run_v12.html`](viewer_run_v12.html) (six plays, seed 8303, none
picked). Positions: [`positions_v12.txt`](positions_v12.txt). Versions 1 and 1.1 stand as recorded.

## In short
Nobody freezes now, and long runs fell from 36% to 17% (still over the 5% line). **The fault has swung the other
way:** only 29% of runs reach the line, and 54% of the smart back's runs lose yards or gain none. One of the six
page runs goes 30 yards or more.

## Gate (run once, 1,000 plays, seed 8203, no fix): 5 of 10
| Line | Measured | Needs | Result | 1.1 |
|---|---|---|---|---|
| G1 linemen depth at 1.0 s | 0.45 yd | -0.2 to 1.5 | pass | pass |
| G2 linemen depth at 2.0 s | 1.40 yd | 0.5 to 3.5 | pass | pass |
| G3 linebacker starts to fill, median | 2.05 s | 0.35 to 0.9 | **fail** | fail |
| G4 back reaches the line, median | 3.25 s | 2.8 to 3.2 | **fail** (29% of runs reach it) | pass |
| G5 men over top speed | 0 | 0 | pass | pass |
| G6 plays with a jammed free defender | 3.2% | at most 5% | pass | fail |
| G7 zone: back plants, median | 2.30 s | 2.75 to 3.0 | **fail** | fail |
| G8 front-side linemen moved back | 2.24 yd | 1 to 3 | pass | pass |
| G9 climber meets linebacker | 2.68 yd deep | 3 to 5 | **fail** | pass |
| G10 runs of 30 yards or more | 16.5% | at most 5% | **fail** | fail |

- G3: a linebacker who cannot see the back closes at 1.5 yd/s, under the 2 yd/s that counts as filling.
- G9: without the hold, linebackers come down before the climber gets to them.

## Reported, not gated
- Unblocked and under 0.5 yd/s for over 1 s: 0.6% of defender-plays. Not measured in 1.1.

| Box | Median yards | Mean | 30+ yards |
|---|---|---|---|
| 6 | 0.63 | 8.24 | 27% |
| 7 | -0.96 | 3.61 | 14% |
| 8 | -0.79 | 2.08 | 9% |

The mean and the long runs fall as the box grows. The median does not quite: 8 is 0.17 yd above 7.

## What the back chose, against the CEO's order
| Run | Plays | n | Front side | Cut back | Shoulder | Bounce |
|---|---|---|---|---|---|---|
| Zone | a linebacker fills the hole | 296 | 35% | 42% | 14% | 8% |
| Zone | all | 500 | 41% | 35% | 13% | 10% |
| Gap | a linebacker fills the hole | 126 | 3% | 67% | 30% | 0% |
| Gap | all | 500 | 7% | 68% | 24% | 0% |

- **Zone now matches the order:** cut back, then shoulder, then bounce.
- **Gap still does not:** he cuts back twice as often as he lowers his shoulder, now measured against the puller.
- Gap cut back = crosses (or is heading) more than 2.5 yd inside the puller. For a run stopped behind the line
  this uses where he was aiming, so it is a choice, not a path run.

## The three simple backs (seed 8401, lab yards, not NFL yards)
| Back | Mean | Median | Stuffed | 4+ | 10+ |
|---|---|---|---|---|---|
| Smart | 5.06 | -0.26 | 54% | 20% | 18% |
| Called hole | 4.17 | -0.03 | 50% | 19% | 14% |
| Random | 4.12 | -0.41 | 58% | 18% | 15% |
| Sees everything | 6.59 | -0.03 | 51% | 24% | 24% |

**I1831 still holds, much more weakly: 38%** of the way from random to sees everything (1.1's run: 77%; version
1: 92%). So much of the earlier share did come from long runs that should not exist. The smart back beats the
called hole by under 1 yd on the mean, and not on the median.

## Changes, and the two questions asked
- **The 0.2 s block loss:** the time a block lasts was drawn with no floor. A block can now be beaten only after
  0.8 s of contact (our guess).
- **Gap runs crossing inside:** not a missing lane, so nothing changed. The end to be kicked is still unblocked
  at the handoff, and the back cannot foresee the puller's block, so he reads that lane as shut.
- **Blind defenders** step with the linemen they can see. `BLIND` in [`world.py`](world.py) switches this to hold.
- **Deep safety** always sees the back after the handoff and comes down to meet him.

## What looks wrong (from the positions)
1. **The back nearly stops behind the line:** 0.7 yd/s at 2.5 s in play 6, 0.5 yd/s at 4.0 s in play 5.
2. **Beaten linemen reach the backfield untouched:** a nose tackle or defensive tackle is 2.4-2.5 yd deep by
   2.5 s in plays 3, 4 and 6.
3. **Linebackers run past the back:** play 3's left linebacker ends 4 yd in the backfield while the back is at
   -1.3.
4. **The deep safety may now arrive too early:** from 12 yd he is near the line by 3.0 s (play 5).
5. **The one long run** (play 3) goes through after free men run past him.

## Bets
| Bet | Odds, middle | Result |
|---|---|---|
| I1834: all ten lines | 8%, 7 of 10 | failed, 5 of 10 |
| G10: 30+ yard runs at most 5% | 30%, 10% of runs | failed, 16.5% |
| I1831 still holds | 85%, share 0.6 (0.3 to 0.85) | held, 0.38 |

## Questions for the CEO
1. When a linebacker cannot see the ball, does he follow the linemen and go, or hold?
2. On a gap run, does the back trust the puller to take the end and run behind him, even while the end still
   looks free?
3. How often should a running play be stopped at or behind the line?
