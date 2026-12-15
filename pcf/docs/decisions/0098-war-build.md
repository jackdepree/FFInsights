# 0098: war's build calls

**Date:** 2026-12-14 · **Decided by:** Claude (technical calls, open to the CEO's veto) · **Applies to:** `war`

1. **Inputs through the gateway only**, seasons 2016-2024; no 2025 row is read (the vault stays closed; the session's instruction). The brief's "vault once, at the end" is left to the CEO.
2. **The target** is every pass and run play with an EPA (no two-point tries), a unit-game's mean; the exploration used only plays with all 22 players known.
3. **Readers as in the exploration's gate** (brief): QB raw EPA a dropback (passer id, so scrambles are left out, as at the gate); RB, WR, TE EPA a touch over the group's 25th percentile times touches; OL and DL a one-season ridge plus-minus (penalty 10,000); LB and DB three seasons pooled; DL and LB hits or sacks a pass snap (I820). Each centred by season and group, in points a play.
4. **VOE's projection** uses the pinned `voe/job_values` v1 history (coverage included, as at the gate).
5. **Shares from snap counts** (I830): a player's offense or defense snaps over his team's, in the team's earlier games that season; week 1, his share with his main team last season; 0 with none. No renormalising over the lineup.
6. **The expected lineup** (live): every player on that week's roster with status `ACT` (game-day inactives are `INA`, known before kickoff). Reported beside the players who actually played.
7. **A rung passes** on the partial r rule in BUILD_BETS.md; a walk-forward fit (earlier seasons only) and its squared error are reported beside it. Rung 4's column is the blend's walk-forward forecast (earlier seasons only, from 2018).
8. **In-season updating (rung 3)** uses only what's live: raw EPA a touch (QB, RB, WR, TE) and hits or sacks a defensive snap (DL, LB); OL, DB and the plus-minus parts keep last season's rate, since participation is post-season. K (the stabilization point) is fit on earlier seasons with a split-half of earlier seasons' plays in `pcf.experts.war.ratings` (`stabilize` shrinks rates toward a position, a different job).
9. **Rookie prior (I828):** the mean first-season rate of earlier seasons' players in the same group and draft round (undrafted its own bucket).
10. **Contract prior (I823):** the percentile, within group and signing year, of the yearly value of the latest contract signed in season s-1 or earlier. It fails its snapshot check, and doesn't ship, if players with no contract row hold more than 20% of a test season's lineup snaps, or that share falls more than 10 points from the first test season to the last.
11. **Test seasons** 2020-2024, **earlier seasons** 2017-2019 (W14); intervals resample teams (a game's margin resamples weeks).

## Added during the build
- `pcf.data.gateway.stored_outputs` (shared): a pinned variant saved under its parent's folder (`voe/job_values` in `outputs/voe/<run_id>`) is read from there.
- Two bugs found and fixed before any number was used: the touch rate summed EPA where it should average it (the first run is void); touches are counted only on plays with on-field lists, like their denominator.
- Rung 3's column is the updated gate column; the updated hits are reported beside it.
- A side rung that passes (contracts) is saved as a column and not summed into the shipped forecast; whether it joins WAR is the CEO's call.

## The second round: the board and contracts (the CEO's answers, 2026-12-14)
12. **Multipliers (I831, `pcf.experts.war.sizing`):** one least-squares fit a side on unit-games through the season being sized (offense: QB, RB, WR, TE, OL; defense: DL, LB, DB, hits), no other columns, se from resampled games, shrunk toward 1 by tau² / (tau² + se²), negative set to 0.
13. **Hits on the board** join both columns for DL and LB, over the group's replacement by the plus-minus groups' rule. The season value is otherwise unsized and does not split a pass between passer and receiver.
14. **The missed-games test** uses participation (retrospective), multipliers from earlier seasons only; verdict on the raw slopes as written, the fake-date placebo reported beside it.
15. **The contract prior:** next rate = grade × this rate + (1 − grade) × (a + b × percentile), a and b by group from earlier season pairs. It failed its rule, so the group mean stays. The shipped `units.parquet` no longer carries the contract column.

