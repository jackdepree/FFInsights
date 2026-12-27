# Round six: batch one of the agreed plan, with an audit log (2026-12-27)

A Sonnet session for the strategy chat. Nothing shipped: no change to WAR, VOE or any expert.

## In plain words

- **Warning, an earlier season reverses (I1290, defense):** fitting the opponent on the forecast's leftover misses was **1.60% worse in 2019** (-2.59 to -0.64). 2020 was 0.99% better. 2021-2024 are flat.
- **A plain quarterback record is worse than `qb-talent` in WAR's seat (I1271): failed.** Offense squared error 0.74% worse (90% 1.00 to 0.47 worse), 2020-2024, every season below zero or flat. The expert keeps the seat.
- **The opponent on leftover misses (I1290): nothing to gain on defense** (-0.03%, -0.15 to +0.09). **On offense the test can't see it** (a real 0.7% gain found 23% of the time), so that answer was never opened.
- **Rushers on leading teams (H384), step 1:** leading does bring more dropbacks, but the season's difference is small, and knowing how often a team led **didn't improve** the forecast of a rusher's pass-rush snaps (-0.18%, -0.74 to +0.39).
- **H384, step 2 (the one that decides for WAR): can't see it.** A 0.3% gain would be found 50% of the time (needs 60%), so it wasn't opened.
- **Proposed for H384 (yours to close):** real but small; not shown to pay.

Four cards opened an answer (limit 5). Cards and rules were committed before they ran.

## 1. I1271: the plain record in the quarterback's seat

The plain record is the Saturday starter's earlier EPA a dropback, halved each season, pulled 300 dropbacks toward the average. Rule: no worse than -0.5%. It could be seen: a true tie was called a tie 94% of the time, and a planted 1% loss was never called a tie.

| Season | Deciding? | Gain | 90% range | Rows |
|---|---|---|---|---|
| 2018 | no | +0.47% | -0.57 to +1.47 | 512 |
| 2019 | no | -0.04% | -0.60 to +0.52 | 512 |
| 2020 | yes | -0.99% | -1.46 to -0.43 | 512 |
| 2021 | yes | -0.65% | -1.12 to -0.16 | 544 |
| 2022 | yes | -0.61% | -1.16 to -0.07 | 542 |
| 2023 | yes | -0.20% | -0.94 to +0.60 | 544 |
| 2024 | yes | -1.22% | -1.67 to -0.77 | 544 |

Beside, not deciding: defense -0.35% (-1.02 to +0.35), both sides -0.55% (-1.00 to -0.09). An earlier one-off check had it a tie (+0.21%): that one used the listed starter and a simpler fit. The offense number was recomputed from the saved forecasts and matches.

## 2. I1290: the opponent fitted on the forecast's leftover misses

Compared with what ships (version 6 on defense, version 5 on offense), fitted on earlier seasons only. Gain rule.

| Defense, season | Deciding? | Gain | 90% range |
|---|---|---|---|
| 2019 | no | **-1.60%** | -2.59 to -0.64 |
| 2020 | no | +0.99% | +0.39 to +1.60 |
| 2021 | yes | +0.06% | +0.03 to +0.09 |
| 2022 | yes | -0.21% | -0.54 to +0.13 |
| 2023 | yes | +0.02% | -0.31 to +0.30 |
| 2024 | yes | -0.01% | -0.24 to +0.19 |

- **Defense: not shown.** It beat 19 of 19 shuffled opponents, but the range covers zero.
- **The "100% visible" on defense means little.** The two forecasts barely differ, so a 0.7% gain needed the truth to sit 9 times past the new forecast. What the card does say: from 2021 the new way is at most about 0.1% better.
- **Offense: can't see it** (23%). Closed.

## 3. H384: rushers on leading teams

Edge and interior men, 2018-2024. "Leading" is ahead by 9 or more. Goes together, not causes.

**What the plays say** (counted outside the kit, descriptive):
- A team ahead by 9+ faces a dropback on 73% of plays, against 60% in closer games and 49% when behind by 9+.
- Over a season, the third of teams that led most faced 38.9 dropbacks a game, the third that led least 36.7 (about 6% more). They led on 32% and 10% of their defensive plays.
- Pass-rush snaps a game, most-leading third against least: edge 21.5 and 21.3, interior 18.6 and 17.5.

**Step 1 (card H384a):** adding the lead share to last season's snaps: -0.18% (-0.74 to +0.39), 16 of 19 shuffles beaten. Edge -0.07% (-0.51 to +0.40). Interior -0.50% (-2.23 to +1.15; on its own the interior test sees only 48%).

| Season | Gain | 90% range |
|---|---|---|
| 2018 | +0.22% | -1.91 to +2.40 |
| 2019 | -0.19% | -1.60 to +1.07 |
| 2020 | -0.59% | -2.72 to +1.35 |
| 2021 | -0.21% | -1.53 to +1.15 |
| 2022 | -0.70% | -2.17 to +0.62 |
| 2023 | +0.27% | -0.43 to +1.03 |
| 2024 | +0.01% | -0.98 to +0.84 |

**Step 2 (card H384b):** next season's WAR from this season's, with and without his snaps reset to an even game script. The reset moves a value by at most -8% to +6%. **Not opened.** Claude's 25% is not scored.

## What the audit shows about the autopilot

Full report: [`AUDIT.md`](AUDIT.md). Plan: [`AUDIT_PLAN.md`](AUDIT_PLAN.md).

1. **The visibility check can flatter.** It plants a gain of a stated size along the line between the two forecasts. When they barely differ, the planted truth is far past the new one and easy to find. I1290-d (9 times past), H384b (3.5) and H384a (1.8) are affected. The report now flags this above 1.5 (the two I1290 lines were logged before the number was recorded). **Next fix:** make the card stop, or plant only up to the new forecast.
2. **Claude's odds ran high in this batch.** Three opened cards with odds 70%, 65% and 80% all failed. Over all gated test cards in the scoreboard, 2 of 9 passed against 51% said.
3. **The old lines can't be rebuilt from the log.** None of the 189 has the code commit or the input tables. Their cards' commit order could be recovered from git for the 143 opened answers.

Also: WAR's 2021-2024 weekly units had been opened at least 9 times before this batch, so a pass there would need that allowed for. Tokens and cost per card aren't measured and are left empty.

## Not done, or unchecked

- No rebuild in separate code: no card passed.
- H384's definitions (9 points, what counts as a pass-rush snap, the reset formula) are Claude's and only one version was tried.
- A blitz and a drop into coverage aren't told apart, so "pass-rush snap" is a dropback he was on the field for.
- The play counts above are a side look, not a card.

## Questions for the CEO

1. **H384:** is your claim about the number of rushes, or their quality? The number differs little. But a sack when the other team must pass may be easier to get, so it would say less about the man.
2. **Quarterbacks:** when does a passer's past stop counting for you: a new team, a new play-caller, an injury? `qb-talent` beat the plain record, and your answer picks the next thing to try.
