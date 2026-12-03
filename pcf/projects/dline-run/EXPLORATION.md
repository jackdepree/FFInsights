# dline-run: the exploration

> **Status:** explored 2026-12-02/03 (the CEO: "Yes you may start the exploration"; all three methods). Discovery only, designed runs 2016-2024 (113,757 runs: regular-season rushes with a direction, no scrambles or kneels); the 2025 vault untouched. Three looks in `explore/`, each a script with its output. Every script reran to the same output. The pass rules are in `BRIEF.md`, committed (18d1709) before any test; one check was added after seeing results, and is marked where it appears.
>
> **GO by the rule** (there's signal: a front's stuff rate, its success over expected and its shape of outcomes all repeat, and each adds a little). **But the CEO's frame mostly fails:** the categories by down don't repeat, the interactions add nothing, and the roles toward the run's spot point the CEO's way only by the labels, and too small to pay. Proposed verdicts: H172, H173 and H174 failed (H174 real in part); I434 and I435 killed.

## What we expect (the frame): a goalkeeper behind a back four

What matched, one line each:
- **Yards over expected repeat less than stuffs:** stuffs 0.65 within a season, success over expected 0.49, yards over expected 0.42, plain yards 0.38.
- **The box and the situation explain more of a run than any front rating:** they explain 2.2% of a run's yards and 5.0% of its success; every front rating adds 0.02-0.04% beside them.
- **A severity-aware rating at least ties:** at the game, the all-down measures (yards less to go, the 20-yard rate, the spread) add +0.37% (90% +0.06 to +0.69) to the front's run EPA allowed, beside plain yards a carry and dline-play. dline-play's run rating adds +0.03% (−0.16 to +0.22) beside plain yards a carry, a tie.

## Against the frame

1. **Who is on the field points the wrong way** (I435). The frame said the on-field roles would matter more than the direction. A front with more run specialists on the field (by the roles expert's score) allows *more* success: +0.80 points of success per sd (90% +0.56 to +1.04), beside the expected run. Most likely the offense's choice: teams run into fronts built to stop the run when the situation calls for a run, and the expected run's inputs don't hold all of that.
2. **The spot the run went to points the CEO's way, but only by the labels** (H174).
   - **By the brief's measure** (the continuous run-specialist score at the spot), the sign is wrong: +0.41 points of success per sd (+0.05 to +0.75) between seasons, −0.22 (−0.68 to +0.23) in season.
   - **By the labels** (run defenders less pass rushers at the spot, a share, with the number of players at the spot held apart; *a check added after the results, stated*): −0.29 points of success per sd (−0.54 to −0.04) between seasons; −0.41 (−0.77 to −0.05) in season. The same sign in 2016-2019 and 2020-2024, clear in the first half only.
   - **The number of players at the spot matters more:** −0.83 points per sd (−1.23 to −0.44) between seasons, −1.31 (−1.77 to −0.85) in season. A run toward more bodies fails more, whoever they are.
   - **None of it pays:** +0.00% of a run's squared error.
3. **Past tackles don't place a lineman well** (the CEO's side rule).
   - **Inside or edge:** players the depth chart lists inside (DT, NT, ILB, MLB) made 58% of their past run tackles on middle and guard-gap runs; edge players (DE, OLB, EDGE) 57%. The tackles can't tell them apart: agreement 55%, close to a coin.
   - **The side:** an edge player's past tackles lean to one side by 0.12 on average (a share from −1 to +1); 20% lean 0.2 or more. A player's lean repeats from one season to the next at 0.26.
   - **The depth charts from 2016 don't list sides** (DE, not LE or RE), so they give inside or edge only. The side came from the tackles alone, and noise like this pulls H174 toward zero.
   - **Why, in football terms:** a tackle happens where the ball carrier ends up, often past the line and after a cutback, not where the tackler lined up.

## The noise ceiling

- **A run is mostly noise:** yards a run have a mean of 4.31 and a spread (sd) of 6.29. The situation, the run's direction and the box explain 2.2% of the yards and 5.0% of success.
- **A defense faces about 395 designed runs a season:** 221 on first down, 130 on second, 38 on third and 7 on fourth.
- **How much each defense measure repeats within a season** (odd against even games, stepped up to a season):

| Measure | All downs | Down 1 | Down 2 | Down 3 |
|---|---|---|---|---|
| Stuff rate (no gain or a loss) | **0.65** | | | |
| Success allowed | 0.51 | 0.36 | 0.35 | 0.14 |
| Yards less the yards to go | 0.44 | 0.28 | 0.28 | 0.12 |
| Yards a carry | 0.38 | 0.32 | 0.08 | −0.05 |
| 20-yard rate | 0.26 | 0.20 | −0.14 | 0.12 |
| Spread of yards | 0.06 | 0.04 | −0.30 | 0.07 |

- The offense's own success and yards a carry repeat at 0.54.
- **Fitting noise:** ridge and the multinomial model have no seed; reruns matched exactly.

## The hunches (proposed verdicts; the CEO closes them)

| # | Hunch | CEO / Claude | Result | Proposed |
|---|---|---|---|---|
| H172 | Plays sorted into categories (down first), each measured several ways, give stable, predictive run-defense features | 30% / 20% | **Stable:** no measure by down repeats 0.5 (the best is success on first down, 0.36); second and third downs are near zero. **Predictive:** all four down measures add +0.02% per run (90% +0.00 to +0.04), yards and success alike. At the game, the same measures over all downs add +0.37% (+0.06 to +0.69) | **failed** (by its rule: nothing repeats 0.5 by down). Real in part: over all downs, the severity measures pay a little at the game |
| H173 | The categories, interacted with the opposing line's, predict each run better | 30% / 15% | The four front × offense products: −0.00% (−0.01 to +0.01). Only the yards-less-to-go product has a clear coefficient (−0.17 yards per sd × sd, −0.29 to −0.05), and it adds nothing. The front's down yards × line-play's run rating (2021-2024): −0.00%, coefficient +0.001 (−0.053 to +0.047) | **failed** |
| H174 | A run toward a run specialist succeeds less than one toward a pass-rush specialist | 40% / 25% | By the brief's measure (the run-specialist score at the spot): the wrong sign, +0.41 points of success (+0.05 to +0.75) between seasons; −0.22 (−0.68 to +0.23) in season. By the labels (an added check): −0.29 (−0.54 to −0.04) and −0.41 (−0.77 to −0.05). Pays: +0.00% | **failed by its rule; real in part** (by the labels, small, the same sign in both halves); doesn't pay |

**Claude's side bet on H172** (70%: the means by down repeat, the 20-yard rates and spreads don't): **lost.** The means repeat only on first down (0.32). On second and third downs they don't (0.08, −0.05).

## Claude's ideas (closed)

- **I434 (H173's plain twin), killed.** Both sides' down measures replacing each side's plain yards a carry: +0.00% (−0.04 to +0.05), a tie, and a tie goes to the simpler. Added beside the plain rates they add +0.04% (+0.02 to +0.07), clear but tiny.
- **I435 (H174's plain twin), killed.** More run specialists on the field go with *more* success: +0.80 points per sd (+0.56 to +1.04). The sign is wrong, most likely because offenses choose to run when the situation and the front invite it.

## Method 2: expected yards first

- **The expected run:**
  - the situation explains 1.4% of a run's yards; the run's direction adds 0.4 points; the box adds 0.5.
  - By the box: 6 defenders, 4.73 yards a run; 7, 4.26; 8, 3.74.
  - Success barely moves with the box (0.41 against 0.38): heavy boxes come on short yardage.
- **The front's yards over expected** (its runs' yards less expected, to date, shrunk by 60 runs):
  - it repeats at 0.42, and success over expected at 0.49;
  - beside plain yards a carry and dline-play, it adds +0.03% (+0.01 to +0.05) to yards per run and +0.02% (+0.00 to +0.03) to success. Clear, but tiny.

## Method 3: each run's whole distribution (a report)

- **The bins:** a loss or no gain 18.4%, 1-3 yards 37.1%, 4-9 yards 33.6%, 10-19 yards 8.4%, 20 or more 2.4%.
- **The shape repeats better than the mean at its ends and middle:**

| Bin share | Repeats |
|---|---|
| A loss or no gain | 0.65 |
| 1-3 yards | 0.37 |
| 4-9 yards | 0.47 |
| 10-19 yards | 0.27 |
| 20 or more | 0.26 |
| Yards a carry (the mean) | 0.38 |

- **The distribution model** (multinomial, five bins, leave-one-season-out):
  - beside the expected run, the fronts' and offenses' shapes cut the log loss by +0.22% (+0.19 to +0.26), three times the means' +0.07% (+0.05 to +0.09);
  - the shapes beat the means by +0.15% (+0.12 to +0.18).
- **On success alone,** the shapes beat the means by +0.04% (+0.01 to +0.06). On yards, +0.01%, a tie.
- **Reading:** a front's shape is more real than its average, as the frame's frequency-and-severity split said. The stuff end carries most of it. That's dline-play's stuff rate again.

## Why dline-play's run rating hurt team-strength (Claude's reading)

- **It's a stuff rate:** the most repeatable run measure (0.65), and one the front owns.
- **But at the game it adds nothing beside plain yards a carry:** +0.03%, a tie. The game's run EPA allowed is decided by the severity end, which the stuff rate leaves out.
- **And runs are a small part of the margin:** in a bottom-up margin model with eight parts and four seasons, a part that carries no new information adds noise. That is the +0.84% removing it gained.
- **The fix it suggests** is a severity-aware front rating at the game level (the all-down measures paid +0.37% there), or the shape (method 3), not the categories by down.

## Backlog read (the exploration's first step)

- **I32** (pass defense needs more shrinkage than run defense): homed in night batch N5, not run here. The repeats above say the run measures need *more* shrinkage than the brief's fixed 60-150 runs, not less.
- **I72** (FTN's "0 pass rushers" plays): a passing idea, not run.

## The window and the data (technical calls, for veto)

1. **Designed runs:** regular-season rushes with a direction, no scrambles or kneels, 2016-2024.
2. **To date:** every rate uses games before the run's game in the same season. The league's rate to date runs across seasons, so week 1 has a value.
3. **Shrinkage:** a fixed number of runs toward the league: yards and yards-less-to-go 60, the 20-yard rate 150, the spread 100, the bin shares 100. Not tuned.
4. **The box:** participation's defenders in the box (after the season only), on 99.9% of runs. FTN's box (in season, 2022 on) was loaded, but not used in this look.
5. **Roles:** roles-archetypes' run-specialist score is minus the z of rushes a pass (`t1_rush_per_pass`) among DL, OLB and ILB. The labels are "run defender" and "pass rusher".
   - Between seasons: that season's role, with on-field players from participation.
   - In season: last season's role, with on-field chances from participation-live (2019 on).
   - A player with no role is left out of the averages.
6. **Where a player lines up** (the CEO's rule, adapted):
   - the depth chart gives inside or edge (it lists no sides from 2016);
   - his past run tackles (all earlier games) give the side, from 10 run tackles on;
   - with no depth-chart spot, 40% or more of his past tackles inside makes him inside.
   - "Toward": end and tackle runs go toward that side's edge (the offense's left is the defense's right); middle and guard runs go toward the inside.
7. **Fits:** ridge, leave-one-season-out, on standardized inputs. Coefficients are plain OLS on standardized inputs, with season-week resampled 90% intervals (1,000 draws). Gains use 2,000 draws.
8. **The added check** (labels as a share, with the count at the spot held apart) was written after the first H174 results. It is reported as evidence, not used for the verdict.

## What this means for the build (Claude's reading; the CEO decides the direction)

- **The categories by down are noise at a front's volume.** A defense sees 38 third-down runs a season, so they can't repeat.
- **What's real about a front's run defense:**
  - its stuff rate (dline-play has it);
  - its success over expected;
  - its shape across the five bins.
- **What pays a little:** severity at the game, and the shape per run.
- **The roles' story is the CEO's direction, faintly.** By the labels, run defenders at the spot cut success, but by less than the number of bodies there. Placing players needs better alignment data than tackles. The free data has none, short of the Big Data Bowl the CEO set aside.
- **A smaller fix for team-strength:** give dline-play's run output a severity half (the 20-yard rate and the spread to date, over all downs), and test it in the drop-one check again.
