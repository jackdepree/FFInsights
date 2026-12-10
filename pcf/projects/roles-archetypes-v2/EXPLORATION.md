# Exploration: Roles and archetypes v2 (`roles-archetypes-v2`)

> Run 2026-12-10, on the CEO's go ("Please proceed with the exploration"). The pass rule, the methods and the pays targets were written and committed before the run (fe00de5; [BRIEF.md](BRIEF.md), "The CEO's answers"). Code: [`explore/frames.py`](explore/frames.py) (the data), [`explore/first_look.py`](explore/first_look.py) (the tests), [`explore/sanity.py`](explore/sanity.py) (names). Full numbers: [`explore/first_look.txt`](explore/first_look.txt), [`explore/first_look_types.csv`](explore/first_look_types.csv), [`explore/sanity.txt`](explore/sanity.txt). Seasons 2016–2024 (CB 2018–2024, PFR's coverage charting); the 2025 vault is untouched.

## In short

**Go.**
- **Pass-rule verdicts, for the CEO to close:**
  - **Held:** three of six hunches: **TE** (H206), **interior DL** (H207) and **CB** (H208, weakly).
  - **Held in part:** **safeties** (H205): the box safety holds, the ball-hawk doesn't.
  - **Failed as worded:** **QB** (H203) and **RB** (H204).
- **The scrambling QB is real and the cleanest find.** The mixture's scrambler group is 14% of QB-seasons and runs 0.24 times a pass attempt, almost exactly your "quarter". In 2024 it is Daniels, Allen, Lamar, Hurts, Richardson and Fields. It missed the team-change bar only on its interval: 43 movers, lower bound 0.00.
- **No type pays:** none adds to next season's rates beyond the player's own. The closest is the QB scrambler (rules) on next season's scramble rate: +13.8%, interval −4.0 to +25.4.
- **On H209 (who owns a role):** no role broke when the coaching staff changed. What broke some roles was **changing teams**: the receiving back, and the QB depth slope. Read plainly, the role belongs to the roster around the player, not the play-caller.

## How it was run

- **Profiles:**
  - One row per player-season, from regular-season plays: participation's on-field lists, play-by-play events, and PFR's coverage charting for CBs.
  - Groups come from the depth chart's position: QB; RB (fullbacks out); TE; S (FS, SS); interior DL (DT, NT); CB.
  - Floors: 150 dropbacks for QBs, 200 snaps for the rest.
  - Every rate is shrunk toward its group-season mean, by its own split-half reliability. That is the noise ceiling below.
- **Three methods,** each fit on the early seasons only (2016–2020; CB 2018–2021), then frozen:
  1. **Rules:** each named column beyond the fit seasons' 65th (or below the 35th) percentile.
  2. **Mixture:** Gaussian, with k picked by BIC from 2 to 6.
  3. **Archetypal analysis:** same k. A player belongs to a corner when it carries 0.5+ of his weight.
- **A type is "found"** when its members sit at least half a standard deviation from the rest of the group on every column the hunch names, in the stated direction, and hold 5%+ of player-seasons.
- **Then three more steps** (the CEO's "consistent and resistant to changing teams or coaching changes"):
  - **Consistent:** halves agreement (kappa), in the test seasons only, against 19 shuffled copies.
  - **Resists a team change:** stayers' season-to-season agreement 0.2+; movers keep half of it; movers' 90% interval above zero.
  - **Resists a coaching change:** the same three conditions, for stayers under a new head coach or side coordinator, against stayers under the same staff.
- **One rule added after the first run, disclosed:** a hunch's types must be different players.
  - **Why:** archetypal analysis mapped "deep-risky" and "scrambler" to the same corner, which can't count as three archetypes.
  - **The rule:** two types sharing more than a third of the smaller one's members are not distinct, so neither is found.
  - **What it changed:** only H203. Under the rules method, the scrambler was held before the rule. After it, it is not found, because rules' scramblers overlap the deep-risky group.
- **BIC picked two groups for every position,** so the mixture and the corners always split a group in two.

## The noise ceiling

Season reliability of each profile column (split halves, Spearman–Brown). The ones that matter:

| Group | Repeats well (0.8+) | Middling | Barely repeats (under 0.4) |
|---|---|---|---|
| QB | runs a pass attempt 0.95, time to throw 0.82 | depth 0.71, sack rate 0.57, deep share 0.48 | — |
| RB | pass-snap share 0.94, third-down share 0.95, carries a run snap 0.91, short-yardage share 0.83 | targets a pass snap 0.74, goal-line share 0.70 | — |
| TE | run-snap share 0.93, heavy sets 0.95, targets a pass snap 0.81 | depth 0.60 | — |
| S | sub-package share 0.87 | tackle depth 0.57, run tackles 0.58, run stops 0.51 | **ball plays (INT + PD) 0.20** |
| Interior DL | run-snap share 0.82, sub-package 0.90 | run tackles 0.59, pressure 0.50, run stops 0.48 | — |
| CB | — | — | **targets 0.39, ball plays a target 0.37, completion rate 0.27, yards a completion 0.25** |

The two hunches built on the barely-repeating columns are the safety ball-hawk and the corners. They had the least room to hold.

## Hunch verdicts (by the pass rule; the CEO closes them)

Each step: **F**ound, **C**onsistent, survives a **T**eam change, survives a coa**ch** change.

| # | Type | Rules | Mixture | Corners | Verdict |
|---|---|---|---|---|---|
| H203 | pocket short-quick | F only | not found | F C · ch | **failed** (three distinct groups never appear) |
| | deep-risky | C ch (shares members with scrambler) | not found | C ch (same corner as scrambler) | |
| | scrambler | C T ch (shares members with deep-risky) | F C ch (T: movers' lower bound 0.00) | C ch (same corner) | |
| H204 | catching | F C ch | not found | F C ch | **failed** |
| | short-yardage | F only | not found | not found | |
| H205 | deep ball-hawk | F C | not found | not found | **held in part** (box only) |
| | box stopper | F C | **all four** | **all four** | |
| H206 | run blocker | **all four** | **all four** | **all four** | **held** (rules, the simplest) |
| | pass catcher | **all four** | **all four** | **all four** | |
| H207 | run stopper | F T ch (not consistent) | **all four** | **all four** | **held** (mixture) |
| H208 | boom-or-bust | F only | **all four** (weak) | F ch | **held, weakly** (mixture); flags part **failed** on the mixture's groups |
| | safe | F only | **all four** (weak) | F C ch | |
| H209 | some roles coach-set, some the player's | | | | **held by Claude's pre-written test** (odds to come; scored apart) |

## What went against the frame

*What we expected: TE and safety splits easy; interior DL and QB scrambler likely; short-yardage back and a QB depth split doubtful; corners least likely; a tie on forecasts. What matched gets one line. What didn't is explained.*

- **Matched:**
  - TE held under every method.
  - Interior DL held.
  - The scrambler is real.
  - The short-yardage back isn't a role.
  - Nothing pays.
- **QBs: the data wants two groups, not three.**
  - BIC picks two. Forcing three (a side check, not counted) gives a tiny pure-runner group instead: 3–5% of QB-seasons, runs 0.31–0.45 a pass attempt. The short-and-quick against deep-and-sacked split still doesn't appear as two groups beside it.
  - Archetypal analysis finds one slope. At one end are short, quick throwers who are rarely sacked (Burrow, Mahomes, Goff). At the other are deep, slow, sacked passers, and that end also holds the runners (Herbert, Stroud, Darnold, Caleb Williams, Allen, Lamar).
  - The slope is consistent within a season and survives a coaching change. It doesn't clearly survive a team change: movers keep 0.42 of stayers' agreement, from 43 movers.
  - **The conflict:** player-style found QB depth follows movers, read as a continuous rate. This binary reading is weaker, so the two disagree; it's flagged unclear.
- **RBs: the receiving back is a team's role, not the player's.**
  - It is very consistent within a season (kappa 0.57 for the corners) and survives a coaching change.
  - But movers keep only 0.16 (rules) to 0.40 (corners) of stayers' agreement.
  - So who catches passes out of the backfield depends on who else is on the new roster.
  - The short-yardage back doesn't repeat even within a season (kappa 0.14, tied with the shuffled copies). Short-yardage carries go to whoever is in the game.
- **Safeties: there is a box-or-deep split, but interceptions don't define it.**
  - The deep corner sits 1.4 SD deep on tackle depth, but only 0.3 SD high on ball plays. Ball plays barely repeat (0.20).
  - Rules' ball-hawks are consistent within a season but don't repeat season to season (stayers 0.06).
  - **Sanity flag:** the box group (corners, dominant weight 0.5+) includes Jessie Bates and Kevin Byard, who are deep safeties who make a lot of run tackles. The split reads "where his tackles happen" more than alignment, which free data can't see.
- **Interior DL: the run stopper is the majority, and a specialist by usage, not by production.**
  - The run-tilted group is 61–65% of interior linemen (T'Vondre Sweat, Godchaux, Kenny Clark, Tomlinson, John Jenkins).
  - The other corner is your swiss knife: on the field for passes, high pressure, and also more run tackles a snap.
  - So the run stoppers don't make more run tackles a snap. They are the players kept off the field on passing downs.
  - A narrow specialist (rules, 13%) isn't consistent within a season.
- **Corners held, against my 20%, but weakly.**
  - The mixture's two groups agree between halves at kappa 0.16 (copies' best 0.12).
  - Stayers repeat at 0.22, just over the 0.2 bar.
  - The 2024 groups don't read cleanly: elite corners (Ramsey, Stingley, McDuffie) sit in boom-or-bust; Witherspoon and Gonzalez in safe.
  - **Flags:** the narrow rules group draws more coverage flags (+0.14 per 100 pass snaps, interval +0.03 to +0.26), and so does the corners' group (+0.07, +0.02 to +0.12). The mixture's groups, the ones that held, don't (+0.02, −0.04 to +0.08).

## Pays (next season's rates, beside his own profile and current rate; walk-forward, test seasons 2018–2024)

No type adds anywhere: every interval includes zero or sits below it. Examples:
- **QB scrambler (rules):** scramble rate +13.8% (−4.0 to +25.4).
- **TE (rules):** targets −2.0% (−4.0 to −0.1).
- **CB (rules):** ball-play rate −1.9% (−2.8 to −0.9).

This was the expected tie: a label made from a player's rates can't add much to those same rates.

## H209: who owns a role

My test, written before the run, was: at least one type survives a team change, **and** at least one is consistent but fails a team or coaching change. It held. The types split three ways:

- **The player's** (consistent, and survives both changes): TE blocker and catcher, the box safety, the interior run stopper, and the corner split (weakly).
- **The team's roster** (consistent, survives a coaching change, fails a team change): the receiving back, and the QB depth slope.
- **The coach's** (fails a coaching change only): **none**. No role broke when the staff changed and the team didn't.

## Assumptions and limits

- **No alignment.** Free data has none, so the safety split is read from where tackles happen, and blocking from run-snap share.
- **Corners rest on PFR's charting.** Their coverage numbers are a scorer's charting (P35), from 2018 only.
- **QB samples are small:** 43 movers, 75 under new staff. Intervals are wide.
- **Coaching changes:** a team-season with no coach named in the staff table is left out of the coaching test.
- **Three methods are three chances.** A hunch passes if any one of them passes every step. The simplest passing method is named for each.

## Go / no-go

**Go.** There's real, consistent structure in every group but RBs' short-yardage type, and the CEO's direction (I709, a richer role description) doesn't need the types to pay. What v2 would carry from here is the CEO's call. The candidates:
- a QB side (the scrambler, and the depth slope);
- the box safety;
- the interior run stopper;
- TE's blocker and catcher (already in v1).

Corners' split is the weakest and would ship only as a lean.

---

## Correction to the first look: RBs have three groups, and the receiving back is the player's (2026-12-10)

- **What I found while running the second look:** the mixture's number of groups depended on the order of the rows (polars doesn't keep a fixed order).
  - For RBs, BIC chose three groups in 9 of 10 shuffled row orders with 20 restarts, and in 5 of 10 with the original 5 restarts.
  - Every other position chose two every time.
  - The script now sorts the rows and uses 20 restarts, so runs repeat exactly. The rerun first look gives the same verdict table as before for every hunch.
- **With RBs' preferred three groups** (side check, [`explore/rb_k3.txt`](explore/rb_k3.txt)), the reading changes:
  - **The receiving back holds every step** under the mixture and the corners. Its halves agreement is 0.51–0.55, movers keep 0.78–1.04 (interval 0.12 to 0.71 at worst), and it survives a coaching change.
  - **The short-yardage back appears** as its own small group: 5% of RB-seasons, with short-yardage and goal-line shares about 2–3 SD high. It is consistent within a season (kappa 0.23–0.38), but **breaks on both a team change and a coaching change**: movers' and new-staff agreement is about zero.
- **What this changes:**
  - **H204's verdict stands.** It still failed, because the short-yardage type fails steps 3 and 4. But its reading flips: the receiving back is the player's, and the short-yardage back is the team's.
  - **H209 still holds**, with the columns re-sorted:
    - The player's: TE, box safety, interior run stopper, CB (weak), **receiving back**.
    - The team's (survives neither change, or not a team change): **short-yardage back**, and the QB depth slope (which survives coaching changes but not team changes).
    - The coach's alone: still none.
  - The second look's labels used the two-group RB fit; only H211's offense side reads them.

## Second look: H210, H211, H212 and the plain twins (2026-12-10)

> The CEO, 2026-12-10: "Close other hunches as proposed, then please use all three methods to test the next hunches." Pass rules and odds were written before the run (3d79904). Code: [`explore/second_look.py`](explore/second_look.py), [`explore/h212.py`](explore/h212.py). Numbers: [`explore/second_look.txt`](explore/second_look.txt), [`explore/h212.txt`](explore/h212.txt).

### In short

All three hunches and both plain twins **failed** by their pass rules.
- **H210 and H211:** none of the three methods found an interaction that adds to a play's outcome on held-out seasons. Every gain is within ±0.03% of the squared error and below the best shuffled copy.
- **H212:** the chance of a pass made roles **more portable** (team-change kept, median 0.62 → 0.73) but **slightly less consistent** within a season (0.46 → 0.43), and no clearer (mixture certainty 0.903 → 0.901). Two held types were lost.

### How it was run

- **The chance of a pass** is refit each season on the three seasons before (gradient boosting on down, distance, field position, score, time and win probability; W27). Its mean is 0.614 against 0.612 actual, with a Brier of 0.180.
- **Player labels** are the held types, frozen on the early seasons and read from the player's **previous** season, so no label uses the play's own season. Which method labels which type:
  - TE: rules.
  - Interior DL, CB, S: the mixture.
  - RB: the corners.
  - Receivers: v1's named roles.
- **Each test has two stages:**
  - **Stage 1:** situation, the chance of a pass, both teams' prior-season EPA, the receiver's prior EPA a target, counts of each position on the field, and the types on the field as main effects.
  - **Stage 2:** the interaction block, fit on stage 1's misses, three ways:
    1. the named pairs;
    2. every pair, shrunk (ridge, its strength picked on the last training season);
    3. a rank-2 matchup matrix taken from (2).
- **Walk-forward:** test seasons 2021–2024 for H210 (targets from 2019, since CB labels start 2018) and 2020–2024 for H211.
- **Intervals and null:** 90% intervals resample games; 19 copies shuffle the labels within season and position.

### Results

| Test | Outcome | 1 named pairs | 2 every pair, shrunk | 3 matchup matrix | Verdict |
|---|---|---|---|---|---|
| **I715** corner mix alone | EPA a target | −0.011% (−0.026 to +0.004) | | | **failed** |
| **H210** receiver role × corner types | EPA a target | −0.004% (−0.007 to −0.001) | −0.002% (−0.009 to +0.007) | −0.001% (−0.008 to +0.006) | **failed** |
| **I714** run stoppers counted | EPA a run | −0.002% (−0.009 to +0.005) | | | **failed** |
| | pressure | −0.003% (−0.006 to −0.001) | | | |
| | EPA a dropback | −0.001% (−0.002 to +0.000) | | | |
| **H211** pairs within a unit | EPA a run | two+ run stoppers +0.002% (−0.000 to +0.003); two+ blocking TEs −0.024% | −0.007% | −0.008% | **failed** |
| | pressure | −0.002%; TEs +0.003% | −0.008% | −0.006% | |
| | EPA a dropback | −0.001%; TEs −0.004% | −0.006% | −0.003% | |

The second outcome below the margin (receivers' game yards on the yardstick) was gated on a play-level pass, so it wasn't run.

### What went against the frame

- **Matched:** everything was expected to fail, and did. My odds were 8%, 15%, 35%, 50% and 20%.
- **The CEO's example pair (H210) runs the other way, slightly.** Slot receivers' EPA a target is +0.22 with no safe corner on the field, +0.18 with one, +0.21 with two, and +0.06 with three (567 targets). There's no sign that slots feast on safe corners.
- **I714 has the expected sign but no held-out value.** One more run stopper on the field means −0.0075 EPA a run, with the situation and the chance of a pass held fixed. But the situation and team priors already carry it: run stoppers come on when a run is likely.
- **H212 is mixed: the chance of a pass makes roles travel better.**
  - Team-change kept rises for most types, and the **receiving back held** under the corners (movers keep 1.02, interval 0.18 to 0.82).
  - With adjusted columns, the RB group also splits in three by BIC, so this agrees with the correction above.
  - But within-season consistency falls slightly, and the box safety (mixture) and the run stopper (corners) drop out. Read plainly: adjusting for the situation removes the team's play-calling from a role. That helps it travel, but it costs some of what made it repeat within a team.
