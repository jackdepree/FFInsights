# H416 on the same drive

2026-12-29. Rules written first ([`RULES.md`](RULES.md)), **after** the first H416 results (the halves test) had been seen. The CEO asked: "Yes, can you please test Hunch 416 on the same drive?" 2016-2024 regular season.

**Closed by the CEO, 2026-12-29: H416 is unclear.** They meant "A good running team", not one good run, so the "held" proposed below stands only for a run on the same downs. The team-level test is I1679.

## In plain words

**On the same set of downs, a good run helps the next pass almost entirely by making it shorter.** Take a first- or second-down run that did not gain the first down. For every 6 yards better than usual it did (one SD), the next dropback in that series moved the chains about **20 points more often** (of 100 dropbacks). About 19 of those 20 come from the shorter distance. Play action adds about 0.2 of a point and men in the box about 0.03.

So the CEO's main point holds, by a mile. The two small ones are both next to nothing, and **box is the smaller of them**, not the bigger. Claude proposes **held** for H416 on the same drive; the halves test (does it carry over to the second half) stays unclear.

This is arithmetic in large part: a longer run leaves fewer yards to go. The news is how little else there is.

## Claims

Units: percentage points of dropbacks that gain a first down or touchdown, per SD of the run result. 90% intervals.

| Claim | 2022-2024 | 2016-2024 | Verdict |
|---|---|---|---|
| Total, same series | +20.6 (19.2 to 21.9) | +19.6 (18.8 to 20.3) | |
| Through the shorter distance | +19.5 (19.2 to 19.7) | +19.3 (19.1 to 19.5) | **Most by far: held** |
| Through extra men in the box | can't see it | +0.03 (0.02 to 0.05) | Above zero, tiny |
| Through play action | +0.20 (0.13 to 0.27) | no charting | **Almost nothing: held** |
| Box bigger than play action (the claim's order) | | box +0.03 against play action +0.20, on different seasons | **Not shown** |
| Everything else (I1723) | +0.9 (−0.4 to +2.3), box inside it | +0.2 (−0.5 to +1.0), play action inside it | No clear extra |
| Next series: box | | 0.00 (−0.01 to +0.01) | Nothing carries |
| Next series: play action | −0.03 (−0.11 to +0.06) | | Nothing carries |
| Next series: total | can't see it | can't see it | Closed |

On third downs alone the total is +15 to +16.5 and the distance part +14.6 to +15.

## How it was checked

- **Planted first** ([`plant.csv`](plant.csv), 200 draws): total, distance and play action found 100% in the same series; box found 100% on 2016-2024 and **0% on 2022-2024** (one more man is worth −0.06 ± 0.4 points on a dropback in those seasons, so there is nothing to multiply by). Next series: total found 26% to 49% (closed), box 100% (2016-2024), play action 98%. Nothing planted: false alarms 0% to 14% against a nominal 10%.
- **Separate code** ([`rebuild.py`](rebuild.py)): total 19.57 and 20.55, distance 19.30 and 19.45, box 0.033, play action 0.199. Same.
- **Zero check** (a dropback from an earlier series of the same drive against this run): should read zero, reads **+0.8 (0.2 to 1.3)** on 2022-2024 and +0.45 (0.07 to 0.8) on 2016-2024. So "goes with". It is 2% to 4% of the total, but as large as anything left after distance. Next series' check: zero.
- **Holding down and distance matters for box and play action.** Without it: box +0.19, play action +0.55. Both still small.

## The case against

- **The dropbacks we see are the ones the coach chose.** Among runs short of the sticks, the worst third got a later dropback 86% of the time and the best third 55% (short yardage: teams run again). The worst case for that gap (Lee bounds, longer against shorter than the median run) runs from **−1 to +40 points** per SD against +15 seen: at the extreme, the total could be nothing. That takes the unthrown short-yardage passes to be far worse than thrown ones, which football doesn't suggest, but the data can't rule it out.
- The distance part is close to arithmetic. It was never in doubt; only its size against the others was a finding.
- Box and play action are **how often and how many**, priced at their average worth. A run game could make each fake work better without more fakes; this design puts that in "everything else", which is about zero.
- A charted man in the box is a count at the snap, not a defense's intent.

## A great run game as past weeks (beside, not deciding)

Offenses whose designed runs were better in the season's earlier games moved the chains a little more per dropback: +0.9 (0.5 to 1.3) per SD on 2022-2024, +0.66 (0.43 to 0.88) on 2016-2024. **None of it through distance** (−0.16 and −0.06), box +0.02, play action +0.04. It reads as better offenses being better, held only for the earlier pass rate. The opponent's passing, which should read zero, read −0.34 (−0.59 to −0.09) on 2016-2024.

The next series with every anchor counted, however the drive survived (selected by what followed): total +0.26 (−0.17 to +0.68) on 2016-2024.

## Claude's odds against what happened

| Bet | Said | Got |
|---|---|---|
| CEO's whole claim as worded | 20% | Met the written rule: **too low** |
| Distance largest by 3x | 95% | Yes, about 100x |
| Same-series total and distance | +6 (3.5 to 8 and 4 to 7.5) | +20 and +19: **far outside** |
| Box; play action | +0.1; 0.0 (−0.1 to +0.2) | +0.03; +0.20, at the edge |
| Past-weeks total | +0.4 (−0.5 to +1.4) | +0.7 to +0.9, inside |
| Next series about zero | 45% | Can't see it |

The written rule for "holds" did not ask for box to be above play action, though the CEO's words imply it. It should have.

## What I'd doubt

The size of the total, not the order. The selection above and the small non-zero check both act on the total; neither could turn a 19-point distance part and two parts under a quarter of a point around.

## Files

[`sd.py`](sd.py) rows and estimator · [`plant.py`](plant.py) · [`open_sd.py`](open_sd.py) ([`open.log`](open.log), [`open.csv`](open.csv)) · [`rebuild.py`](rebuild.py) ([`rebuild.log`](rebuild.log)).
