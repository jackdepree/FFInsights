# Scrimmage 3's search: the log

Every run has `scorer/proofs/shrunk.py` in its stack. Odds are Claude's, written before the try is scored.

## Round 1: the catch chain (I1108) and what to feed it (I1112)

| Try | Claim, direction | Odds it passes search |
|---|---|---|
| r1a_chain | Earning, catch and yards after over expected, each with its own pull, add to what the opponent knows: more chain value, more production next season | 20% |
| r1b_chain_stages | Letting the forecast weigh the three stages apart finds more than the sum does | 20% |
| r1c_capped | Capping points added at -2 and +3.5 takes out luck: more credit, more production | 20% |
| r1e_yards | Yards over expected, fed to the chain, beats points | 18% |
| r1f_rank | Rank within the situation, fed to the chain, beats points | 18% |

**Code read before scoring** (a fresh subagent): three defects, fixed before any score. Yards and rank
had lost the season's level, so earning a throw vanished; yards after was measured against the depth
bin, not our expected yards after; and the interception version (r1d) could not differ from plain,
since the chain already scores an interception as any miss. r1d is dropped (turnover luck is compared
in `real/i1112_carry.py` instead). Round 1 runs five tries.

**Round 1 read.** Passed: `r1e_yards` (+0.46% of error, 90% -0.16 to +1.00, 19 of 19) and
`r1f_rank` (+0.12%, -0.04 to +0.27, 17 of 19). Failed, all on direction: the chain on points added
(-0.72%), its stages apart (-1.37%), capped (-0.99%). On top of `r1e`, `r1f` adds nothing (-0.06%).
Misses: `r1e`'s gain sits in 2022 (+1.58; 2019-2021 about zero) and in high-snap receivers (+1.33),
with nothing for backs (-0.32); team change +0.33 and passer change only +0.54. In the made-up
stages league the yards and rank chains find who earns throws (r 0.69, 0.73) but lose who catches.
**Next:** the yards chain is the base of round 2, and `r1e` and `r1f` join the opponent.

I1112 apart from the chain (`real/i1112_carry.py`): with one plain credit model, capped points,
interception luck out and yards over situation each carry better than points added and predict next
points a snap better (intervals above zero); rank does not. The chain hides this: its carry is
mostly volume.

## Round 2: who pays (H308, H309)

Stack: `shrunk`, `r1e_yards`, `r1f_rank`. The charted versions are `--thin`, can't enter the stack
and each costs one of the four gate looks, so they're written and read now and scored with the gate.

| Try | Claim, direction | Odds |
|---|---|---|
| r2a_h309_thin | Not charging the receiver for an uncatchable throw makes his credit hold up better on a move (thin) | 8% passes |
| r2b_h308_thin | Giving open catches and misses whole to the receiver, and half the rest, does the same (thin) | 6% |
| r2c_lowcp_miss | Stand-in for H309: not charging him a miss on a throw with under a 40% completion chance adds | 14% |
| r2d_lowcp_both | Throws under 40% are the passer's both ways (the CEO's contested catch), receiver gets neither | 14% |
| r2e_highcp_full | Stand-in for H308: throws over 70% are his in full, the rest half | 12% |

**Code read before scoring:** one defect, fixed: charging less of mostly negative misses also lifted
the catch stage's level, so volume counted for more. The receiver's part is now re-centred within
each season. In `r2b` the passer's part changes too (a quarter on open throws).

**Round 2 read** (the three stand-ins). None passed: `r2c` -1.09% (2 of 19), `r2d` -0.63% (3), `r2e`
-0.37% (9), each on top of the yards chain. `r2c`'s loss is mostly 2019 (-3.41); the others are spread.
In the made-up stages league all three keep the yards chain's read of earning (r 0.69-0.70) and of
catching (0.05-0.08), so moving charge to the passer didn't find the hands either.
**Next:** stop reshaping the chain; add who the player is, which the opponent doesn't know (draft
slot, body, age-one skills). The charted `r2a` and `r2b` are scored with the gate.

## Round 3: who he is (H304, H306, H307, I1110, I1111)

Stack: `shrunk`, `r1e_yards`, `r1f_rank`. `r3c` and `r3d` also carry `r3a` (they're claims beside
draft slot). No try is written for H305 (its football check found the reverse) or for I1113 (its
check gives a fill-in weight of zero).
The code read found players with no depth filed in the middle role, group membership mixed into the
values, and body norms drawn from later classes; all fixed before scoring.

| Try | Claim, direction | Odds |
|---|---|---|
| r3a_slot | A young receiver's draft slot (first three seasons) adds: earlier pick, more production | 30% |
| r3b_body | I1110: weight for speed (speed score, within position) adds | 12% |
| r3c_rookie_skill | H304: a first-year receiver's catch and yards after over expected add beside draft slot | 15% |
| r3d_rookie_body | I1111: a first-year receiver's speed score adds beside draft slot | 10% |
| r3e_slender_man | H306 as an input: a slender receiver's man-minus-zone target rate adds | 9% |
| r3f_over_role | H307: yards a snap over the average of his throw-depth role add (it doesn't test the role's part) | 15% |

**Results (MOVES gain, 90% range, copies beaten of 19; judge 1 = match with the made-up receivers' true composite).**

| try | gain | copies | search | judge 1 |
|---|---|---|---|---|
| r3a_slot | -0.83% (-1.91 to +0.20) | 8 | fail | -0.01 |
| r3b_body | -0.01% (-0.51 to +0.43) | 17 | fail | -0.04 |
| r3c_rookie_skill | -0.30% (-1.81 to +1.15) | 9 | fail | 0.11 |
| r3d_rookie_body | -2.70% (-5.53 to -0.03) | 0 | fail | -0.01 |
| r3e_slender_man (reads man) | +0.02% (-1.18 to +1.19) | 19 | pass, nothing in size | -0.12 |
| r3f_over_role | +0.17% (-0.61 to +0.95) | 18 | pass | 0.57 |

**Round 3 read.** Who a receiver is (draft slot, body, rookie skills, slender against man) added nothing to
movers; the rookie tries touch only 69 of 506, so their ranges are wide, and rookie body type leans the
wrong way (-12% on those 69). Yards a snap over his throw-depth role is the one small plus: tight ends
+1.8% (-0.4 to +4.0), running backs -1.0%, receivers 0; 2021 +1.8% against 2020 -2.2%. The match with
the made-up truth (0.57) comes from earning throws, which volume already tells the opponent. No piece
forecasts the team he left. Round 4 tries learned profiles, the role-relative number inside the positions
it helped, and r1e's yards where round 1 missed (2019-21, running backs).

## Round 4: the exploratory one and the misses

| try | claim (all: higher credit, more next season) | my odds of passing |
|---|---|---|
| r4a_passer_out | taking out what his passer's throws to others got makes the chain on yards travel better | 25% |
| r4b_defense_out | the same, taking out what the defenses he faced gave everyone else | 10% |
| r4c_rb_blank | running backs' catch and yards after don't travel: set to their position's, the chain does better | 20% |
| r4d_earn_pooled | targets a snap over three seasons travel better than this season's | 20% |
| r4e_te_role | tight ends' yards a snap over their throw-depth role add | 20% |
| r4f_profiles | I1109: three learned patterns across throw depth and middle or outside add | 10% |

Profiles have no man-or-zone (it would cut the gate to 2023-2024) and free data has no slot or wide.

The code read found three real defects, fixed before scoring: the profiles' two ridges shrank the fit
to nothing (same in `real/i1109.py`), the tight-end try let being a tight end into the value, and
`real/i1110.py` fitted its body terms on test seasons.

| try | gain over the passed pieces | copies | search |
|---|---|---|---|
| r4a_passer_out | -0.17% (-0.92 to +0.54) | 13 | fail |
| r4b_defense_out | +0.68% (+0.20 to +1.17) | 19 | pass |
| r4c_rb_blank | +0.06% (-0.33 to +0.44) | 18 | pass, nothing in size |
| r4d_earn_pooled | +1.62% (-0.25 to +3.54) | 19 | pass |
| r4e_te_role | -0.06% (-1.18 to +1.16) | 14 | fail |
| r4f_profiles | -0.09% (-0.57 to +0.38), wrong way | 16 | fail |

**Round 4 read.** The two plain things worked: targets a snap over three seasons, and taking out what
the defense gave everyone else. Alone over the opening opponent they gain +2.04% (+0.17 to +3.80) and
+1.04% (-0.09 to +2.04). Taking out the passer, profiles and the tight-end role did not. Pooled
earning is lumpy by season (2021 +4.5%, 2022 -1.6% on top of the others).

## The finished stack

`--drop-each` on everything that passed (r1e, r1f, r3e, r3f, r4b, r4c, r4d): r4d adds +1.56%, r1e
+0.63%, r4b +0.42%, r3f +0.14%; r1f -0.02% and r4c -0.09% are dropped, and r3e (+0.05%) too, because
reading man-or-zone would cut the gate to 2023-2024. `tries/stack.py` holds the four as one file (each
value checked identical to its piece). Over the opening opponent in search: **+2.77% (+0.57 to +4.87),
19 of 19**, by season +1.5, -1.0, +6.9, +1.2; team he left -5.6% (wrong way).

**The four gate looks, chosen before any was run:** the stack, r4b_defense_out, r4d_earn_pooled, and
r2b (H308's charted rule, `--thin`; chosen over H309's r2a because it carries the CEO's covered-catch
call). r1e is left to the stack, so H309's charted rule is never looked at.

## The gate (once, four looks, all used): nothing passed

| look | gain (90%) on 273 moves into 2023-2024 | copies of 19 | result |
|---|---|---|---|
| the finished stack | -1.02% (-4.55 to +2.96); 2023 -3.4, 2024 +2.1 | 5 | not shown |
| r4b_defense_out | -0.69% (-1.98 to +0.79) | 0 | not shown |
| r4d_earn_pooled | +0.69% (-2.10 to +3.88); 2023 -2.5, 2024 +4.8 | 18 | not shown |
| r2b_h308_thin (`--thin`) | -0.48% (-0.95 to -0.06), direction wrong | 11 | fail |

**My mistake, and it matters: the first three looks ran on 2023-2024 only, not on both eras.** The
scorer flags a file that names a charting column. Their `split()` returns a dictionary keyed
"contested", "clean", "uncatchable", and "contested" is a column name. None of them reads charting.
The README warns of the flag and I didn't check for it before spending the looks. So the 744 moves
into 2010-2016 were never run, and the gate here had about a quarter of the moves it was built to
have. I did not compute that half outside the gate. Running it again (the same files without
`split()`) would be extra looks, after 2023-2024 has been seen: the strategy chat's and CEO's call.

Judge 3 (`pay.py`) was not run: it follows a gate pass only.

## What the CEO's splits say

Every chain design gives the receiver **57%** on contested catches, uncontested catches and
uncatchable throws alike. The number is the ratio of the two pulls (receiver 150 targets, passer 200
throws), not something learned, and it covers only the catch part (earning a throw is all the
receiver's). By the card that receiver majority on contested catches earns a second look. It also goes
against the CEO's three calls (quarterback most on contested, receiver most on uncontested, receiver
about nothing on uncatchable). r2b, built to follow them, gives 40% / 84% / 40% and did worse on moves.

## The names (descriptions only; they chose nothing)

Percentile among receivers with 100+ passing snaps on r4d / r4b (`real/names.py`, `out_names.txt`).
Beckham 2016-2018 96 / 93-96; St. Brown 2022-2024 96-98 / 94-99; McLaurin 2019-2024 70-81 / 71-82.
Kevin White 2016 81 / 81 (one season with 100+ snaps); Treadwell 2017-2018 3-4 / 4-11, 2021 52;
Jameson Williams 2023-2024 49-61 / 48-60. Receivers as a group, snap-weighted: McVay's mostly 63-75
(2022 41-47); Reid's mostly 35-52. These are the pieces' own values, not tests.

## What couldn't be seen

- Who covered whom, separation on throws not made, and open receivers who were never thrown to.
- Slot or wide: the role stand-in is throw depth.
- "Catchable" and "contested" before 2022, so H308 and H309 ran thin (two seasons).
- Press coverage, and routes run without a target.

## Every try

22 scored of the 24 allowed (21 search, 1 thin). Re-runs of the same files (stack drop-each, pieces
alone) are not new designs. Judge 1's composite is the match with true skill in the made-up league
with stages; points a target scores 0.35 there and points a snap 0.48.

| try | opponent also holds | MOVES gain (90%) | copies of 19 | search | judge 1 composite |
|---|---|---|---|---|---|
| r1a_chain | shrunk | -0.72% (-1.94 to +0.50) | 4 | fail | 0.48 |
| r1b_chain_stages | shrunk | -1.37% (-4.05 to +1.41) | 15 | fail | 0.48 |
| r1c_capped | shrunk | -0.99% (-2.42 to +0.45) | 4 | fail | 0.53 |
| r1e_yards | shrunk | +0.46% (-0.16 to +1.00) | 19 | pass | 0.52 |
| r1f_rank | shrunk | +0.12% (-0.04 to +0.27) | 17 | pass | 0.43 |
| r2a_h309_thin | written, never scored (a thin run is a gate look) | | | | |
| r2b_h308_thin | shrunk (the gate look; 2023-2024) | -0.48% (-0.95 to -0.06) | 11 | fail (thin) | not run |
| r2c_lowcp_miss | shrunk, r1e, r1f | -1.09% (-2.41 to +0.18) | 2 | fail | 0.52 |
| r2d_lowcp_both | shrunk, r1e, r1f | -0.63% (-1.60 to +0.31) | 3 | fail | 0.51 |
| r2e_highcp_full | shrunk, r1e, r1f | -0.37% (-1.27 to +0.55) | 9 | fail | 0.51 |
| r3a_slot | shrunk, r1e, r1f (+r3a for r3c, r3d) | -0.83% (-1.91 to +0.20) | 8 | fail | -0.01 |
| r3b_body | shrunk, r1e, r1f (+r3a for r3c, r3d) | -0.01% (-0.51 to +0.43) | 17 | fail | -0.04 |
| r3c_rookie_skill | shrunk, r1e, r1f (+r3a for r3c, r3d) | -0.30% (-1.81 to +1.15) | 9 | fail | 0.11 |
| r3d_rookie_body | shrunk, r1e, r1f (+r3a for r3c, r3d) | -2.70% (-5.53 to -0.03) | 0 | fail | -0.01 |
| r3e_slender_man | shrunk, r1e, r1f (+r3a for r3c, r3d) | +0.02% (-1.18 to +1.19) | 19 | pass | -0.12 |
| r3f_over_role | shrunk, r1e, r1f (+r3a for r3c, r3d) | +0.17% (-0.61 to +0.95) | 18 | pass | 0.57 |
| r4a_passer_out | shrunk, r1e, r1f, r3e, r3f | -0.17% (-0.92 to +0.54) | 13 | fail | 0.52 |
| r4b_defense_out | shrunk, r1e, r1f, r3e, r3f | +0.68% (+0.20 to +1.17) | 19 | pass | 0.51 |
| r4c_rb_blank | shrunk, r1e, r1f, r3e, r3f | +0.06% (-0.33 to +0.44) | 18 | pass | 0.50 |
| r4d_earn_pooled | shrunk, r1e, r1f, r3e, r3f | +1.62% (-0.25 to +3.54) | 19 | pass | 0.52 |
| r4e_te_role | shrunk, r1e, r1f, r3e, r3f | -0.06% (-1.18 to +1.16) | 14 | fail | 0.28 |
| r4f_profiles | shrunk, r1e, r1f, r3e, r3f | -0.09% (-0.57 to +0.38) | 16 | fail | 0.46 |
| stack | shrunk | +2.77% (+0.57 to +4.87) | 19 | pass | 0.52 |

## For the strategy chat to log

Sizes are 90% ranges. "Pays" is the search, then the gate where it was looked at.

| id | real? | pays? | size with range | seasons | players counted | script |
|---|---|---|---|---|---|---|
| H301 | half: deeper throws yes, huge gain not shown | not tested | +1.1 yards deeper (+0.87 to +1.33); 40+ catch +0.15 points (-0.13 to +0.43) | 2018-2022 | 39,174 WR targets | `real/h301.py` |
| H304 | leans yes, not shown | no (r3c) | skill less body +7.2% of error (-9.0 to +19.3); pays -0.30% (-1.81 to +1.15) | 2018-2022; moves 2019-2022 | 56 rookies; 69 of 506 movers | `real/h304.py`, `tries/r3c_rookie_skill.py` |
| H305 | no, the other way (edge is against man) | no (r3e) | zone less man -0.53 yards a target (-1.07 to -0.03); pays +0.02% (-1.18 to +1.19) | 2018-2022 | 148 receivers; 104 movers | `real/h305.py`, `tries/r3e_slender_man.py` |
| H306 | not shown | no (r3e, shared with H305) | targets a snap -0.9 points (-2.0 to +0.1); yards a target man less zone +0.45 (+0.06 to +0.82), opposite | 2018-2022 | 235 receivers | `real/h305.py` |
| H307 | no sign | not tested directly (r3f is yards over the role, not the role's part) | weight on the absent man -0.07 (-0.34 to +0.18); r3f +0.17% (-0.61 to +0.95) | 2018-2022 | 207 pairs; 499 movers | `real/h307.py`, `tries/r3f_over_role.py` |
| H308 | not shown on movers | no: search stand-in fail, thin gate look fail | own-rate weight -0.04 (-0.29 to +0.23); thin -0.48% (-0.95 to -0.06); stand-in r2e -0.37% (-1.27 to +0.55) | 2022-2024; thin 2023-2024 | 58 movers; 273 moves | `real/h308.py`, `tries/r2b_h308_thin.py` |
| H309 | not shown either way | stand-in no; charted rule never looked at | receivers +0.10 (-0.13 to +0.36); stand-in r2c -1.09% (-2.41 to +0.18) | 2022-2024; stand-in 2019-2022 | 58 and 12 movers; 506 | `real/h308.py`, `tries/r2c_lowcp_miss.py` |
| I1108 catch chain | as a description of earning throws, yes (judge 1) | small in search on yards, gate not passed | r1e +0.46% (-0.16 to +1.00); plain r1a -0.72% (-1.94 to +0.50) | 2019-2022 | 506 movers | `tries/r1a_chain.py`, `r1e_yards.py` |
| I1109 learned profiles | no sign (would see a 0.3-point man/zone gap, not 0.1) | no (r4f) | held-out error removed -0.004% (-0.010 to +0.002); pays -0.09% (-0.57 to +0.38) | 2018-2024; 2019-2022 | 1,115; 506 movers | `real/i1109.py`, `tries/r4f_profiles.py` |
| I1110 body type | no | no | error removed -0.29% (-1.45 to +0.83); pays -0.01% (-0.51 to +0.43) | 2019-2024; 2019-2022 | 412; 364 movers | `real/i1110.py`, `tries/r3b_body.py` |
| I1111 rookie bodies | no, it adds error | no | -3.94% of error (-6.84 to -1.23); pays -2.70% (-5.53 to -0.03) | 2018-2024; 2019-2022 | 203 rookies; 69 movers | `real/i1110.py`, `tries/r3d_rookie_body.py` |
| I1112 best outcome | yes for capped points added: travels better than points | yards version passed search (r1e); capped didn't (r1c); rank passed (r1f) but adds nothing on r1e | carry +0.100 (+0.070 to +0.131), next points +0.031 (+0.011 to +0.053) | 2018-2022 | 508 mover season pairs | `real/i1112_carry.py`, `tries/r1c`, `r1e`, `r1f` |
| I1113 replacements rise | no sign | not tested | weight -0.001 (-0.198 to +0.183) | 2018-2024 | 294 pairs, 241 replacements | `real/h307.py`, `real/out_i1113.txt` |
| new: targets a snap over three seasons | search yes | search yes, gate not shown (2023-2024 only) | alone +2.04% (+0.17 to +3.80); gate +0.69% (-2.10 to +3.88) | 2019-2022; 2023-2024 | 506; 273 moves | `tries/r4d_earn_pooled.py` |
| new: take out what the defense gave others | search yes | search yes, gate not shown (2023-2024 only) | alone +1.04% (-0.09 to +2.04); gate -0.69% (-1.98 to +0.79) | 2019-2022; 2023-2024 | 506; 273 moves | `tries/r4b_defense_out.py` |
| new: the finished stack | search yes | gate not shown (2023-2024 only) | search +2.77% (+0.57 to +4.87); gate -1.02% (-4.55 to +2.96) | 2019-2022; 2023-2024 | 506; 273 moves | `tries/stack.py` |

