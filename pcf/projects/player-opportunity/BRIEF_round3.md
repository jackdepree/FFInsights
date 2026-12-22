# Brief: player-opportunity, round three: the team adds up

**Status:** direction agreed 2026-12-22 (the CEO: "We should add these 2 fixes to our targets and carries forecast in our next build"); the CEO says when it runs · **Layer:** composite · **Cadence:** in_season

## The question
Does making a team's players add up to the team give better next-game targets and carries in the real forecast, and better fantasy points?

## What it builds on
The funnel pilot ([`../retro/haiku_pilot.md`](../retro/haiku_pilot.md), "The result"): two columns beside the shipped forecast removed +2.56% (98% 1.58 to 3.57) of its squared error on 2023-2024, read once, after +4.0% and +4.2% on 2019-2022. The code to rewrite into the package: `retro/funnel/finalists/cand1_carrypie_posmix_ship.py`.

## What to build
1. **Carry pie:** the team's expected carries split among those likely to play.
2. **Position-mix pie:** its expected targets split by how much it throws to each position.
3. A new last rung on the shipped next-game forecast, in the expert's own walk. **Fit from 2017:** the shipped columns are empty in 2016, so that season is never trained on (a test checks no training season has an empty input). The shipped column itself isn't needed as an extra input then.
4. Ranges rebuilt around the new middle, with the graduated fix for backs' narrow ranges (I340, F492).

## Tests
| | Pass |
|---|---|
| **Ships** | Targets and carries together, squared error against the shipped forecast in the expert's own walk, 2019-2024: 98% interval above zero, and no reversal in any season (W14). **2019-2024 has been used to choose these columns, so this confirms the package matches the pilot; it isn't new evidence** |
| **Fresh evidence** | The same comparison on 2026's games to date, read once at the end; reported whatever it says. The 2025 vault only by `docs/VALIDATION.md`'s rules |
| **Fantasy points (I1090)** | PPR points from the new volume against points from the shipped volume, with the same points per target and per carry for both; backs, receivers and tight ends apart |
| **Room rank (I1091)** | Added beside the two columns: interval above zero, or it's left out (a tie goes to the simpler) |
| **Calibration** | q10-q90 covers 75-85% overall and 70-90% by position (`docs/VALIDATION.md` §7) |

**The simpler side in every tie:** the shipped forecast, then the plain team pie (I1079), then the two columns.

**Claude's odds:** ships 90%; better on 2026's games 80%, middle +2.2% (80% +0.3% to +4%); fantasy points in I1090's row, room rank in I1091's.

## The case against
Backs' carries make up nearly all of it. The gain shrank from +4% to +2.6% once unseen seasons were read, and 2023 alone gave +1.8%.

## Out of scope
Rest of season and next season: the reconciliation failed there (I149).
