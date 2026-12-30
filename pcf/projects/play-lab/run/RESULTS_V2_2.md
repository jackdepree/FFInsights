# Running plays, version 2.2: results (2026-12-30)

Rules, trace and odds: [`RULES_V2_2.md`](RULES_V2_2.md), committed before the code. One switch, `SEES_FREE`; gate run
once on seed 8212, no tuning. Outputs: [`gate_v22.txt`](gate_v22.txt), [`away_v22.txt`](away_v22.txt),
[`away_why_v22.txt`](away_why_v22.txt), [`broke_v22.txt`](broke_v22.txt). Page: `viewer_run_v22.html` (seed 8313).

## The runaway nose tackle
He could not see the back and ran to where he last saw them: the starting spot. Now a front or box defender with no
blocker on him sees the back from the handoff.

## Gate: 13 of 16, before and after
| Line | Real | 2.1 | 2.2 |
|---|---|---|---|
| Stuffed, box of 6 | 14.5% | 22.3% fail | 21.6% **fail** |
| Stuffed, box of 7 / 8 | 16.7 / 20.0% | 16.8 / 20.0% | 19.2 / 22.3% pass |
| Median, box of 6 / 7 / 8 | 4 / 3 / 3 | 5 / 2 / 2 | 5 / 2 / 1 (box 8 **fails**) |
| 5+ yards | 37% | 37.7% | 35.0% |
| Tackler on 4 or less: linemen | 58.9% | 72.5% fail | 68.5% pass (by 0.4) |
| inside LB | 21.4% | 24.3% | 27.8% |
| safeties | 11.1% | 0.4% fail | 0.9% **fail** |

Movement lines all pass. G9 (not a test) reads 2.13 yd. 170 plays a second.

## Defenders still moving away (2,000 plays, seed 8420)
| Share of plays with such a man | Box 6 | 7 | 8 |
|---|---|---|---|
| 2.0 | 32.8% | 37.6% | 31.1% |
| 2.1 | 30.4% | 35.1% | 27.8% |
| 2.2 | 33.7% | 30.7% | 30.5% |

| Share of free men at the position | 2.1 (6 / 7 / 8) | 2.2 |
|---|---|---|
| Nose and defensive tackles | 13.1 / 7.3 / 4.8% | 9.2 / 3.5 / 2.4% |
| Ends | 0.3 / 3.0 / 1.6% | 0.6 / 2.3 / 0.9% |
| Linebackers | 11.8 / 10.2 / 8.9% | 15.1 / 10.3 / 9.9% |

**The share did not fall much.** What is left in 2.2: men still turning their momentum 58%, steering round bodies
42%. None has a target away from the back. More linebackers now see the back and chase, so more of them have to turn.
This count flags a man heading more than 90 degrees off the back; a pursuit angle or an overshoot can do that.

## The page's six plays, each checked
No man runs off the way the nose tackle did. Heading away for over 0.25 s: play 1 the right linebacker (1.65 s,
still closing, 5.7 to 2.3 yd: they overshoot), the left linebacker (0.8 s) and both safeties (giving ground, the
free safety rule); play 2 the middle linebacker (0.5 s); play 4 the left linebacker (0.55 s, aiming ahead of the
back) and both safeties; play 5 the free safety (0.3 s); plays 3 and 6 nobody.

## "Breaks free", counted only
It turns true on 26% of plays, with the back a median 0.6 yd past the line. A box defender is then within 2 yd on
61% of those (26% an unblocked one: beside or behind the back), and at some time while true on 72% (boxes 6 / 7 / 8:
47 / 95 / 89%). The rule is not changed.

## Bets
| Bet | Odds | Result |
|---|---|---|
| Moving-away plays, box 7, under 15% | 70% | **No: 30.7%** |
| Lines passed | 13 (11 to 14) | 13 |
| Stuffed box 6 still fails | 85% | Yes |
| Linemen's share still fails | 85% | No: passes by 0.4 |
| Stuffed 7 and 8 both pass | 70% | Yes |
| Breaks free with a man within 2 yd, over half | 55% | Yes: 72% |

## The case against
"A free man sees the ball" replaces a sight rule with certainty: a lineman with his back to the play finds it at
once. And the gain on the tackle line is 4 points while stuffed runs in boxes 7 and 8 moved 2.4 points further from
2.1's near-exact match.

`away_why22.py` reads the current switches; `away_why_v21.txt` was made with `SEES_FREE` not yet in the code.
