# 0073: VOE publishes the unit term and coverage but doesn't sum them

**Date:** 2026-12-06 · **Decided by:** Claude (a technical call by the tie rule, with a football edge, so flagged first for the CEO's veto) · **Project:** `voe`

## The call

The shipped roster sums are offense on pooled job values (QB, back, receiver) and defense on rush and run defense over the position group. Two things the brief names are **published in the history but not in the sums** (`shipped = false`):

- **The offensive unit term** (smoothed plus-minus). Added to the shipped offense it ties on 2019-2024 (+0.94 points of last season's error, 90% -3.94 to +5.81). On 2017-2018 it adds +7.68 (-0.09 to +16.27), just under zero at the bottom. The brief's tie rule says the simpler version (jobs only, without the unit term or pooling) wins a tie.
- **Coverage** (passes defended and interceptions over the position group). Dropped from the defense sum it gives +6.14% against +5.97% with it (+0.17 points, -0.92 to +1.29): a tie, so the three-column version doesn't ship. Coverage's values are the most player-owned numbers in the defense (repeat 0.36; movers keep 95%), which is why they are still published.

## Why it needs the CEO's eye

The CEO's vision (decision 0071, the brief's answers) wants VOE broad, with coverage most of all, and the unit term was the exploration's key offense finding (I449). The rules say a tie goes to the simpler model, so neither ships in the sums; both are in the table and any downstream model may use them. The two reasons to reverse: the unit term wins clearly on the earlier seasons, and a model of the whole defense should carry coverage whether or not it adds on this yardstick (a consistent measure is kept even when it fails test 1, CLAUDE.md).

**To reverse:** `ladder.SHIP_COLS` and `ladder.OFF_CFG` (one line each), then rerun `python -m pcf.experts.voe.run`.
