# Real runs by box count: the running lab's target

Measured by the strategy chat, 2026-12-30. Seasons 2021-2024, 32,937 runs by non-quarterbacks with 40 or more yards of field ahead and 5 to 9 in the box. No kneels, scrambles or two-point tries. "Blockers" counts five linemen, tight ends and any second back, from the personnel listed for the play, so it is who was on the field, not who blocked.

| Box | Runs | Mean yd | Median | 0 or less | 5+ | 10+ | 30+ | Blockers |
|---|---|---|---|---|---|---|---|---|
| 5 | 1,153 | 5.60 | 4 | 11.5% | 47% | 14.7% | 1.7% | 6.2 |
| 6 | 14,205 | 4.86 | 4 | 14.5% | 40% | 11.9% | 1.1% | 6.35 |
| 7 | 12,384 | 4.61 | 3 | 16.7% | 36% | 11.3% | 1.2% | 6.75 |
| 8 | 4,761 | 4.26 | 3 | 20.0% | 31% | 10.2% | 1.4% | 7.19 |
| 9 | 434 | 3.46 | 2 | 23.5% | 26% | 7.6% | 1.2% | 7.26 |
| **All** | 32,937 | 4.69 | 3 | 16.1% | 37% | 11.5% | 1.2% | 6.63 |

Of runs that gain 5 or more, 3.2% go 30 or more.

| Box | Blockers | Runs | Mean yd | 0 or less |
|---|---|---|---|---|
| 7 | 6 | 4,629 | 4.62 | 17.6% |
| 7 | 7 | 6,254 | 4.58 | 16.2% |
| 8 | 6 | 622 | 4.34 | 23.0% |
| 8 | 7 | 2,624 | 4.17 | 20.0% |
| 8 | 8 | 1,490 | 4.38 | 18.9% |

## What it says
- **The extra man costs little.** Two more men in the box go with 0.6 yards less and 5.5 points more stuffed runs. Even eight against six blockers is stuffed 23% of the time. Offenses choose when to run into heavy boxes, so this goes together; it isn't proof of what a man costs.
- **Offenses answer with bodies:** on average there is about one blocker for each man in the box.
- **Our 30+ limit was a guess, and too loose:** 5% allowed, 1.2% real.

## Who makes the tackle, and where runs end
Nearly the same runs (any box count). The first tackler credited, by his listed position. Runs with nobody credited are "none", mostly touchdowns.

| Gain | Runs | Linemen | Edge / outside LB | Inside LB | Corner | Safety | None |
|---|---|---|---|---|---|---|---|
| 0 or less | 5,370 | 42% | 18% | 21% | 8% | 10% | 0% |
| 1-2 | 7,720 | 44% | 17% | 21% | 8% | 10% | 0% |
| 3-4 | 7,812 | 40% | 16% | 22% | 8% | 13% | 0% |
| 5-9 | 8,498 | 24% | 14% | 26% | 14% | 23% | 0% |
| 10-19 | 2,967 | 7% | 8% | 15% | 20% | 49% | 0% |
| 20-29 | 498 | 2% | 5% | 8% | 27% | 57% | 0% |
| 30+ | 403 | 1% | 3% | 5% | 27% | 38% | 26% |

| Once he has gained | Ends within the next 5 yards |
|---|---|
| 5 | 69% |
| 10 | 55% |
| 15 | 48% |
| 20 | 36% |

- **Tackles come in layers:** linemen to about 4 yards, linebackers and safeties from 5 to 9, safeties and corners after that.
- **It is hard to stay loose:** even at 10 yards, more than half are down within 5 more.

## The CEO's game (MIA at NYJ, 2025 Week 14)
All 24 charted runs matched the play-by-play, with clocks within three seconds. Boxes: six on 4 runs, seven on 11, eight on 9. The mean gain was 4.5 yards.

## What stays unopened
These rows are now for building. The stage 4 test in [`CAUSAL_MAP.md`](CAUSAL_MAP.md) uses the same table for **2025 Weeks 1-16**, leaving out the CEO's game. Nobody opens it before the lab is frozen.

## What one more man in the box costs (2026-12-30, [`box_cost.py`](box_cost.py))
31,328 non-quarterback runs, 2021-2024, 40+ yards of field, boxes of 6 to 8. Change for each extra man, 90% range by game.

| Held fixed | Yards | Yards, counting no more than 5 | Stuffed (0 or less), points |
|---|---|---|---|
| Nothing | -0.29 (-0.37 to -0.20) | -0.22 (-0.25 to -0.19) | +2.6 (2.2 to 3.1) |
| Extra blockers on the field | -0.27 (-0.37 to -0.18) | -0.22 (-0.25 to -0.18) | +2.8 (2.3 to 3.4) |
| And down, distance, field, score, shotgun | -0.25 (-0.35 to -0.15) | -0.18 (-0.22 to -0.15) | +2.2 (1.6 to 2.7) |
| And both teams that season | -0.26 (-0.37 to -0.15) | -0.17 (-0.20 to -0.13) | +2.0 (1.4 to 2.5) |

- **The running lab's 2 yards is wrong**, and who loads the box and when doesn't explain the gap.
- **Still not a pure cause:** a defense also moves a man in for reasons the plays don't show, and the offense can change the call at the line.
