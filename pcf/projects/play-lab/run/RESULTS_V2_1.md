# Running plays, version 2.1: results (2026-12-30)

Rules: [`RULES_V2_1.md`](RULES_V2_1.md), committed before the code; code committed before the checks and the gate.
Outputs: [`stuffed_v21.txt`](stuffed_v21.txt), [`gate_v21.txt`](gate_v21.txt), [`fill_v21.txt`](fill_v21.txt). One
gate run, seed 8212, no fix. Page: `viewer_run_v21.html` (seed 8312). 199 plays a second on 4 processes.

## The two stuffed-run causes, apart (seed 8410)
| | Stuffed 6 / 7 / 8 | Gap closed, box 7 / 8 |
|---|---|---|
| 2.0 | 11.2 / 11.2 / 13.6% | |
| Rule 1 alone: no fall into a man in front | 12.0 / 13.8 / 15.8% | 47 / 34% (passes, box 8 by a hair) |
| Rule 2 alone: a slow back breaks fewer tackles | 19.9 / 14.7 / 18.2% | 64 / 72% (passes) |

## Gate: 13 of 16
| Line | Real | Lab | |
|---|---|---|---|
| G1, G2, G5, G6, G8 (movement) | | | 5 pass |
| Stuffed, box of 6 | 14.5% | 22.3% | **fail, now too high** |
| Stuffed, box of 7 / 8 | 16.7 / 20.0% | 16.8 / 20.0% | pass / pass |
| Median, box of 6 / 7 / 8 | 4 / 3 / 3 yd | 5 / 2 / 2 | 3 pass |
| 5+ yards | 37% | 37.7% | pass |
| Tackler on 4 yd or less: linemen | 58.9% | 72.5% | **fail** |
| inside LB / corners | 21.4 / 8.0% | 24.3 / 2.8% | pass / pass |
| safeties | 11.1% | 0.4% | **fail** |

G9 is retired; it reads 2.05 yd. Aimed at, so passes are not proof. Boxes 7 and 8 landing on the real shares was not
tuned, but it is one run.

## Which rule did what (same luck)
| | Stuffed 6 / 7 / 8 | 5+ | Tacklers: linemen / safeties |
|---|---|---|---|
| None (2.0) | 10.8 / 9.2 / 12.7% | 44.2% | 68.0 / 2.0% |
| Only rule 1 | 12.2 / 11.7 / 14.8% | 43.5% | 67.8 / 2.4% |
| Only rule 2 | 20.6 / 14.1 / 17.5% | 38.1% | 72.0 / 1.2% |
| Only rule 3 (free safety) | 10.8 / 9.2 / 12.7% | 44.3% | 69.0 / 0.8% |
| All three | 22.3 / 16.8 / 20.0% | 37.7% | 72.5 / 0.4% |

- **Rule 2 overshoots in the box of 6** and pushes linemen's share of short tackles past the line. No strength was
  there to pick, and none was changed.
- **The free safety rule costs the safety-tackle line, as expected:** 1.5% without it, 0.4% with it. It does **not**
  cost the 5+ line, against my 55% guess: it moves 5+ by 0.1 points. The 5+ fall is rule 2's.

## Linebacker fill, measured, no change
First step downhill at 0.30 s; 3.2 yd deep at the handoff (lined up 4.5); 2.8 yd deep when the back crosses the line
(2.05 s), 62% of them blocked by then. The same as 2.0 to a decimal. On the play graded "too slow" (2.0 page, play 2)
they stepped at 0.35 s and were 2.1 yd deep at the line with only 33% blocked: they were on time and free, so "slow"
there was not late movement. Free data gives no real number to set beside this.

## Seen on the page's six plays
- The free safety never comes nearer than 8 yd in the part played, so the fault graded on play 5 of 2.0 is gone.
- **My "breaks free" triggers early:** on five plays it is true with the back 0.4 to 3.4 yd past the line, because no
  unblocked front man is ahead of him even with defenders beside him. It did no visible harm here (the safety starts
  about 10 yd off and the play stops at 5), but it is looser than "the ball is clearly down".
- Play 2 has five blocks beaten in under 1.5 s. A viewer may question it.

## Bets
| Bet | Odds | Result |
|---|---|---|
| Rule 1 closes a third in both | 60% | Yes: 47, 34% |
| Rule 2 closes a third in both | 50% | Yes: 64, 72% |
| Lines passed, of 16 | 11 (9 to 13) | 13 |
| With rule 3, 5+ fails | 55% | No: 37.7% |
| With rule 3, safety line fails | 85% | Yes: 0.4% |

## The case against
Rule 2 slows nothing down and draws no line at the line of scrimmage, yet moves the box of 6 by 9 points; that it
also lands boxes 7 and 8 is one judgment rule meeting two numbers, not evidence that backs break tackles this way.
