# Running plays, version 1.3: rules (committed before any v1.3 code or run)

2026-12-30. Asked for by the strategy session after the CEO graded version 1.2
([`CEO_GRADES_V1_2.md`](CEO_GRADES_V1_2.md)): the back "looks really slow". Where this is heading:
`pcf/projects/play-lab/CAUSAL_MAP.md` on `main`. Everything in `RULES.md`, `RULES_V1_1.md` and `RULES_V1_2.md`
holds unless it is changed here. **Guess** = our number.

## Changes
| # | Rule | Value | Mark |
|---|---|---|---|
| 1 | Press speed | two versions, **4.0 and 5.5 yd/s**, one switch, same luck. Nothing else differs | asked |
| 1 | Times | the "from the snap" reading of the timing answers was the strategy session's; both numbers are open again. G4 and G7 lose their limits and are reported | asked |
| 2 | Gap runs | the back looks every 0.3 s before the line, as on zone. He still commits to nothing | CEO: an open lane beats the called one |
| 2 | He knows the call | on a gap run, a free end that the puller is still coming for counts in his lane weighing as a held man. Once the puller has been beaten, he counts as free again | asked; knowledge, not a script |
| 3 | Beating a block | base chance **0.09 a second**, was 0.18. The 0.8 s floor stays | Guess |
| 4 | Blockers stay near the line | after the handoff a blocker never aims deeper than y = -2, and a free blocker does not take a man deeper than that | Guess |
| 4 | A passing lunge | a free defender the back gets past, 1.0 to 1.8 yd away and now getting farther, lunges once: brings him down 0.35 of the time, 1 yd further on; a miss costs him 1.5 s | Guess |

Leave alone: everything else, including the plant trigger, the kicked end, the mesh and the handoff.

## What was traced first (900 version 1.2 plays, seed 99)
- **Linemen in the backfield (item 3).** Of 251 cases of a front man getting 1.5 yd deep, 244 had beaten a block
  and 7 were the unblocked end. Median 1.1 s after contact. So the change is to block length.
- **Long runs (item 5).** 159 plays (18%) went 30 or more. Half had no tackle attempt at all. The deep safety's
  closest distance was median 1.9 yd, within 1.0 yd only 11% of the time. About two defenders per long run passed
  1-2 yd away without a try. Zone against a box of 6 gave 69 of the 159. The other half broke one or more tackles,
  mostly a free left linebacker (33) or the safety (18).

## Gate: eight lines, run once for each speed, 1,000 plays, **seed 8204**, no fix
G1, G2, G3, G5, G6, G8, G9 and G10, with the ranges in `RULES_V1_1.md`, unchanged.

Reported, not gated: median time to the line and to the zone plant; share reaching the line; stuffed (0 yd or
less); 10+; 30+; median and mean yards by box.

Run in 4 processes. Each play's dice come from (seed, play number), so the results are the same as in one.

## Page
Six plays, **seed 8304**, none picked, the same order of runs and boxes. Each is shown at both speeds with the
same luck, labelled only A and B, with which is which shuffled for each play (from the seed). One new button per
play: "Which back looks right: A / B / neither". The other buttons are answered for the version picked. The key
is at the end of the copied text.

## Bets
| Bet | Odds | Middle |
|---|---|---|
| I1835: at least one speed passes all eight lines | 6% | 6 of 8 (4 to 7) |
| I1836: at 5.5 yd/s the CEO picks it in more plays than 4.0 | 65% | 4 plays of 6 to 5.5 (2 to 6) |
| 30+ yard runs at most 5% (either speed) | 25% | 9% of runs (4% to 16%) |
| Share reaching the line at 5.5 yd/s above 50% | 55% | 52% (35% to 70%) |
