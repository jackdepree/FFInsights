# Running plays, version 2.1: rules (committed before any v2.1 code or run)

2026-12-30. Asked for by the strategy session. Everything in `RULES.md` to `RULES_V2_0.md` holds unless changed here.
The linemen's push is not touched (the CEO marked "line upfield" right on all four plays answered).

## Changes, each with its own switch
| # | Rule | Where its number comes from |
|---|---|---|
| 1 | **No fall into a man in front** (`NO_HEAD_ON_FALL`), for suspected cause (a). When the tackler or lunger is downfield of the back (nearer the other goal line) as he brings him down, the gain is where the back's body is: no forward fall. From behind, the fall stays as it is. A lowered shoulder keeps its fall | no number. **Judgment**: forward progress stops against a man in front |
| 2 | **A slow back breaks fewer tackles** (`SPEED_BREAKS`), for suspected cause (b). His chance of staying up through a tackle is multiplied by his speed as a share of his top speed. Lunges and lowered shoulders are unchanged | no number: the share is read off the play. **Judgment**: that it scales in a straight line |
| 3 | **The CEO's free safety** (`CREEP`), from [`CEO_ANSWERS_V2_0.md`](CEO_ANSWERS_V2_0.md). From the handoff until the back breaks free, a deep safety doesn't attack. He moves under control toward a spot a set distance downfield of the ball: **9.5 yd** and straight over it with one deep safety; with two, **7.5 yd** for the one on the back's side and **11 yd** for the other, each **4 yd** to his side of the ball. He gives ground if the back closes. While the back is behind the line he comes no nearer the line than 1.8's 10 yards | distances: the CEO's (9-10; 7-8 and 10-12), midpoints. **Judgment**: controlled speed **0.7** of top (from 1.9), the 4 yd split, keeping the 10 yd floor, and that he tackles a back within **3 yd** of him |

**"Breaks free"** (my definition, a **judgment**): the back is past the line, and no lineman, linebacker or box
safety who is unblocked and not recovering from a missed tackle is downfield of him. Once true it stays true for the
play. Then the safeties attack as in 1.8.

G9 is **retired as a test** (its range was the strategy session's judgment); it is still printed. The gate has 16 lines.

## First: the two stuffed-run causes, apart
Seed **8410**, 3,000 plays, 2.0's rules with only that switch changed. Gap to real: box 7, 16.7 against the 2.0
share; box 8, 20.0. **A cause passes if, alone, it closes at least a third of the gap in both boxes.** If neither
does: stop and report; no third cause is tried. No strength is picked by the stuffed share, and neither rule has one.

## Then: one gate run, **seed 8212**, no fix
16 lines, then each switch alone, all three, and none (2.0), on the same plays. Linebacker fill is measured and
reported, not changed.

## Page
Six plays, **seed 8312**, none picked.

## Bets
| Bet | Odds | Middle (80% range) |
|---|---|---|
| Rule 1 alone closes a third in both boxes | 60% | box 7 +3 points (1 to 5) |
| Rule 2 alone closes a third in both boxes | 50% | box 7 +2.5 points (0.5 to 4.5) |
| Lines passed, of 16 | | 11 (9 to 13) |
| With rule 3, 5+ fails | 55% | 5+ 30% (26 to 38) |
| With rule 3, the safety tackle line fails | 85% | safeties 0.5% (0 to 2) |
