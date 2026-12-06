# VOE build: proposed rows for the shared logs (2026-12-06)

For the build chat to review and merge into `HUNCHES.md`, `IDEAS.md`, `FINDINGS.md`, `KNOWLEDGE.md`, `CONSISTENCY.md` and `GLOSSARY.md`. Nothing here is in those files yet. Detail and evidence: [RESULTS.md](RESULTS.md); the technical calls: decisions 0072 and 0073.

## HUNCHES.md: verdicts (the odds columns stay as written)

| # | Verdict | Result (2026-12-06, the voe build) |
|---|---|---|
| H179 | **Failed** (stand-in; no covering defender in free data) | Targets against a defender, over the receiver's usual share, repeat 0.03 (movers 0.01); their depth 0.18 (movers 0.02); added to the shipped defense: -0.61 (-1.52 to +0.21) and -3.13 (-5.41 to -1.11) points. Claude's 40% failed, the CEO's 60% failed |
| H180 | **Failed** (the ridge play model's cells; a tree version isn't built) | The expected cell adds -0.18 (-2.98 to +2.53) points beside shipped offense, the realized cell -4.83 (-8.17 to -2.11); run credit repeats 0.31 but movers keep -4%. Claude's 25% failed, the CEO's 40% failed |
| H181 | **Failed** | Zone rate repeats 0.35 (stayers 0.46, movers 0.02); adds -3.03 (-5.43 to -0.93). Claude's 45%, the CEO's 60%: failed |
| H182 | **Failed** | Share kept: even -4% (-34 to 29), 50-50 -5% (-48 to 31), 80-20 +15% (-34 to 72), intervals overlap; the line columns add -2.6, -3.5, -4.1 points. Claude's 30% and the CEO's 70% both failed |

## IDEAS.md: closures (same commit as the result)

| # | Result | Verdict |
|---|---|---|
| I455 | All graduates together (R3): +13.20% offense, +6.42% defense, +9.81% mean on 2019-2024, 3.5 points above the exploration's I449 (+6.25%); but against R4 (the shipped rung) it ties (+1.34 offense, +0.45 defense), and only pooling and the position-group rate beat jobs only on their own. Claude's 55% that it beats I449 by 2+: held (+3.5) | **Graduated** (as a bundle; the build ships R4) |
| I456 | The line's unit value, credited evenly to the five linemen: -2.63 (-4.03 to -1.28) points beside shipped offense; movers keep -4% | **Killed** (F446) |
| I457 | Skill-over-expected's pressure rate (2018 on) in place of VOE's rush value: -1.11 (-4.15 to +1.11) points, a tie. Claude's 50% (ties or beats): held | **Graduated, flagged:** the table can stand in for rush where it exists; VOE's own counts ship for 2016-2017 coverage |
| I458 | Replacement level: +0.78 offense, +1.91 defense (interval above 0), but -0.07 and -0.01 beyond the share of plays by returning players. Claude's 30% that it adds 0.5+: it adds, but it is the new-player share | **Killed** (F445) |
| I459 | Not run: team-strength is parked (no bottom-up harness) | Home stays (team-strength's build) |
| I460 | Not run: age-adjusted values need their own design | Home stays: re-home to `voe`'s next build (the unrun build home) |
| I461 | Run stops credited in proportion to each group's kept share: +0.88 (-0.69 to +2.72) points over equal credit, a tie. Claude's 40% that it adds 1+: failed | **Killed** (tie) |
| I480 | The lasso ties least squares on both sides (-0.83, -0.91; intervals reach above 0). Claude's 70% it ties: held | **Graduated as a tie** (least squares ships) |
| I481 | The unit term pooled over three seasons, added to R4's offense: +1.58 (-3.76 to +7.04). Claude's 40% for +1: failed | **Killed** |
| I482 | Defense without coverage: +0.17 (-0.92 to +1.29) over three columns. Claude's 55% that it ties or beats: held | **Graduated** (the simpler defense ships) |
| I483 | The shuffled null: offense real +11.85% against the best of 20 shuffles +1.10%; defense +6.14% against +0.22%. Claude's 90% / 75%: held | **Graduated** (the expert's signal test) |

**New ideas born in the build (Claude's, odds before any test; origin `project`):**

| # | Idea | Odds and size | Home |
|---|---|---|---|
| I484 | **Score the unit term on both windows pooled** (2017-2024, weights fit walk-forward on earlier seasons where the 2017-2018 rows have none): the unit term's +0.94 (2019-2024) and +7.68 (2017-2018) read together | 45% that it beats R4's offense with an interval above 0; about +2.5 points (80% -2 to +6) | `voe`'s next build (the CEO's ruling on decision 0073 first) |
| I485 | **Blocker or pass-protection charting for linemen** (FTN's rows exist from 2022; participation-late reads them): a second try at H180 and H182 with a named blocker | 25% that a charted lineman value repeats 0.2+ and movers keep half; about +0.5 points on offense (80% -1.5 to +2.5) | N8 (second night) |
| I486 | **Roles instead of position labels as the credit group** (the CEO's "roles first"; roles-archetypes' table): defense's job values over the player's role's rate, not his position group's | 40% that it adds 1+ point on defense; about +1 (80% -1 to +3) | `voe`'s next build |
| I487 | **A coverage test for the 80% ranges** (`points` with `q10`, `q90`): does a held-out season's own rate land inside them 80% of the time? | 60% that the conservative ranges cover 85% or more (too wide) | `voe`'s next build |

**Not run (every fitting idea listed):** I77, I78, I82 (N9), I81, I416 (N8), I97, I98 (their own sessions), I459, I460.

## FINDINGS.md: rows (F440-F451, in RESULTS.md's table)

Top summary lines to add:
- **Team level, offense:** sum last season's pooled QB, back and receiver job values by snap share: +11.85% of the roster-change test's error (F440). They name who plays, not what a mover brings (F442).
- **Team level, defense:** sum pass rush and run defense, each over the player's position group's rate: +6.14% (F440, F443). They follow the player (F441).
- **Ignore:** a lineman's value as his own (F446); coverage targets as a defender's trait (F450); replacement level (F445).

## N9 folded in (2026-12-06): IDEAS.md, NIGHT_BATCHES.md, FINDINGS.md (F452-F455 in RESULTS.md's table)

| # | Result | Verdict |
|---|---|---|
| I77 | Cross-fitted on/off for rotating players: best repeat on EPA 0.07; added to the shipped sum -0.34 (offense) and -2.49 (defense) points; ties the plain on-off | **Killed as a forecast** (F452); the question is answered: no repeatable on-field effect beyond role. Claude's 40% repeat odds: missed; 60% ties plain: held |
| I78 | 1,381 absences by synthetic control; QB r +0.11 (-0.07 to +0.30) against the 0.3 bar | **Killed as worded** (F453); the plain before-and-after at +0.37 leads to I488. Claude's 40% (QB): missed |
| I82 | Snap miss: no position adds (TE +0.66, -0.85 to +2.12); sum +0.48 / -0.71; reversal on 2017-2018 | **Killed** (F454). Claude's 20%: missed (the idea row's 25%) |
| I488 | **New (Claude, 2026-12-06; odds before): is the plain before-and-after's r +0.37 for QB and back absences regression to the mean?** Test: the same correlation after the team's pre-absence rate is partialled out, and against the same weeks of non-absent donor teams. Claude: 65% it falls under 0.2 once partialled (80% 0.0 to 0.3). Home: open (a cheap look in the next retro batch) | open |

NIGHT_BATCHES.md: N9 row to read "Run 2026-12-06 inside VOE's build (the CEO's call): I77, I78, I82 all killed; one new idea (I488). About 1 of 3 paying was the bet; 0 of 3 paid."

## KNOWLEDGE.md: entries

- `voe#F440` (the carried job values), `voe#F441` and `voe#F442` (who owns each job), `voe#F443` (what makes each side carry), `voe#F446` (linemen), `voe#F449` (the in-season edition keeps two thirds).
- Method: build with the earlier-seasons smoothing (F451); drop columns that tie (rule k).

## CONSISTENCY.md: measures

| Measure | Level | Repeat (season to season) | Movers keep | Verdict |
|---|---|---|---|---|
| Pass-rush value (sacks and hits over the position group) | player | 0.72 (0.68 to 0.75) | 94% | consistent, the player's |
| Run-defense value (tackles for loss over the group) | player | 0.55 (0.45 to 0.63) | 77% | consistent, the player's |
| Coverage value (passes defended and picks over the group) | player | 0.36 (0.30 to 0.41) | 95% | consistent, the player's; kept though it adds nothing in the sum |
| QB value (smoothed EPA a dropback) | player | 0.40 (0.29 to 0.49) | 2% | consistent, the team's |
| Back value (smoothed EPA a carry, QBs included) | player | 0.47 (0.30 to 0.58) | -9% | consistent, the team's |
| Receiver value (smoothed EPA a target) | player | 0.37 (0.28 to 0.45) | 91% | consistent, mostly the player's |
| Lineman run credit by gap (even) | player | 0.31 | -4% | consistent, the line's |
| Target share over the receiver's usual share, against a defender | player | 0.03 (-0.01 to 0.06) | 18% | noise |
| Targets' zone rate against a defender | player | 0.35 (0.32 to 0.39) | 3% | consistent, the scheme's |

## GLOSSARY.md: new terms
Job value; the shipped sum; share kept (already in use: check for an entry); smoothed EPA; unit term (offensive plus-minus, published not summed).
