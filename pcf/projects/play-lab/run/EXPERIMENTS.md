# Running lab: first experiments (2026-12-30)

**Every answer here is about the lab, not about football.** The lab is frozen at 2.2.

> **Practice runs of the tool, not findings** (strategy chat, 2026-12-30). The lab's overall numbers match real ones only
> because errors in the boxes of 6, 7 and 8 cancel (5+ yards on 55 / 10 / 7% of runs, real 40 / 36 / 31%). Don't quote A
> or B until each box is right by itself.

## Plain summary
1. **The box count is badly wrong in the lab.** Mean yards fall about 2 for each extra man in the box; real runs
   fall about 0.3. No searched setting fixes it, so the lab needs a rule it doesn't have. Don't use the lab for
   anything about defenders in the box.
2. **A:** the back's choice of lane moves yards most (about 3 yd, a reading back against one who runs the called
   lane), then one man in the box (about 2, too big), then the whole line by one spread (about 0.6 to 0.8). The
   order is the same in every kept setting.
3. **B:** one great lineman or no weak one? Overall it hardly matters (0.1 to 0.25 yd toward "no weak one").
   **Which lineman** matters more: in gap runs a weak center or a weak pulling guard costs the most.
4. **The search** fits far better than the lab's own settings (score 0.85 against 2.03), but kept only **4**
   settings, not the 10 to 30 aimed for.

## The search ([`RULES_SEARCH.md`](RULES_SEARCH.md), [`search.txt`](search.txt))
300 settings of 12 guesses, 31 minutes on 4 processes.

- **Plant test passed:** the hidden setting was kept (2 kept). It pinned some guesses tightly (push, contact time,
  react) and left others loose (beat rates, wait).
- **Real targets:** best 0.85, the lab now 2.03. Stuffed runs in the best four: box 6 16 to 18%, box 7 15 to 16%,
  box 8 16 to 21% (real 14.5 / 16.7 / 20.0). Box 6 needs no rule for stuffed runs.
- **Still wrong in every kept setting:** median yards 5 / 2 / 2 by box (real 4 / 3 / 3).
- **Held out:** short tackles by linemen 61 to 74% (real 59), inside linebackers 23 to 35% (21), corners 2% (8),
  safeties 0.5 to 2.4% (11). **Yards by box slope -2.0 to -2.4 (real about -0.3): a clear fail.**
- **What the four agree on:** the back judges lanes more sharply (`NOISE` 0.23 to 0.26, now 0.35). The other 11
  guesses stay loose.
- **Against the CEO's eye:** kept settings mostly push the line harder (median 1.02, now 0.8), but on the 2.2 page
  the CEO marked two gap runs "too much" upfield. The lab's own settings are therefore **not changed**.
- Only the linemen's depth (G1, G2: pass) was checked on kept settings. Nobody has looked at their plays.

## The swap tool ([`swap.py`](swap.py))
Changes a man's strength, the back's kind or the box and replays the same dice. Tests: no change gives zero
difference on every play; a change moves no other die; a man off the field changes nothing.

## A: what moves a run's yards most? ([`exp_a.txt`](exp_a.txt))
| Step | Yards: lab now | kept, median (range) | Success (4+ yd), points |
|---|---|---|---|
| Back reads the lane, against runs the called one | 2.7 | 3.1 (2.9 to 3.1) | 34 |
| Back reads, against picks at random | 2.4 | 2.7 (2.5 to 2.8) | 27 |
| One man fewer in the box | 1.9 | 2.1 (2.0 to 2.3) | 23 |
| Whole line, one spread | 0.70 | 0.63 (0.60 to 0.84) | 8 |
| Whole line, one team spread | 0.28 | 0.28 (0.20 to 0.34) | 3 |

No pair flips between settings. Against reality, box and line **would** flip: a real extra man is worth about 0.3 yd,
less than the lab's line step.

- **The lane number is between two made-up backs.** The "called" back never cuts, even into a man. Two NFL backs both
  read.
- **What past 5 yards hides:** every run that gets there draws its gain from the same real runs, so the back's speed,
  tackle-breaking and open-field vision count for nothing.
- **What could prove it wrong:** the gap in success rate between two backs on the same team and season (2021-2024).
  If teammates differ by only a few points, the lab's back is far too strong, or NFL backs barely differ in reading.

## B: one great lineman or no weak one? ([`exp_b.txt`](exp_b.txt), [`exp_b_8602.txt`](exp_b_8602.txt))
Same total strength (two spreads), on one man or a fifth each. The second run, on fresh plays, was **added after**
seeing the first, because kept settings share plays and their agreement can't rule out luck. Only results that
appear in both count. Yards, kept median, first run / fresh run. A positive number favors the label.

| | Result | Yards |
|---|---|---|
| Great one against spread, all positions | nothing | -0.01 / -0.07 |
| Spread a loss against one weak man, all positions | slight lean to no weak one | 0.08 / 0.21 |
| Gap runs, weak center | much worse than spreading | 1.15 / 1.39 |
| Gap runs, weak pulling guard (LG) | worse than spreading | 0.61 / 0.72 |
| Gap runs, great pulling guard | better than spreading | 0.50 / 0.34 |
| Zone runs, weak playside tackle | worse than spreading | 0.42 / 0.54 |
| Zone runs, great playside tackle | better than spreading | 0.18 / 0.29 |
| Gap runs, great right guard | **worse than spreading** | -0.62 / -0.77 |

- **Suspicious:** strength on the right guard hurting gap runs looks like a fault (perhaps where a pushed man ends
  up). It is not traced. Treat B's position results as leads until it is.
- **Built in:** the chance of beating a block grows exponentially with the strength gap, which favors "no weak one".
  The search moved sizes, never that shape.
- **What could prove it wrong:** games a team's best or worst starting lineman misses, 2021-2024: the change in its
  success rate on runs, by position.

## Bets
| Bet | Odds | Result |
|---|---|---|
| Planted setting kept | 80% | Yes |
| Beats the lab now by 0.10 | 90% | Yes |
| Settings kept: 15 (5 to 30) | | No: 4 |
| A kept setting with box-6 stuffed at 19.5% or less | 75% | Yes |
| Most kept pass 3 of 4 tackler lines, safeties failing | 80% | 3 of 4 yes; safeties pass the wide line in 3 of 4 |
| Slope between -0.6 and 0 | 60% | No: -2.0 to -2.4 |
| A: line is the biggest step | 75% | No: the lane |
| A: lane beats a box man | 55% | Yes |
| A: a box man costs 0.1 to 0.6 yd | 60% | No: about 2 |
| A: some pair flips | 70% | No |
| B: weak one hurts more than great one helps | 80% | Yes, slightly |
| B: some position where one great man beats spreading | 65% | Yes |
| B: zone playside matters more than backside | 70% | Partly: clear for the weak tackle only |

## After these: version 2.3 tried to fix the box count and missed
See [`RESULTS_V2_3.md`](RESULTS_V2_3.md). The cause of the box-6 cliff was found (narrow linebackers), but widening
them made the box of 6 worse than the box of 7. The switch is off; experiments A and B above still describe the lab.
The box count remains unusable.

## Version 2.4 and the real teammate check
See [`RESULTS_V2_4.md`](RESULTS_V2_4.md). A miss chance can get boxes of 7 and 8 right but not the box of 6, so the lab
stays at 2.2. Real teammate backs differ by about 1 point of success rate (at most 3), against about 34 between
experiment A's reading and called-lane backs.

## The last round (2.5) and what the lab is for now
2.5 stopped at its planted check and nothing came near the bars ([`RESULTS_V2_5.md`](RESULTS_V2_5.md)). The lab stays at
2.2. What it can and can't be asked: [`LAB_USE.md`](LAB_USE.md).
