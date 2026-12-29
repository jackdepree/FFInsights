# Sharing a pass: the challenge to the design (2026-12-28)

On `DESIGN.md` at commit 037479b8. Code, counts and published numbers only; nothing compared, nothing planted. The designer's counts script reruns and matches. Sizes marked "rough" are arithmetic, not tests.

## What is right
- Both schemes are scored on the same next-season plays. That removes the worst hole in the plan's bar.
- A swap slope is not treated as a share, and the plan's "about 1" sum check is replaced. Agreed.
- A is priced first and B second, which is the order the play happens in. A and B add to the play by construction.
- The design says the test cannot judge the design share, and that placement cannot be seen. Both true.
- I1627 uses raw yards after the catch, not "over expected", which would have hidden the depth path.
- A replacement level comes with the sharing. It has to.

## Objections, worst first

### 1. MUST FIX: the plant is easier than the real thing
- **Wrong:** section 6 plants part A at passer 55, receiver 25 (the passer has 69% of the two). Section 8 expects **53%**. The lopsided truth is further from half, so it is found more often. Each player also keeps one fixed effect for nine seasons, and shuffled noise loses the clustering by game and team.
- **How big:** it can turn a test with about 1 chance in 4 into one that "passes its plant". Rough: with 1,680 new pairs (fewer once weighted by targets), the smallest gain seen 60% of the time is about **0.9% to 1.4%**. Expected is 0.3% to 0.5%.
- **Smallest change:** plant section 8's middles (A 53, receiver 75 in B). Let each player's effect drift by season so planted values repeat like the real ones. Shuffle noise in whole team-games.

### 2. MUST FIX: a win can be a forecasting weight, not a share
- **Wrong:** one slope on (passer + receiver) leaves the learned shares to set how much the passer's history counts against the receiver's. The best such weight is not the share of credit: it depends on how reliable each history is, and a passer's holds far more targets. VOE's shrink strengths (200, 60) were never fit for this.
- **How big:** the whole verdict. Correct shares could lose, and wrong ones could win by patching the shrink.
- **Smallest change:** add one rung: half each with **two slopes** (`a + Lq x passer + Lr x receiver`). Call the shares learned only if they beat both. Beating the one-slope half but not this one means "weigh the passer's history differently", which needs no sharing.

### 3. MUST FIX: the share fit hands the team to the players
- **Wrong:** the fit has passer, receiver and **team-season**. Anything about a team that lasts (the play-caller, the scheme) is not a team-season quirk, so it lands on whoever stayed there. 146 of 288 team-seasons have one passer on 90%+ of targets. 211 of 325 passers, with 34.5% of targets, only ever played for one team (receivers: 964 of 1,515, 35%).
- **How big:** unknown, possibly most of the design share. It pushes the design share down and the passer's up. A passer who absorbs a lasting team effect also forecasts same-team plays better, so it can help "win" the test.
- **Smallest change:** add a play-caller effect (or a lasting team effect) beside team-season. **Before reading any share, plant** a lasting design effect on the real who-threw-to-whom map and see whether the fit gives it back. If it doesn't, publish no learned design share.
- **Say in the rules:** shares come from the fitted variance parts (as in REML), **not** from the spread of the shrunk player values. Shrunk values spread less where plays are fewer, which would favour the passer. Say whether a player's effect is one number or one per season.

Few-target players are a smaller matter if that is done: receivers under 50 targets are 886 people but 7% of targets.

### 4. MUST FIX: the causal designs should not be a gate
- **Wrong:** a real slope outside the simulated 90% range "holds the scheme back until explained". The simulation has no backup game plan, hurt linemen or coverage shift, so real slopes can fall outside for those reasons. There is no rule for what "explained" means.
- **How big (rough):** if a predicted slope is wrong by 0.35, the passer design catches it about 55% of the time, the receiver design about 35%. With a correct scheme, each check still fails 10% of the time; over four checks, up to 1 in 3.
- So it **can** fail, but it mostly cannot tell why.
- **Smallest change:** report the real slope beside the predicted range. It blocks nothing.

### 5. MUST FIX: H405 and H406 could be scored on nothing
The CEO has now given 25% and 40%.
- **H405:** refit on 1,501 contested deep throws. Each receiver has a handful, and contested catch rate does not repeat (F643). The likely result is a receiver spread of zero, which makes the passer's share of the two 100% and reads as **held**. Fix: "can't see it" if either spread's range includes zero, or if a planted 55/45 is not told from 50/50. I expect neither. No fairer version can be seen: all 20+ yard throws (18,478 targets) drops the tight coverage, so it is a plain twin, not the claim.
- **H406:** "snaps 50+ yards from the end zone" is **45,845 of 78,575** short catches, not the long ones. Only 298 of them gain 40+. Fix: drop the stand-in. Read the order on all short catches and call it the plain twin. "A long way" and 65/20/15 are untested.
- The order is read with no range. Require one. Objection 3 also leans this reading against the CEO's claim, by shrinking the design share.

### 6. SHOULD FIX: the average targeted pass is split by spread
- **Wrong:** a targeted pass averages well above zero (published 2021-2024: +18,499 points on 55,149 receiver and tight end targets). Multiplying the whole value by a share, then shrinking toward zero, splits that level by how much players differ, which says nothing about who earned it.
- **How big:** about +0.3 a target (all positions not checked). It moves boards, and can move the test, by shrink strength rather than by attribution.
- **Smallest change:** take off the season's targeted-pass average first, share and shrink what is left, and keep the average as its own stated line.

### 7. SHOULD FIX: two tilts in the A and B split
- **B is priced at the expected yards.** The price at the average yards is not the average price, so B need not average zero. Fix: centre B by depth band on earlier seasons and move the difference to A. Fit the price model once for both parts; don't subtract a refit from the cached `sresid`.
- **The first down.** 21,016 of 104,092 completions earn it after the catch, and the whole step goes to B, the receiver-leaning part. Check the other order: keep the first-down flag as it stood at the catch point inside B, and leave the step in A. Report shares both ways; if they differ by 0.10 or more, the rules must pick one.
- A lost fumble after a catch is priced as a kept catch (620 plays), so B credits the receiver.

### 8. SHOULD FIX: what "new pair" and the range mean
- "Not together last season" still allows shared plays two or three seasons back, inside the pooled history. Use: never together in the pooled seasons.
- Fit `a` and `L` on earlier **new** pairs. Returning pairs count the same plays in both histories.
- Resample teams, not passers: pairs share receivers and teams too.
- Choosing new pairs is otherwise fair: both schemes get the same plays. It leaves out rookies, so the result says nothing about them.

### 9. SHOULD FIX: positions
Backs, tight ends and receivers are targeted at different depths. Without a position average in the fit, the gap between positions reads as receivers differing, and raises the receiver's share.

### Notes
- The test uses targeted plays only, but shipped passer values keep sacks whole. Also print the gain with the value as it would ship.
- The replacement rule also changes backs' runs. That is outside this job; say so or leave runs as they are.
- I1625's and I1650's plants shuffle parts across the team-season, which removes receiver effects and game clustering, so their power is overstated too.

## The causal ideas: what each is still good for
| Idea | Keep as | Note |
|---|---|---|
| I1625 | A reading: do backups' receivers lose what the shares predict? Catches gross errors only | Rough slope error 0.2 |
| I1626 | The same for the receiver | **Better than I said** (below). Rough error 0.3; it may well pass its plant |
| I1627 | A description of what the passer's after-catch share is made of | No gate |
| I1650 | A check on I1625 with the plan and opponent held. Sign only | Require 5+ dropbacks **before** the exit too |
| I1661 (mine) | **Close: the same event as I1650.** Keep I1650, with its health filter | |
| I1660 (mine) | **Close into the share fit.** It adds only one line: report each spread in points a play, so "a typical swap moves this much" can be read | |

## The designer's four questions
1. **Forecast of pair plays?** Yes. It is the one fixed target. Add objection 2's rung.
2. **Design share on the variance fit alone?** Only if the plant in objection 3 gives it back, and marked "not tested by any forecast". Otherwise print the passer-to-receiver split and leave design as unmeasured.
3. **Interceptions?** Share them like other throws. All to the passer makes receivers look better by construction. Print it as a side line.
4. **The sum rule?** Agreed, report it only. Don't replace it with a gate (objection 4).

## Counts that disagreed
| Count | Use | Why |
|---|---|---|
| Passer exits: 311 (mine) or 116 | **116** | Mine had no injury filter: an upper bound. Add the 5-before floor, which will lower it |
| Passer health absences | **The design's**: report Out or Doubtful, or a reserve list (322 of 662 missed games) | I suggested counting all inactives, which includes healthy ones |
| Receiver absences: 348 (mine) or 1,062 | **1,062** | Mine dropped season-ending injuries and used the full season's target share, which looks ahead |

**My correction:** with three times the games, `TRAPS.md`'s receiver error falls from 0.5 to about 0.3, and the sum's from ±1.1 to about ±0.7. T3 was too strong. The sum is loose, not useless, and I1626 is not hopeless.

## If only two tests could run
1. **The share fit, plant first** (objection 3): does it give back a passer, receiver and design split we put there, with a lasting team effect present? Then the real shares, with ranges. Nothing else can speak to the third part.
2. **The deciding test, with the two-slope rung and the honest plant.** If it can't see the expected gain, say so and ship half each.

The rest would be readings beside an answer they can't change.

## Rebuild of the opened numbers (2026-12-28)

**What counts as agreeing, written before any number was computed:** each share within 0.05;
throw depth within 0.1 yards; screens and first reads within 0.5 points; each correlation change
within 0.01 with the same sign. A miss is traced before it is called wrong. Own code, written from
RULES.md, DESIGN.md and explore/READINGS.md; no script in explore/ is imported or copied.

Passer / receiver / design. "Mine, their flag" sets the first down at expected yards as they did:
only if the catch point reached the line. "Mine, first try" sets it from catch point plus expected
yards, which is how DESIGN.md words it ("the flag set from each"). READINGS.md records neither.

| Stage 1, 2016-2024 | Theirs | Mine, their flag | Agrees? | Mine, first try |
|---|---|---|---|---|
| Throw and catch | .52 / .38 / .10 | .50 / .40 / .10 | yes | .43 / .46 / .12 |
| After the catch | .16 / .81 / .03 | .20 / .77 / .03 | yes (.04) | .25 / .67 / .08 |
| After catch, step in the throw part | .22 / .68 / .11 | .22 / .69 / .10 | yes | .19 / .70 / .11 |

- **The miss was traced to the flag.** Depth bands (0-4, 5-9 against 0-9) move nothing over .003.
- **Their reading is the better one** of RULES' "the first down goes with the after-catch part".
  But under the other, **the passer drops below the receiver on throw and catch.** The table is
  firmer on "half each for now" than on who gets more.
- **"Learned shares can't ship" holds under both, through the test windows.** With their flag, my
  all-season move is only .08 (theirs .13), but the 2016-2020 window moves .14. With the other flag,
  moves reach .22.

| H407, backup less usual (90%, teams / whole absences) | Theirs | Mine | Agrees? |
|---|---|---|---|
| Throw depth, yards | -0.61 (-0.86, -0.39), 103 | -0.58 (-0.84, -0.34 / -0.84, -0.32), 104 | yes |
| Screens, points | +0.5 (-0.8, +1.9), 39 | +0.3 (-0.8, +1.7 / -1.0, +1.7), 40 | yes |
| First reads, points | +2.3 (-0.1, +4.7), 39 | +2.6 (+0.4, +4.9 / +0.2, +5.0), 40 | yes (.3) |

- **Throw depth still clears zero** resampling whole absences (team-seasons). Ranges barely widen.
- **First reads are on the line.** I adjust the situation with boosted trees, they with a straight
  fit on bands; mine clears zero and theirs doesn't. Screens aren't shown either way, so the verdict ("unclear") stands. Don't say first reads showed nothing.

| Receivers, change in carry | Theirs | Mine | Agrees? |
|---|---|---|---|
| Drops, team to team / game to game | +.005 / -.006 | +.006 / -.006 | yes |
| Fumbles, team to team / game to game | +.027 / -.018 | +.026 / -.018 | yes |

- Mine match on moves too (121; 335 against 336) once windows are lined up. **Two window notes:**
  "Drops (2022-2024)" game to game uses 2023-24 only (with 2022: -.007). Fumbles count moves from 2018 to 2019 on. On all of 2016-2024 the fumble rule's team-to-team range clears zero (+.003 to
  +.051) while game to game gets worse (-.022); READINGS 21 rules that window out.

**What RESULTS.md should add or soften** (read 2026-12-28, uncommitted):
1. **Must add:** the flag choice, in RESULTS and READINGS, with the first-try row above.
2. "No forecast of this kind can see the difference" holds **at the planted sizes**, not any size.
3. H407: "only the shorter throws are shown" is right by its rule; add that first reads are close.
The rest of the numbers bear it out. Stage 2 and every closed answer stayed closed;
I did not check their planted tests. Own code and my own price fit; 2025 not read in any number.
