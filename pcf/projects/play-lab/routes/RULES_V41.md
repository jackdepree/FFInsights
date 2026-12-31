# Version 4.1: deep coverage, routes that end, passes that miss, zone men who move

**Written 2026-12-30, before any 4.1 code.** The strategy chat's call, ahead of the CEO grading anything ([`RESULTS_V4.md`](RESULTS_V4.md)). The CEO's words override these defaults if they give them. Each fix is one switch in [`full.py`](full.py); with all four off, version 4 replays exactly (tested). Figures marked *hand* are Claude's.

## The four switches
| Switch | Rule |
|---|---|
| `top` | **Deep defenders stay over the top.** The Cover 1 safety (over everyone) and each Cover 3 deep third (over the receivers in his third) aim 3 yards (*hand*) deeper than where the deepest receiver will be in 1 second (*hand*), and turn and run once that receiver is within 6 yards of them in depth (*hand*). Deep thirds start at 9 yards, not 7. They come up only when the ball is thrown |
| `end` | **Routes end.** Two seconds (*hand*) after a route's break (or its ready time) the receiver is finished: he works back toward the quarterback at a third of his speed. The quarterback's clock is drawn from real times of **all** pass attempts, throwaways included. At the clock, past 3 seconds (*hand*), with nobody open, he throws it away |
| `miss` | **Passes miss.** The spread of the ball's placement is `a + b × depth`. `a` and `b` are fitted to one thing only: the share of real passes that end incomplete with no defender credited, by depth band, on the fitted routes, 2023-2024. **Fitted before any catch rate is looked at** |
| `lean` | **Underneath zone men move to the man coming.** They pick threats by where each receiver will be in 0.6 s (*hand*), take the one entering their area, and go to meet him at full speed, not three-quarter speed |

**The 40-yard rule** comes out if, with `top`, `end` and `miss` on and the rule off, fewer than 1% of throws land more than 45 yards downfield.

## Bars (the strategy chat's), each route by itself
1. Catch rate within 8 points of real on **at least 12 of the 16** fitted route-and-coverage cells.
2. **No go route off by more than 15** points, man or zone.
3. Slants still broken up more than drags and more than quick outs (coverages pooled).

Interceptions are reported, not tuned to. **If two or more bars miss, stop and list the causes.** A small search only after all four rules run, and only if it recovers a planted setting. Post, corner, 2021-2022 and NGS separation stay closed. The page shows three plays of each coverage, not picked.

## Bets
Only two idea ids are left in this session's range, so the per-switch guesses carry none.
| | Claim | Odds |
|---|---|---|
| I1968 | All three bars are met | 8% |
| I1969 | Go routes are within 15 points in both coverages | 20% |
| | `top` alone cuts go catches by 15 points or more | 55% |
| | `end` alone moves the all-throws catch rate by under 5 points | 65% |
| | `miss` alone brings the all-throws catch rate within 8 points of real | 60% |
| | `lean` alone cuts zone in-route catches by 10 points or more | 50% |
| | Interceptions stay under half the real rate | 90% |
