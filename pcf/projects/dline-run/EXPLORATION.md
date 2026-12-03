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

## The second round (2026-12-03; pass rules committed 8b30349 before it ran)

Scripts `explore/fourth_look.py` (H175, I436-I439) and `explore/fifth_look.py` (the obvious-input check, *added after seeing the fourth look's results, stated*).

**The headline: no bin beyond down gives a strong predictor, and none of the four other ways to rate a front's run defense adds anything.** Past the stuff rate dline-play already has, a front's run defense has little left that repeats and pays.

| Bet | CEO / Claude | Result | Proposed |
|---|---|---|---|
| H175: bins beyond down give at least one strong predictor | 60% / 20% | **None strong** of 56 tries (7 cuts × 4 measures × yards or success). No in-bin rate repeats 0.5: the best are run direction's success (0.40) and formation's and yards to go's success (0.36). 16 looked like clear adds per run, all from yards to go and field position, up to +0.35%. **The obvious-input check:** with each cut's bins in the base as plain categories, every front rate adds −0.01% to +0.01%. The "adds" were the situation (short yardage and the goal line) leaking in through the bin's league rate, not the front | **failed** |
| I436: pooled bin adjustments | Claude 35% | Tuned on 2016-2019, four cuts shrink the adjustments away entirely. Yards to go, field position and personnel keep some, and score −0.01% to +0.00% on 2020-2024 | **killed** |
| I437: a severity half for dline-play | Claude 50% (no longer hurts) | Against bottom-up with no run part (2021-2024): dline-play's run rating −0.84% (90% −1.22 to −0.50), with the severity half added −1.56% (−2.38 to −0.77), the severity half alone −0.76% (−1.42 to −0.07). The first round's +0.37% at the game doesn't hold on 2021-2024 alone: −0.02% (−0.35 to +0.31) | **killed** |
| I438: a shape rating | Claude 40% | At the game, beside plain yards a carry and dline-play: +0.13% (−0.22 to +0.46), a tie | **killed** |
| I439: EPA prevented, weighted by leverage | Claude 20% | The weighted rating repeats *less* (0.35 against 0.40), and both tie at the game (−0.02% and −0.01%) | **killed** |

**What went against the frame:**
- **Any run part hurts team-strength's bottom-up margin,** stuff or severity. The frame said a severity-aware rating would at least tie. Instead, every run input costs 0.8% to 1.6% there.
- **The reason:** four seasons of games, eight parts already in the model, and run defense's real signal small next to a margin's noise (the power check found a margin test sees only gains of 1% or more). Each extra input is mostly fitting noise.

**One lead, not tested** (a caveat, not a finding): at the game, several cuts' *success* rates added about +0.34% (yards to go +0.34%, 90% +0.01 to +0.66; the box +0.34%, +0.03 to +0.65; run direction +0.34%, +0.03 to +0.64). The game base held plain yards a carry and dline-play, but not the front's overall success rate to date. That rate repeats at 0.51 (the first look), so it is the likely carrier. A cut's success rates are its overall success rate split up.

**The repeat of every in-bin rate** (stepped-up split halves, run-weighted over a cut's bins) is in `fourth_look.txt`. Most sit at 0.1-0.4. The 20-yard rate is near zero in every cut.

## Where this leaves dline-run (Claude's reading)

- **The front's run defense is mostly its stuff rate.** It repeats (0.65), dline-play has it, and nothing found here adds to it at the run or the game.
- **Its success allowed to date** (0.51) is the one untested candidate, from the lead above.
- **The categories by down, the seven other cuts, the interactions, the roles, the shape, severity and leverage** were all tried and closed (H172-H175; I434-I439).
- **For team-strength,** the drop-one result stands: leave the run part out of the bottom-up margin. Run defense is a small share of the margin, and four seasons can't learn it.

## The third round: the rusher and the schedule (2026-12-03; pass rules committed 181e241 before it ran)

Script `explore/sixth_look.py`; it reran to the same output. The CEO's question: "If a d-line is going up against a good rusher then we would obviously expect them to preform poorly against that offense."

| Bet | CEO / Claude | Result | Proposed |
|---|---|---|---|
| H176: a front's run rating should adjust for the rusher it faces | 40% / 45% | **Real:** the ball carrier's rating (his yards and success over expected to date, all earlier games, shrunk by 100 carries) adds per run beside the expected run, both sides' plain yards a carry and dline-play: yards +0.09% (90% +0.05 to +0.12), success +0.13% (+0.09 to +0.17), above zero in both halves (success +0.11% and +0.15%). **Pays:** the front's rating rebuilt from each run less the rusher's rating against the raw one, at the game: +0.03% (−0.04 to +0.09), a tie, which the rule counts. It also repeats a little better within a season: 0.52 against 0.49 | **held** (real; pays as a tie) |
| I440: the front's rating adjusted for its schedule | Claude 25% | Against the raw rating at the game: −0.10% (−0.17 to −0.03), clearly worse. Per run: −0.00% | **killed** |
| I441: the front's overall success to date at the game | Claude 55% | Beside plain yards a carry and dline-play: +0.25% (−0.01 to +0.51), just short. With it in, the cuts' success rates add nothing (yards to go +0.04%, the box +0.07%, run direction +0.05%, all ties) | **killed** (just short); it confirms the second round's lead was the overall success rate split up |

**Claude's side bets on H176:** the rusher adds per run (60%): **won.** The adjusted front rating clearly beats the raw one at the game (15%): **lost** (a tie).

**What went against the frame:** the frame said the box and the situation would explain more than any rating. They do (2.2% of yards), but **the rusher is the largest single add found in this project**, bigger than any front measure: +0.13% of a run's success error against the fronts' +0.02-0.04%. A back's yards over expected repeats 0.34 from season to season, and success over expected 0.21 (234 pairs of 100+ carries).

**What this means:** the front's run rating should be measured net of who carried the ball. A run allowed to a top back says less about the front. The net rating ties the raw one at the game, and repeats slightly better, so it's the honest version at no cost. The rusher's rating belongs in any per-run forecast, which is a player-opportunity and fantasy input as much as a front one.

## H177: the bins net of the rusher (2026-12-03; rule committed fc39a24 before it ran)

Script `explore/seventh_look.py`; it reran to the same output. H176 closed **held** by the CEO ("Close h176 as held").

| Bet | CEO / Claude | Result | Proposed |
|---|---|---|---|
| H177: binned front measures, rebuilt net of the rusher, give at least one strong predictor | 25% / 10% | **None strong** of 28 tries (7 cuts × net success or net yards × yards or success per run). The best repeat is 0.38 (net success by yards to go, formation and run direction). 10 add clearly per run beside the base, the cut's bins as categories and the rusher's rating, all tiny: +0.01% to +0.03%. Net success by formation is the steadiest: +0.02% on both targets, above zero in both halves, repeating 0.38 | **failed** |

**What taking the rusher out did:** the success rates in bins repeat a little better than raw, by about 0.02 (yards to go 0.36 to 0.38, formation 0.36 to 0.38). They now add a sliver beside the situation's bins, where raw they added nothing. That's the same small gain H176 found for the overall rating, spread across the bins. It isn't enough to reach 0.5, because each bin still has too few runs a season.

## Parked (2026-12-03): no new expert; the finding goes into dline-play

> The CEO: "Yeah, so we can close H177 as failed ... do we have to build an entirely new expert? Can we park this expert and can we just revise the defensive line rushing part of the build? Like, can't we just change the expert that we already built?"

- **No new expert.** dline-run is parked. What it found changes one output of dline-play, so the change is a revision of dline-play (v3), not a new model: rebuild `front_run_next_game` from runs net of the ball carrier's rating. It's **I442**, homed in night batch **N13**.
- **Is it much work?** No: about a night. dline-play's run pipeline already exists. The rusher rating is a short function (from `explore/sixth_look.py`), to move into the package. The checks are dline-play's own plus team-strength's drop-one.
- **The rusher's rating goes further:** into the game simulator's run draws (I443) and fantasy rushing projections (I444). player-opportunity is already done, so `fantasy-projections` is the home for the fantasy side.
- **Findings:** F413-F419 in `FINDINGS.md`. The hunches' verdicts are in `HUNCHES.md`; the findings table holds the settled results the hunches led to, so both are kept.

**What would unpark dline-run:** alignment data that places each lineman (no free source has it; the Big Data Bowl was set aside by the CEO), or the game simulator needing a run model per front beyond dline-play's.

**The 0.5 bar,** for the record: the bar (H172's rule, kept for H175 and H177) is a stepped-up within-season repeat of 0.5, meaning at least half of a season's spread between fronts is real, not noise. It's the line this project used for "stable". The bins' best was 0.38-0.40. A lower bar (0.3) would have let in a dozen rates, but each still added nothing beyond the situation, so the verdicts wouldn't change.
