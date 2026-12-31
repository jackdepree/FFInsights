# Running lab, version 2.3: results (2026-12-30): **missed its bar, switch off**

Rules and odds: [`RULES_V2_3.md`](RULES_V2_3.md), committed before the code. The lab stays at 2.2. No gate run, page or
experiment re-run was made after the miss.

## Traces
- **Box cost:** the back reaches 5 yards on 55 / 10 / 7% of plays in boxes of 6 / 7 / 8 (real 40 / 36 / 31%). In a box
  of 6 the two linebackers stand 1.8 yd either side of center and nobody covers the play side outside them
  ([`box_v23.txt`](box_v23.txt), [`box_align_v23.txt`](box_align_v23.txt)).
- **Right guard:** not a wrong line of code. The right tackle leaves the double team and must get back inside past that
  pile to the middle linebacker; a stronger guard moves the pile faster. With the pile moving as an even block the
  cost falls from -0.66 to -0.33 yd ([`guard_v23.txt`](guard_v23.txt)). The other half is unexplained.

## The switch, `WIDE_SIX` ([`check_v23.txt`](check_v23.txt), seed 8503)
| Lab now | 2.2 | 2.3 | Real |
|---|---|---|---|
| Mean yards, box 6 / 7 / 8 | 5.94 / 2.47 / 2.11 | 2.19 / 2.47 / 2.11 | 4.86 / 4.61 / 4.26 |
| Cost of a man, 6 to 7 | 3.47 | **-0.28** | about 0.26 |
| Stuffed, box of 6 | 23.8% | **38.9%** | 14.5% |
| 5+ yards, overall | 33.1% | 15.7% | 37% |
| Median, box of 6 | 5 | 1 | 4 |

The four kept settings do the same: box 6 falls to 2.1 to 2.9 yd, below their own box of 7.

- **The box-cost bar reads "met" and that is hollow:** a negative 6-to-7 step cancels a positive 7-to-8 step.
- **The stuffed bar fails on all four kept settings.** On the lab now it "holds" only because box 6 was already outside
  the range. Both bars were written loosely; they should have asked for each step and for distance from real.
- **The trace misled me:** I checked 5+ share and not stuffed runs or yards. With wide linebackers, stuffed runs in box
  6 come from men never blocked (47% of them, was 21%), mostly the left linebacker ([`stuffed6_v23.txt`](stuffed6_v23.txt)).

## What this says about the fault
The lab's runs are nearly all or nothing on **whether every man in the box gets a blocker who can reach him**, not on
how many there are. Cover them all and the back breaks free about half the time; leave one and he almost never does.
Real boxes of 7 and 8 let a third of runs past 5 yards; the lab's let 7 to 16%. One lineup rule cannot fix that. The
missing piece is probably how one free or beaten man fails to make the play, but that is a guess, not traced.

## Bets
| Bet | Odds | Result |
|---|---|---|
| Box cost 0.8 or less, all five | 85% | Yes on paper, hollow |
| Stuffed bar holds, all five | 70% | **No** |
| 5+ fails the gate with the switch | 95% | Yes: 14 to 22% |
| Lines passed by the lab now | 9 | Not run |
| Teammate backs spread 4 points or less | 85% | Not run |
