# Joining the pocket and the receivers lab (design only, nothing built)

**Written 2026-12-30.** Pocket: [`pocket_shape/`](pocket_shape/RESULTS_SHAPE.md). Receivers lab: `routes/` on branch `claude/play-lab-routes-cda2e0`, read, not touched.

## The one real problem: who decides when the ball is thrown
| Lab | Today |
|---|---|
| Pocket | The throw time is drawn from real times and handed in |
| Receivers | The route decides when the ball arrives; the throw is that minus the flight |

**Proposal:** the route decides, the pocket can overrule. The quarterback **wants** to throw when the route is ready. A sack before then ends the play. Pressure before then makes him throw early, hold, or leave. One clock, snap = 0.

The receivers lab sprints its routes, so its quick out is thrown at about 0.5 s against a real 2.0 (round three's `SETTLE` changes routes; the clock is not yet re-measured). **The join is not worth running until the throw time by route is near real:** hitch 2.3, quick out 2.0, slant 1.9, drag 2.7, go 2.5 s.

**With version 1.9 (the choice under pressure), the pocket overrules like this:** at first pressure the quarterback picks one of four things, and the receivers must answer each.
| Choice | What the receivers lab must give |
|---|---|
| Throw early (`quick` s later) | A route that can be thrown to before its break: the hot read. **This lab has one route per play, so the early throw goes to it, ready or not** |
| Step or slide, then throw | The same route, from the new spot |
| Bail | A throwaway or a run; no route needed until the scramble drill exists |
| Holds | The planned route time, or a later one |

## What passes between them
| From | To | What, per play | Exists today? |
|---|---|---|---|
| Receivers | Pocket | `t_want`: the time he would throw with a clean pocket | Yes, as `T_throw`; the pocket takes one shared list, so it needs a time per play |
| Pocket | Receivers | `t_sack` (or none) | Yes |
| Pocket | Receivers | `t_press`: first time a rusher is on him | Yes |
| Pocket | Receivers | Quarterback `x, y` at the throw | Recorded in frames; needs an output |
| Pocket | Receivers | Nearest rusher's distance at the throw, and whether one stands in the lane | Needs an output |

**Order of a play, first join:** routes run (no defender reads needed) → `t_want` → pocket runs to `t_want` → sacked plays end → the rest are thrown from the quarterback's spot. One pass each, no step-by-step exchange, so both sims stay as they are.

## Changes each side would need
| Side | Change |
|---|---|
| Pocket | Take a throw time per play; return the quarterback's spot and nearest rusher at the throw |
| Receivers | Take the throw time and the thrower's spot; place the receiver at a real split, not at x = 0 |
| Receivers | A pressure effect on placement error: one new setting, fitted to real completion on pressured against clean throws (2023-2024), with a number held out |
| Both | Dice stay separate and drawn up front, so swapping one player still replays the same luck |

The receivers lab steps at 0.025 s and the pocket at 0.05 s. The one-pass order doesn't need them to match.

## What the first join does not do
- **One receiver, one read.** No progression, no throwaway, no scramble drill. Holding the ball because nobody is open needs four receivers first.
- **No pressure from coverage.** A covered receiver does not make the sack rate rise until the quarterback can wait on them.
- **22 players** (version 1.0's first line) needs the other routes and defenders; this is 1 receiver + 2 defenders + the 10 in the pocket.

**Pocket 1.0's timing (2026-12-30):** as frozen (30 settings), pressure at 2 to 2.5 s is about double the real rate, median 22% against 12% (`pocket_shape/RESULTS_SHAPE.md`). Until that is fixed, don't read anything from the join that rests on when pressure arrives.

## Traps
- **Counting pressure twice.** Real time to throw already includes hurried throws. If the route sets the time, the pocket must not also be fitted with the real list: refit its sack and pressure numbers after the join.
- **Hiding the join's error in settings.** Hold out sack rate by route and completion under pressure; search neither.
