# Version 1.3e (written 2026-12-30, before any 1.3e code)

From the CEO's [review of the 1.3d page](REVIEW_1.3d.md) (6 of 6 believable; quarterback moves too late on 5). **Seen when written:** everything up to that review. **Not seen:** any 1.3e number. Every number below is ours unless marked, and none is tuned.

## The changes (switches in `sim6.py`, numbers in `shape5.py`; the rest is 1.3d)
| Switch | Rule |
|---|---|
| `early` | **He moves before contact.** A man threatens him if, 0.7 s from now at the present closing speed, he would be within 2.5 yd. Counts: an unheld rusher; an edge rusher level with him (no more than 1 yd in front), where 3.5 yd is enough; a lineman being driven toward him (a rusher on the lineman, the lineman closing at 0.5 yd/s or more). After 0.3 s of threat he slides away from them (up to 1.5 yd), and steps up if the threat is a level edge man. This replaces 1.3d's crowding rule |
| `anchor` | **No drift:** unless he has left, he stays within 2 yd of the middle |
| `choose` | **He leaves less.** When threatened he first looks at three spots: step up, slide left, slide right. A spot has space if no man is within 1.5 yd of it and no unheld rusher within 3 yd (places 0.5 s ahead). He takes the roomiest. Only if none has space, after 2 s, does he leave, to the side with the fewest live rushers (tie: where the nearest is farther) |
| `shallow` | A held outside man turns at 1.5 yd behind him (was 2.5, and 2.25 for turning back), so that he passes about 2 to 3 yd behind (the CEO's figure) |
| `chase` | A rusher carried past him turns and chases from behind instead of stopping (1.3d's "out of the play"). **A stand-in until the CEO says what that man does** |

**Fault fix, no rule:** `record=False` crashed once plays finished (one per-play array was not cut down). Both ways must give identical results (test).

## Gate: one run, no fix
The seven lines of [`RULES_SHAPE3.md`](RULES_SHAPE3.md), same plays and same times, the quarterback line as in 1.3d. Reported, never tuned to: the share leaving by 4 s, and "passes behind".

## A check, not a target
The six 1.3d plays (seed 8353, same luck, held to 4.5 s) rerun under 1.3e, against the CEO's stay or leave answers. A match is staying when they said stay, or leaving to their side. 1.3d matched 2 of 6.

## The page
Seed **9461**, same draw rule: first 6 plays with an edge rusher going outside, four rushers, the gate's first setting, sacks on, **cut at 3.5 s**. Same buttons plus "If linemen, what?". Made whether or not the gate passes.

## Bets (Claude, before any 1.3e code)
| Id | Bet | Odds | Middle (80% range) |
|---|---|---|---|
| I1863 | All seven gate lines pass | 30% | 6 of 7 (5 to 7) |
| I1864 | The CEO calls 4 or more of the 6 new plays believable | 75% | 5 (3 to 6) |
| I1865 | He leaves by 4 s in 40% of gate plays or fewer (1.3d: 58%) | 70% | 30% (10 to 55%) |
| I1866 | The stay or leave check matches 4 or more of 6 | 40% | 3 (2 to 5) |
| I1867 | The CEO marks "When the QB moves: right" on 3 or more of 6 | 35% | 2 (0 to 4) |
