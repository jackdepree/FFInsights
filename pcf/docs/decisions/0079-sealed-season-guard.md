# 0079: a runtime guard keeps the sealed (vault) season out of scripts

**Date:** 2026-12-06 · **Decided by:** Claude (technical call), on the CEO's ask: "We should deploy a stricter check for the vault slip." · **Applies to:** every batch and exploration script; the external runner's cards

## The slip
Night batch N8's first runs of `n8_i204` and `n8_i416` read two lookup tables whole, vault-season rows included, and filtered later. Nothing was joined to or scored on those rows, and the patched re-runs gave identical numbers, but the rule is that the vault season is never loaded. The old checks were static (no "2025" written in a script; `seasons=` lists), and a whole-table read passes both.

## The call
1. **`pcf.core.seal`**: `seal()` wraps the readers scripts use (polars `read_*`, `LazyFrame.collect`, pandas `read_*`). Any frame a script reads directly that holds a row of the sealed season or later (`config.seasons.vault`; a `season`-named integer column, or a `game_id` from that year) raises `SealedSeason`. Filter at the read, not after it.
2. **Package reads aren't checked**: the guard looks at who called the read and skips calls made from inside `pcf` (its readers stop at their own `LAST` and have tests). It's for scripts, where the slip happened.
3. **Every batch script must call it**: `from pcf.core.seal import seal` and `seal()` at the top. `check_card.py` fails a batch script without both; `EXTERNAL_RUNNER.md` says so; every batch brief from the build chat says so.
4. **No opt-out**: the guard has no "open" switch. Opening the vault stays the CLI's `--open-vault`, logged (`tracking.mark_vault_opened`). `unseal()` exists for the guard's own tests only.

## Why not the alternatives
- **Drop the sealed rows silently at every read:** hides the slip instead of stopping it; we'd never learn a script was reaching for them.
- **Patch the data folder (move the vault season's rows out of every table):** a large storage change (CEO sign-off) that touches every expert's readers; the guard covers the risk at a fraction of the cost.
- **Only the static check, made stricter:** can't see what a read returns.

## Checks
`tests/core/test_seal.py` (raises on sealed rows from polars, lazy and pandas reads; passes when filtered at the read; idempotent; unseals). N8's two patched scripts run clean under `seal()`.
