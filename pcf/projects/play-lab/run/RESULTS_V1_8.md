# Running plays, version 1.8: results (2026-12-30)

Rules: [`RULES_V1_8.md`](RULES_V1_8.md) and trace [`TRACE_V1_8.md`](TRACE_V1_8.md), committed before the gate code;
code committed before the gate. The gate ran once, seed 8209, with no fix after it. Full output:
[`gate_v18.txt`](gate_v18.txt). Page: `viewer_run_v18.html`. Real numbers: `../REAL_RUNS.md` on main (2021-2024).

## Gate: 11 of 17. 30+ is 9.6%, so the page is not offered for grading
| Line | Real | Lab | |
|---|---|---|---|
| G1, G2, G5, G6, G8 (movement) | | | 5 pass |
| G9 climber meets linebacker, depth | 3 to 5 yd | 2.0 | **fail** |
| Stuffed, box of 6 / 7 / 8 | 14.5 / 16.7 / 20.0% | 10.2 / 12.7 / 14.8% | pass / pass / **fail** |
| Median, box of 6 / 7 / 8 | 4 / 3 / 3 yd | 7 / 3 / 2 | **fail** / pass / pass |
| 5+ yards | 37% | 44.1% | **fail** |
| 10+ yards | 11.5% | 12.0% | pass |
| 30+ yards | 1.2% | 9.6% | **fail** |
| After 5 yd, down within 5 more | 69% | 72% | pass |
| After 10 yd, down within 5 more | 55% | 13.5% | **fail** |

**These lines were aimed at, so passing them is not proof the lab is right.**

## Which rule did what (same 3,000 plays, same luck)
| | Median 6 / 7 / 8 | 5+ | 30+ | Down within 5, from 5 | from 10 |
|---|---|---|---|---|---|
| All on | 7 / 3 / 2 | 44.1% | 9.6% | 72% | 13.5% |
| 1 off: last line | 3 / 3 / 2 | 21.0% | 6.8% | 64% | 6.9% |
| 2 off: come off the block | 7 / 3 / 3 | 53.6% | 14.7% | 66% | 11.2% |
| Both off (1.7) | 3 / 3 / 2 | 28.3% | 11.0% | 54% | 7.5% |

- **Rule 2 does what it was written for:** 30+ falls 4.6 points (95%: 3.8 to 5.5) and backs past 5 are caught sooner.
- **Rule 1 does not.** It gives middle gains back (5+ from 21% to 44%) but adds 2.3 points of 30+ (95%: 1.2 to 3.4),
  and pushes the box-of-six median to 7 against a real 4. Safeties now make none of the tackles on gains of 4 or
  less (real 10 to 13%) and 64% on gains of 5 to 9 (real 23%). The safety moved from second linebacker to the only
  man at 5 to 9 yards.
- **The third layer is still missing.** From 10 yards the lab's back is down within 5 more 13.5% of the time (55%).

## Bets
| Bet | Odds | Result |
|---|---|---|
| Lines passed, of 17 | middle 11 (9 to 13) | 11 |
| I1853: 30+ under 4% | 15% | No: 9.6% |
| I1854: after 5, down within 5 more, passes | 65% | Yes: 72% |
| I1855: after 10, down within 5 more, passes | 15% | No: 13.5% |
| I1856: safeties under 25% of tackles on gains of 1-2 | 70% | Yes: 0% (below my 7 to 28% range) |

## The case against
Rule 1 holds the safety on a spot with no look at the play until the back crosses the line, which no safety does.
It was chosen from a trace of runs that had already gone 30, and it traded one wrong shape for another.
