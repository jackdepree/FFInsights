# Running plays, version 1.1: results

**This page was not shown to the CEO** (2026-12-30): four of its six runs went 30 yards or more.

2026-12-30. Rules and gate: [`RULES_V1_1.md`](RULES_V1_1.md), committed before the code. Output:
[`gate_v11.txt`](gate_v11.txt). Page: [`viewer_run_v11.html`](viewer_run_v11.html) (six plays, seed 8302, none
picked). Positions: [`positions_v11.txt`](positions_v11.txt). Version 1's results ([`RESULTS.md`](RESULTS.md))
stand as they were.

The timing, fill and blocking answers used here were **supplied by the CEO, not measured in our data**. The
"2.8 to 3.2 s to cross the line" is read as from the snap. That is the strategy session's reading, not the CEO's.

## In short
The handoff and the blocking now look closer to the answers. The runs still break too often: **36% go 30 yards
or more** (version 1: 42%). The main cause is that linebackers and the deep safety lose sight of the back behind
the line and stand still.

## Gate (run once, 1,000 plays, seed 8202): 6 of 10
| Line | Measured | Needs | Result |
|---|---|---|---|
| G1 linemen depth at 1.0 s | 0.47 yd | -0.2 to 1.5 | pass |
| G2 linemen depth at 2.0 s | 1.66 yd | 0.5 to 3.5 | pass |
| G3 linebacker starts to fill, median | never, in most plays (99 = did not happen) | 0.35 to 0.9 s | **fail** |
| G4 back reaches the line, median | 3.10 s | 2.8 to 3.2 | pass (63% of runs reach it) |
| G5 men over top speed | 0 | 0 | pass |
| G6 plays with a jammed free defender | 5.1% | at most 5% | **fail** |
| G7 zone: back plants, median | 2.55 s | 2.75 to 3.0 | **fail** |
| G8 front-side linemen moved back | 2.09 yd | 1 to 3 | pass |
| G9 climber meets linebacker | 3.51 yd deep | 3 to 5 | pass |
| G10 runs of 30 yards or more | 35.9% | at most 5% | **fail** |

- G3 is version 1's line, and version 1.1's own rule (linebackers hold at 3.5 yd until the back is near the
  line) works against it. We wrote both. The line stays as committed.
- G7: the triggers to plant (a free defender within 2 yd, or 1.5 yd from the line) fire early.
- The doubled tackle moved a median 2.19 yd (answer: 1.5 to 2). Not gated.

## What the back chose, against the CEO's order
He chooses from what he sees; nothing is scripted by run type.

| Run | Plays | n | Front side | Cut back | Shoulder | Bounce |
|---|---|---|---|---|---|---|
| Zone | a linebacker fills the hole | 182 | 52% | 24% | 13% | 10% |
| Zone | all | 500 | 46% | 25% | 10% | 19% |
| Gap | a linebacker fills the hole | 46 | 24% | 52% | 20% | 4% |
| Gap | all | 500 | 16% | 70% | 12% | 1% |

- **Zone, hole filled:** cut back is the most common of the three answers, as supplied. But he stays front side
  half the time.
- **Gap, hole filled:** he cuts back far more than he lowers his shoulder. **This is the reverse of the answer.**
- **Bounce** is last when the hole is filled, as supplied. Over all zone runs it is 19%.
- "Cut back" means crossing more than 1.5 yd inside the called aim. The gap aim is 3.8 yd wide of center, so
  almost any inside path counts, and the gap share is overstated.
- Not measured: the yards the shoulder saves, or how often a bounce works.

## Three simple backs (seed 8401, lab yards, not NFL yards)
| Back | Mean | Median | Stuffed | 4+ | 10+ |
|---|---|---|---|---|---|
| Smart | 12.14 | 2.92 | 33% | 46% | 40% |
| Called hole | 6.47 | 1.51 | 37% | 28% | 20% |
| Random | 7.20 | 1.83 | 36% | 32% | 23% |
| Sees everything | 13.60 | 4.55 | 30% | 52% | 45% |

The smart back is 77% of the way from random to sees everything. Most of the gap in the means is long runs.

## Changes and departures
- **He presses at 2.75 yd/s, not 75-80% of top speed.** At 75-80% he would reach the line near 1.9 s, so the
  two answers cannot both hold here. The page says so.
- **One bug fixed before the gate run:** after a climbing lineman was beaten by his linebacker, the climb rule
  pulled him off any new man on every 0.05 s step. Each lineman now climbs once. Version 1 had the same bug.
- The kicked end wakes on the back's real distance, not on what he sees.

## What looks wrong (from the positions)
1. **Defenders who cannot see the back stand still.** Linebackers sit at 3.5 yd and the safety at 8 yd, near
   the middle, from 1.5 to 3.0 s. When the back comes out, they start from a stop.
2. **A block can be lost almost at once.** In play 5 the defensive tackle beats his man at 0.2 s and makes the
   tackle 2.2 yd behind the line.
3. **Gap runs go inside, not behind the puller.** Play 2 crosses left of center on a run called right.
4. **Some blocks drive men very far.** The left end in play 3 is 4 yd downfield by 3.0 s (backside, so not in
   G8).
5. **A lineman drifts into the backfield locked on a man** (play 1: left tackle and nose tackle 3 yd behind the
   line at 3.0 s).

## Questions for the CEO
1. At the snap, what does a linebacker do when he cannot see the ball: hold, or follow the linemen's blocks and
   go?
2. On a gap run with the hole filled, does the back keep behind the puller and hit it, even with a cutback open?
3. When the kicked end is about to be blocked: charge upfield, or stay at the line and squeeze?
