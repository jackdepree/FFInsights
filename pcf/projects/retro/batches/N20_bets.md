# N20 bets: three follow-ups to roles-archetypes version 2 (written 2026-12-26, before any scored run)

## Present state

The shipped space is version 2's PCA (history `823d8d59`): 29 per-snap rates, 8 codes, fit on 2016-2020. It is a map, gate and portable part, not a forecasting input. On its ladder rule the PCA has 6 active codes and median halves repeat 0.562 on 2021-2024.

## Common rules

- Seasons 2016-2024. The 2025 vault is never read. Every space, scale and ridge is fit on earlier seasons only (the space for target season T on seasons up to T-1).
- Both arms are rebuilt the same way; the only difference is the new columns. Ridge with one fixed strength (10, inputs standardised), the same for both arms; 1 and 100 are shown as a sensitivity and don't decide.
- Gain: the share of the shipped arm's squared error the revised arm removes, pooled over 2021-2024, errors over each target's training variance. 90% interval by resampling players (2,000 draws). Per-season table. Earlier seasons 2018-2020 as a second check.
- A tie (interval includes zero) goes to the shipped space.
- Copies: the new columns go to another player of the same season and position, the space is refit, 19 times. The real gain must beat all 19.
- **Movers** are scored only if they kept a job: 200+ snaps and, for pass-catchers, 30+ targets in both seasons, on a different team. Cut, injured, retired and first-year players are not in them.

## Design per item

**I709, leftover columns.** Version 2's rates already carry QB scramble rate (`scrambles`), QB depth (`air yards thrown`, `deep throws`) and depth of target (`air yards caught at` beside `targets`, as sums, not as a ratio). Not carried, and added: screen share (screen-route targets over targets with a route; it also holds a back's behind-the-line receiving), road assisted-tackle share, man-coverage share of his dropbacks on the field (2018 on), shotgun share of his snaps. Each rate is multiplied by n/(n+k), k = 10 targets or tackles, 20 snaps. They apply to any position that has them, not only the cell's.

- *No-noise target* (v1's approved one): next season's targets a pass snap and carries a run snap (WR, TE, RB), pass tackles and pressures a pass snap (defenders), beside position and his own last season.
- *Movers' usage* (R2's target): a mover's next-season depth of target, screen share and targets a dropback, beside position, his own last season and the new team's pass-catchers' rate. Pooled over the three.
- **Pass:** both pooled gains have intervals above zero and both beat all 19 copies. Receiving yards are reported (the written odds expect a tie).

**I700, NGS receiver separation.** `ngs_rec_avg_separation` is in the gateway's `player_game` table (2016 on), so it isn't blocked. Season value: targets-weighted mean of the weekly figure, less the fit seasons' mean, split into above and below columns (as version 2's chance-of-pass columns are, since its scale never centres), each times n/(n+10). Judged beside depth: his own depth of target is held in both arms.

- Target: next-season receiving yards per dropback on the field, beside his own, his depth and the new team's depth per dropback. Usage targets above are reported too.
- **Pass:** all pass-catchers' gain (stayers and movers) has its interval above zero and beats all 19 copies, **and** the movers' gain is not below zero in the middle. The movers-only test the idea names is reported as written, but it can't decide alone (power below).

**I729, five autoencoder seeds averaged.** Seeds 0-4 of version 2's autoencoder on the frozen 2016-2020 fit, codes matched to seed 0 by correlation on the fit rows and averaged, then gated as the PCA is. Scored on 2021-2024 by version 2's ladder rule.

- **Pass:** median halves repeat beats PCA's by 0.03 or more, the share of codes following movers is no worse (version 2's `beats`), **and** more codes are active than PCA's 6.
- Reported too: seeds 5-9 as a second ensemble, a player-resampled interval on the difference, and a fit on 2016-2018 scored on 2019-2020.

## Planted checks (run before this file was committed; `n20_planted.py`, output in `n20_planted.txt`)

Targets were synthetic: the shipped fit, its residuals shuffled, plus a planted effect of one new column worth 5% or 10% of the residual variance. 20 draws each; "passes" means the interval is above zero.

| Test | nothing planted | 5% planted | 10% planted |
|---|---|---|---|
| I709 no-noise, four targets pooled | 0/20 | 4/20 | 12/20 |
| I709 movers, three targets pooled (shotgun) | 0/20 | 9/20 | 16/20 |
| I709 movers, three targets pooled (screen) | 0/20 | 7/20 | 12/20 |
| I700 movers' yards | 0/20 | 6/20 | 14/20 |
| I700 all pass-catchers' yards | 0/20 | 18/20 | 20/20 |

- **No false passes; power is low for I709.** A gain of a point or so would mostly be missed. A null from I709 means "no big gain", not "no gain". One target alone on movers (111 rows) can't see even the column set beside the codes, so only the pooled three decide.
- **I700 changed because of power:** the movers-only test catches a 5% effect 6 times in 20, all pass-catchers 18 in 20. This is a call for the CEO to veto.
- **I729:** pulling each half's code 5% toward the season code lifts median repeat from 0.562 to 0.598, past the margin; PCA's own sampling spread is 0.013, so the 0.03 margin is over two spreads.

## Odds (as already written in IDEAS.md; Claude's)

| Item | Odds | Middle, 80% range |
|---|---|---|
| I709 | 35% the revised space clearly beats the shipped one on movers' usage; 80% it ties on yards | about +2 points of movers' squared error (−1 to +6) |
| I700 | 30% it adds beside depth | +0.3 points (−0.5 to +1.5) |
| I729 | 35% it beats PCA by the rule's margin with more codes alive | none written |

Order: I709, I700, I729. Anything that passes goes into the package behind the existing structure; nothing is published or re-pinned.
