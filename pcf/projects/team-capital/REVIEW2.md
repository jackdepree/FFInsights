# Team capital, second look: the strategy chat's review (2026-12-23)

The session's note is `EXPLORATION2.md`, on branch `claude/team-capital-second-look-91132e` (73f3464a), not merged. My checks: [`explore/s28_review.py`](explore/s28_review.py) and its `.txt`; the script needs that branch's `s20` to `s25` files. Where the two disagree, this page stands.

## Verdicts

| Bet | Session | After review |
|---|---|---|
| **H290** corners are the most overpaid | proposed failed | **Proposed failed**, on firmer ground |
| **I1088** steadier positions, more per dollar | failed | **Killed.** +0.13 on value, -0.68 on snaps |
| **I1089** the surprise in a deal | unclear | **Killed: couldn't see it.** The +1.4% was one lucky fit |
| **I1140** wear in the price | held, fragile | **Graduated, small and flagged.** It's how much he has played, not damage |
| **I1141** pay in seasons we hadn't looked at | held | **Graduated.** About +7%, or +3% without 2014 |
| **I1142** teams play the contract | held | **Graduated.** The reason stays open |

## What I checked

1. **H290 without the noisy number problem.** Of corners in the top quarter one season, 74% kept starting the next, and 31% of those fell to the bottom half. The other positions average the same (corner less others: -0.02 on starting, -0.07 to +0.04; -0.01 on falling, -0.07 to +0.07). Backs (50%) and interior linemen (45%) fall most.
2. **What doubling a corner's pay buys:** 11 points of snap share; the other positions average about the same (-0.4 points). On value, slightly more than average. Slopes per cap point punish positions with very large deals, so this is the fairer version. Corner is mid-pack in both.
3. **Ten refits of every small tree gain.**
   - I1089: -0.1% to +1.9% by random draw; averaged, **+0.75% (-0.3 to +1.8)**. Plain pay in its place gives +1.0% (-0.5 to +2.6). The surprise isn't better than the pay itself.
   - I1140: +1.5% to +4.1%; averaged +3.0% (0.5 to 5.4). With years in the league in the baseline, +1.7% (-0.9 to +4.2). 2023 carries it. Ridge keeps about +4% every way.
   - I1141: +5.9% to +7.6%; averaged +6.8% (4.7 to 8.9). 2014 alone is +15%; without it **+3.3% (1.4 to 5.3)**.
4. **I1142 without matching.** Holding two seasons of snaps and value, age, games, draft slot and the deal's age fixed: **+6.1 points (4.7 to 7.5)**, and +5.8 without quarterbacks, so they don't carry it.

## What the write-up missed

**Deals signed during a season.** B forecasts from last season's play, but Bradley Chubb (2022), Alim McNeill and Daniel Jones (2024) signed mid-season, after teams had seen weeks B can't. Our contract data has only the year. Those "surprises" are partly our blind spot, so don't read those names as teams knowing better. The brief needs the transactions log to date deals.

## A lead, seen after the result
Corners who **changed teams** bought less snap share per cap point than other movers (-0.023, -0.037 to -0.009); corners who stayed didn't. Now I1144, with its own test.

## Case against
- Free data sees coverage badly. H290's playing-time half is solid; its value half isn't.
- Snap share is partly the contract itself (I1142), so "a dollar buys snaps" is not the same as "a dollar buys good play".
- Our corner value could only have shown a large difference in steadiness.

## Go or no-go
- **A, pay as a second opinion: go, small.** Plain pay beside last season's snaps and value. Drop the surprise. It helps most on cheap veterans who may lose their jobs.
- **B, the contract forecaster: go, simple.** It explains 72% of a deal's size, but misses deals of 5% of the cap or more low by 2.2 points. Since the surprise added nothing, **A no longer needs B**. B stands on its own use: what a player should cost.
