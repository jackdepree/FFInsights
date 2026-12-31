# Running lab, version 2.3: rules and odds (written before the code, 2026-12-30)

One switch, `WIDE_SIX`. Everything else stays at 2.2.

## The trace ([`box_v23.txt`](box_v23.txt), [`box_align_v23.txt`](box_align_v23.txt))
- The back reaches 5 yards on **55 / 10 / 7%** of plays in boxes of 6 / 7 / 8 (real 40 / 36 / 31%).
- In a box of 6 nobody touches him before 5 yards on 42% of plays; in 7 and 8 on 4%.
- **The cause is where the two linebackers line up:** 1.8 yd either side of center, against -3.0, 0 and 3.4 in a box
  of 7. The play side outside them is empty, and the back goes there. Giving the box of 6 the box of 7's outside two
  spots takes 58 / 51% (zone / gap) to 9 / 17%, level with the box of 7.
- **The guess that the men outside the box don't join was mostly wrong:** removing both deep safeties changes nothing
  before 5 yards. Bringing the second safety to 6 yd also cures the box of 6, because he then fills the same empty side.
- **The box swap changes much more than one man:** the linebackers' spots, two deep safeties to one, the slot
  defender (gone at 8), a box safety (added at 8), extra blockers (0.35 / 0.75 / 1.18 on average) and who blocks whom.

## The switch
In a box of 6 the two linebackers line up at x = -3.0 and +3.4, the box of 7's outside two. Depth, assignments and
everything else are unchanged. A judgment: a box of 6 has to cover the same width. The numbers are copied, not fitted.

## The bar
On the lab now and the four kept settings (seed 8503, 1,000 plays a box):
- **Box cost:** mean yards lost per extra man, 6 to 7 and 7 to 8 weighted 45 : 40, is **0.8 yd or less** (real 0.26).
  Both single steps are also reported.
- **Stuffed:** no box that is within 5 points of real without the switch leaves that range with it.

## What I expect to break
The lab passed the real 5+ share (37%) by adding an open box of 6 to boxes of 7 and 8 that almost never let a back
through. Closing the box of 6 should leave about 10 to 15% everywhere. That is a second fault, in boxes 7 and 8, and
this version does not try to fix it.

## The right guard: not patched
A stronger right guard costs gap runs 0.66 yd ([`guard_v23.txt`](guard_v23.txt)). The right tackle leaves the double
team and has to get back inside, past that pile, to the middle linebacker; a faster pile stops him. With the pile
moving as an even block the cost halves (-0.33). No wrong line of code was found, so no switch.

## Teammate backs (real data, 2021-2024; no 2025)
Runs as in REAL_RUNS.md. Backs with 50 or more runs for one team in one season, on teams with two or more such backs.
Success: a gain of 4 or more, as in experiment A. The true spread between teammates is the seen spread with the luck
of a finite number of runs taken out (binomial noise), with a 90% range by resampling team-seasons. Also reported for
mean yards counting no more than 5. It can't test reading against not reading (every NFL back reads); it says how big
3 yards and 34 points are beside the differences that do exist.

## Bets
| Bet | Odds |
|---|---|
| Box cost 0.8 yd or less, all five settings | 85% |
| The stuffed bar holds, all five | 70% |
| 5+ overall fails the gate (under 31%) with the switch | 95% |
| Lines passed by the lab now, of 16 | 9 (7 to 12) |
| True spread between teammate backs in success is 4 points or less | 85% |
