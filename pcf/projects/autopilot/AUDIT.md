# The autopilot's audit report

Printed by `python -m pcf.validation.audit` on 2026-12-27. 194 run lines (189 from before the audit log, 5 with it), 20 event lines.

## Broken rules and gaps (lines with the audit log)

- **H384a**: the planted size needs the truth 1.8 times as far as the new forecast goes: the visibility check flatters this card
- **H384b**: the planted size needs the truth 3.5 times as far as the new forecast goes: the visibility check flatters this card

## Old lines: what they lack

- `card_commit` on 189, `card_sha` on 189, `code` on 189, `idea` on 189, `inputs` on 189, `seasons` on 189, `seeds` on 189, `stage` on 189, `stage_seconds` on 189, `tries_before` on 189, `v` on 189.
- Rules set first, recovered from git for old opened answers: card committed before the run 143, only after 0, can't tell 0. A later commit doesn't show the card was changed; it can't show it wasn't.
- Old lines that are random-men or noise runs with the check off: 60.

## Where cards stop

| Verdict | Old lines | New lines | Seconds (all) |
|---|---|---|---|
| pass | 10 | 0 | 66 |
| fail | 73 | 3 | 510 |
| cannot_see | 36 | 2 | 189 |
| closed | 5 | 0 | 0 |
| refused | 5 | 0 | 0 |

Refusals: qb: 3710 values stamped at or after kickoff (2); no forecast for 2018: too few earlier rows (2); share_prev: no values at all in [2016]; start later (1).

Seconds by stage (new lines): build 0, see 2, score 0.

## Seeing the effect: expected against measured

| Card | Expected | Measured | Verdict |
|---|---|---|---|
| I1271 | 70% | 94% | fail |
| I1290-d | 60% | 100% | fail |
| I1290-o | 60% | 23% | cannot_see |
| H384a | 90% | 100% | fail |
| H384b | 60% | 50% | cannot_see |

## How many tries (new lines)

| Card | Family | Opened before, in the log | Outside it (a floor) |
|---|---|---|---|
| I1271 | war-weekly | 0 | 9 |
| I1290-d | war-weekly | 1 | 9 |
| H384a | rusher-snaps | 0 | 0 |

## Odds against results

| Card | Kind | From | Odds | Middle | Result (90%) | Verdict |
|---|---|---|---|---|---|---|
| I1271 | method | check of an earlier test (Claude's check of the seat, 2026-12-26) | 70% | +0.10% | -0.74% (-1.00 to -0.47) | fail |
| I1290-d | method | an earlier test (the opponent step, F1182) | 65% | +0.70% | -0.03% (-0.15 to +0.09) | fail |
| I1290-o | method | an earlier test (the opponent step, F1182) | 65% | +0.70% | not opened | cannot_see |
| H384a | cause | the CEO's hunch | 80% | +1.50% | -0.18% (-0.74 to +0.39) | fail |
| H384b | column | the CEO's hunch | 25% | +0.30% | not opened | cannot_see |

Old lines (last run of each real card): 2 of 26 passed, odds averaged 11%. Kind and source were not recorded.

## What a person or Claude stepped in for

- new_builder 3, judgment 5, surprise 3.
  - I1271 (new_builder): war_forecasts.py written: no saved table held both seats' forecasts
  - I1290-d (new_builder): war_forecasts.py written: the refit on misses didn't exist
  - I1271 (judgment): offense units decide, and a range wholly below zero fails even inside the 0.5% margin
  - I1271 (judgment): added a forecasts card kind: the kit's gain rule can't score a no-worse-than claim
  - I1290-d (surprise): war-units table lacked 2017 rows, so the shipped forecast didn't rebuild until the full 2017 table was used
  - I1290-d (surprise): planted check found 100% though the forecasts barely differ: the truth had to lie 9 times past the new one; the kit now records that and the report flags it
  - I1271 (surprise): failed where an earlier one-off check had it a tie (+0.21%, listed starter, simpler fit)
  - I1271 (judgment): tries counts in the three card lines lack the 9 earlier uses logged after them; the report adds them
  - H384a (new_builder): rushers.py builds both H384 tables; the kit has no builder for a player-season with a team's game script
  - H384a (judgment): Claude set the definitions: leading = ahead by 9+; pass-rush snap = a dropback on the field (blitz and coverage drops not told apart); 100 earlier snaps and 4 games
  - H384b (judgment): Claude set the even-script reset: value x (1 - dropback share x (1 - even rate / score-and-quarter rate)), 200 snaps; other resets are possible and untested

## What happened next

- Nothing recorded yet.

## Not measured

- Tokens and session cost: nothing the kit can call measures them per card. Left empty.
- Steps nobody logged, and looks at an answer made outside the kit.
