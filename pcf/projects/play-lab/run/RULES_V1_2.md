# Running plays, version 1.2: rules (committed before any v1.2 code or run)

2026-12-30. One round for a known fault: in version 1.1, linebackers and the safety stood still when they could
not see the back. Version 1.1's 6 of 10 stands as recorded, and its page was **not shown to the CEO**. Everything
in [`RULES.md`](RULES.md) and [`RULES_V1_1.md`](RULES_V1_1.md) holds unless it is changed here. These changes
were asked for by the strategy session. **Guess** = our number.

## Changes
| # | Rule | Value | Mark |
|---|---|---|---|
| 1 | A linebacker or down safety who cannot see the back | after his read, he steps with the average sideways speed of the linemen he can see (same line-of-sight test), which keeps his spacing, and closes toward the line at 1.5 yd/s, no closer than y = 1 | speeds Guess |
| 1 | The back shows to a man who could not see him | he keeps that step for 0.25 s, then attacks from it | Guess |
| 1 | One switch | `BLIND = "flow"`; `"hold"` makes him stand still instead. The question is with the CEO | |
| 2 | Deep safety after the handoff | always sees the back. Runs to the interception point (so he stays in front) at 75% of top speed, flat out within 6 yd of the back or once the back is past the line. He can miss, as anyone can | Guess |
| 3 | Version 1.1's "hold at 3.5 yd until the back is near the line" | **removed**. A linebacker who sees the back runs to his x (read with the blocks, as in 1.1) at y = 1 at 75% of top speed; he chases within 6 yd or once the back is past the line | version 1's fill |
| 4 | Beating a block | the chance starts only after **0.8 s** of contact (from the first blocker who got hold) | Guess |
| 5 | "Cut back" on a gap run, reported only | the back crosses the line more than 2.5 yd inside the puller, where the puller is at that moment (the end's spot, x = 3.9, if he has not pulled). Zone is unchanged: more than 1.5 yd inside the aim | ours |

**Item 4, the cause.** The time a block lasts is drawn at random with no floor. In the play we traced the draw
was 0.018, so the right guard lost his man one step after touching him, at 0.2 s. On 600 version 1.1 plays
(seed 99), 349 of 1,665 beaten blocks were lost within 0.5 s of contact.

**Item 5, not changed.** The lane behind the puller is in the back's list (his x + 1.25 and + 2.5, and the aim).
At the handoff the end to be kicked is still unblocked, and he is the man who limits the called lane in 299 of
300 plays (seed 99). The back sees him and cannot foresee the puller's block. It is a crude read, not a missing
lane, so it stays.

Not touched: press speed, plant trigger, the kicked end.

## Gate (run once, 1,000 plays, **seed 8203**, smart back)
The same ten lines and ranges as `RULES_V1_1.md`. No fix after the run.

Reported, not gated: the choices by run type; the share of defender-plays with an unblocked defender under
0.5 yd/s for more than 1 s in a row; median yards by box of 6, 7 and 8 (expected to fall as the box grows).

The three simple backs: seed 8401, 1,000 plays, as before. I1831 is read again.

Page: six plays, **seed 8303**, none picked, the same order of runs and boxes. If more than one goes 30 yards or
more, the page is still made and that is said first.

## Bets
| Bet | Odds | Middle |
|---|---|---|
| I1834: v1.2 passes all ten gate lines | 8% | 7 of 10 (5 to 8) |
| G10 alone passes (runs of 30+ at most 5%) | 30% | 10% of runs (3% to 22%) |
| I1831 still holds (the smart back lands between random and sees everything) | 85% | share 0.6 (0.3 to 0.85) |
