# Scrimmage 3: who deserves credit for a pass (VOE and WAR's design)

**Status: locked 2026-12-23.** The CEO: "We can start the scrimmage on passes first." Confidences are in. The scorer comes first; nothing here has been tested.

**The aim, in the CEO's words (2026-12-23):** "I think we should aim the next scrimmage at the architecture and transformations of voe and war. I still hold the belief that there is a path where we can truly discover differentiations between players and their responsibly to allocate credit."

## Why passes first
- **It's where our credit is weakest.** WAR gives the quarterback and the receiver the whole play each. Receivers' forward value is close to nothing (Chase 0.11 wins), and VOE's receiver value keeps only about 22% when he changes teams (F626).
- **It's where the data can see the parts:** the throw, whether it was catchable, the catch, the yards after.
- **Linemen and coverage wait.** Free data can't say who blocked or covered whom (axiom 10), and every design tried hit that wall.
- **The CEO's rookie belief is the same split:** routes earn the throw, hands make the catch, balance makes the yards after.

## What the data has
| | Years | Limit |
|---|---|---|
| Man or zone on each throw | 2018-2024 | Labels shift between 2022 and 2023: compare within a season |
| Catchable, dropped, contested | 2022-2024 | About 18,000 throws a season; the 2022 start leaves two season pairs |
| Drops and broken tackles, weekly | 2018 on | No catchable flag |
| Separation | 2016 on | Only on throws he got, five or more a game |
| Height and weight; forty | all; about 90% of combine receivers | |

Known only after the season: coverage labels. A credit built on them is a prior for next season.

## What our record says to build on
The CEO: "leverage our knowledge base of failed and successful ideas and hunches to find exploitable patterns ... and to smartly focus our resources towards incremental gains that eventually build off of each other."

| Pattern | Evidence | So here |
|---|---|---|
| **Splitting a play into stages has worked once.** What a QB does after a pressure is his; the pressure is half his | F33, F40 (movers keep 99%). It weakened on the new pressure data (F45) | Do the same to a pass: the catch chain |
| **What a receiver takes with him:** target share, depth, catch rate, yards-after-catch share. Not points a target | F1, F17, F640, F641; F626 | Build credit from the parts that travel |
| **Each rate needs its own pull toward average**, by position and role | F110, F134, F191 | One pull per stage |
| **Usage settles in weeks, efficiency takes seasons** | F120, F125 | Earning the throw leads; hands and yards after need three seasons pooled |
| **A mover's new job says as much as his old share** | F57, F115 | His new role goes in every opponent |
| **Contested catches don't repeat for receivers** | F643 | Fits the CEO's answer below; start with little receiver credit there |
| **Simple beats learned** | F47, I810, I849 | Nets only as the exploratory try |

## Already closed, so not tried again
Two-way player and team models (F652, F752). The learned credit engine and the credit policy (I810, I814). The neural nets that split credit (I845, I849). Success instead of points added (F35). A play outcome rebuilt from parts for the roster test (I446). Leverage weights (F738). Boosted trees on VOE's sums (F447).

## The tries
1. **The CEO's beliefs:** H304 (40%: skill, not body, in rookies), H305 (20%: fast and slender beats zone), H306 (30%: slender fails against man, by earning fewer throws), H307 (25%: some credit is the role's, and the replacement inherits it), and H301 again (20%: close man coverage brings the deep shot). Added 2026-12-23, before any try: H308 (an open receiver earned it, the coverage pays) and H309 (a miss to an open man is the quarterback's). Both are rules inside the catch chain, so each is tried as a version of it. Football checks first, then as inputs.
2. **Designs:** the catch chain (I1108); learned profiles (I1109, the exploratory one).
3. **Transformations:** which version of a play's result shows skill best (I1112).
4. **Plain twins:** I1110, I1111, I1113.

## Three judges, in order
1. **The fake league.** Known-truths and WAR left a made-up league where we know who is good. A design must find planted receiver and quarterback skill better than plain points a target does. It gets a second version with skill hidden in single stages, because the old one favors simple stats.
2. **Change, on unseen seasons.** The CEO's own test: two players are truly separated when their credit improves forecasts "when one of them is taken out of a play or when one of them moves to a new team or when one of them is absent".
   - **Moves (the one that decides):** receivers whose team or main quarterback changed. Does last season's credit say how he does next, and how the team he left does?
   - **Absences:** games he missed. Does his credit say how much the passing game loses?
   - **Off the field:** plays without him in games he played. Reported; it was too noisy to decide anything before (F452, H247).
   - The old team's level is held out, since a learned credit once won only by reading that (I814).
3. **Does it pay?** Beside the shipped VOE and WAR numbers, in next season's player forecast and the weekly unit forecast.

Search 2019-2022, gate 2023-2024 **plus receivers who moved in 2010-2016** (added below). The exam is 2026, once. Designs needing the catchable flag can't be searched before 2022, so they're judged apart and flagged as thin.

### What the gate can see (measured 2026-12-23, before any try)
- With 273 moves in 2023-2024, the gate passes a design four times in five only if it removes about 12% of the error. We expect about 1%. A fail there would have said almost nothing.
- **The fix:** older moves. Play-by-play names the receiver on incompletions from 2009, so moves into 2010-2016 can be scored: roughly 600, untouched by this scrimmage. (Some earlier player findings did read those seasons.) Weights come from later seasons and never from an older move being scored.
- **The gate's new rule:** the interval over both eras together is above zero, all 19 copies are beaten, and neither era points clearly the other way.
- **Done and reviewed (2026-12-23):** 744 older moves. The gate now sees about 2.2% four times in five, and a true 1% less than half the time. Random credit passes 1 time in 200. Before 2016 we don't know who was on the field, so older rates are per team dropback in games he played: close to the new measure for efficiency (0.95 for points), looser for target share (0.76).
- **One trap left:** repeating his own points a target "gains" 1%, stopped only by its direction. So that number sits in the opponent from the first try.
- **What it can't fix:** coverage and hand charting don't reach back, so H305, H306, H308 and H309 stay thin. Their football checks decide them, not the gate.
- It will still miss gains near 1%. So each result is reported as a size with its range, and a fail reads "not shown", never "nothing there".
- Judge 3 sees only about 4% (WAR weekly) and 29% (VOE sum). It is reported, and doesn't decide.

## Rules changed after scrimmage 2
- Rounds, not one wide list: four rounds of up to six tries, each written after reading the last one's misses.
- **Gains stack.** What passes a round joins the opponent, so the next round must add to it. At the end each piece is taken out once, and any that no longer helps is dropped. The gate sees the finished stack and at most three single pieces.
- Football checks may take one session's time, not the search's tries.
- The gate needs its interval above zero, all 19 copies beaten and the same direction.
- Each try is also scored on the players it touches.
- A special skill is tested on the difference (zone minus man).
- The opponent includes N27's forecast changes, once merged.
- Every graduated idea on the target that hasn't shipped is listed here before the card locks.
- What the judges can see is measured before the odds are final.

## A football check on the numbers (not a pass rule)
The CEO, on a perfect throw to a covered receiver who catches it: "I would credit most of credit to the qb because the receiver did not make it an easy throw." Every design prints its split on contested catches. A design that gives the receiver most of it gets a second look. Two more, from the CEO's next answer: on an **uncontested catch** the receiver should get most of the credit, and on an **uncatchable throw** the quarterback should take the loss and the receiver about nothing.

The CEO's names (Beckham, St. Brown, McLaurin) are descriptions and never choose a measure. Two of them ran under 4.40, so they are gifted as well as skilled.

## Odds (Claude, before any try)
- At least one design beats plain points a target in the fake league: 60%.
- At least one also beats VOE's receiver value on receivers who changed team or quarterback: 30%.
- Anything improves a shipped forecast: 12%.
- The finished stack beats the opening opponent at the gate: 25%.
