# The simulator, round two (2026-12-23)

**The CEO:** "Start round two." Round one: [`PLAN.md`](PLAN.md), its note on branch `claude/game-simulator-1c3e37`, and [`REVIEW.md`](REVIEW.md). The goal is unchanged: **realistic games**.

## What we expect
**A stunt double, coached.** Round one showed where the double gives itself away. Now fix one tell at a time and keep only the fixes that work.

## The score to beat
**Clear misses out of 40.** A measure is a clear miss when the simulator sits more than 3 luck units from the real number. A luck unit is how much the real number would wobble if the same number of real games were redrawn. On 2019-2024 round one had **25 clear misses with two teams (B) and 21 with no teams (A)**: scores 5 and 1, comebacks 0 and 0, drives 9 and 9, big plays and turnovers 5 and 5, late game 6 and 6.

- A check **passes** when it has no clear miss **and** catches its planted mistake.
- Also report the average miss in luck units, so many small misses can't hide.
- **Planted mistakes, as before:** turnovers 20% too common, leaders using 15% less clock, a good or bad day of 0.05 a play. Report which the new yardstick catches.

## Seasons, and an honest limit
Build and choose every fix on **2012-2018**. Commit, then look at 2019-2024 once. **2019-2024 isn't fresh:** round one's results there shaped this plan, so a good score there is encouraging, not proof. 2025 stays closed.

## The fixes, one at a time
Add them in this order. Keep a fix if, on 2012-2018, it cuts the clear misses or the average miss without making another check worse. A tie goes to leaving it out.

| # | Fix | Aimed at | Claude's odds it is kept |
|---|---|---|---|
| 1 | **Late plays by the exact clock** and timeouts: the last two minutes of each half and the last five of the game borrow from nearby seconds, never from earlier in the half. Kneels and spikes follow from score, clock and timeouts | late clock, drives dying at the half | 75% |
| 2 | **Recent seasons count more** in the draw, the weight chosen on 2012-2018 | punts, fourth downs, plays a drive | 65% |
| 3 | **A softer team tilt**, sized on earlier seasons so the margin's spread comes out right | margins, blowouts, 3s and 7s | 70% |
| 4 | **Offense and defense rated apart**, from each team's earlier games only, pulled toward average | totals' spread, big plays bunching | 50% |
| 5 | **A pull-back**: whatever round two's look at second halves finds (below), if fixes 1-4 leave it out | margins | 25% |

## Why do leads shrink after halftime?
Real teams that beat expectations in the first half give a little back in the second (-0.12); fake ones don't (+0.01). Split the give-back on real games, 2012-2018 then 2019-2024: the leader's offense scoring less, or the leader's defense allowing more; and within each, the calls (run share, pace) or how well the same calls work. It must recover a planted give-back.

## The pasted ideas
Once the fixes are in, measure on real games any idea aimed at a check that **still misses**, then try it as a fix by the same rule. Likely ones: I1124 (trailing late), I1129 (interceptions when trailing), I1131 (inside the own 5). List the rest with a one-line reason.

## Bets (Claude, before any run)
- **I1134:** round two gets B's clear misses on 2019-2024 to 12 or fewer. 40%; middle 14 (80% 8 to 21).
- **I1135:** most of the give-back is the leader's offense scoring less, not its defense allowing more. 55%; its share of the give-back 55% (80% 30 to 80%).

## Done looks like
`EXPLORATION2.md`: misses before and after each fix, the 40 measures (real, round one, round two), the planted mistakes, the give-back split with intervals, the ideas tried, five new fake games, what still gives them away, the case against, and a go or no-go for a build.
