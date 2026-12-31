# Test kit: the tests we keep rewriting, built once (W82)

The CEO, 2026-12-31: "Accept all three" (W82 to W84). Infrastructure, so no football hunch is needed. Home: `src/pcf/validation/tests_kit.py`, beside the harness.

**Why.** Since retro 16, sessions added 474 scripts (3.0 million characters). By a word search, 138 mention a planted check, 106 movers, 88 shuffle, 75 draw resamples; 8 import `pcf.validation`.

## Step 1: read before writing (half the value is here)
- Take 25 of those scripts across projects, spread over kinds. List how each does the same job: the pairing of seasons, minimum snaps, who counts as a mover, what is resampled (players, games or weeks), one-sided or two-sided.
- Read `see.py`, `kit.py`, `on_off.py`, `consistency.py`, `compare.py`, `nulls.py`, `owners.py`. **Reuse them. Don't build a second version of anything they do.**
- Say why sessions didn't use them, from the scripts. That answer shapes the design.

## Step 2: four functions, plain inputs (a polars table with a player, season, team, value and weight)
1. **`follows`**: does it go with him to a new team? Movers against stayers, the share kept, 90% range by player.
2. **`repeats`**: does it repeat, inside a season (odd against even games) and across seasons?
3. **`sees`**: can this table see an effect of size X? Plants it, and returns how often it is found, and how often nothing is found when nothing is planted.
4. **`gains`**: does B forecast better than A? Paired, resampled by whole weeks or seasons, gain per season, shuffled copies.

Each returns a small result that prints in one line, saves to JSON, and holds every setting used. `sees` runs first by default; if the effect is found under 60% of the time, the answer isn't shown (W74, W79).

## Step 3: surprise (W83)
Give each result the idea's written range: `expected(lo, hi, odds)`. It then says `inside`, `outside` or `can't see it`. A session's report lists only the last two, failures and blocks; the rest go in one line with a count.

## How we'd know it works
- **Same answers:** rebuild four published results within rounding, or explain the gap: F1943 (movers), F1956 (repeat inside a season), F1850 (one rating against another) and one of your choice from `gains`.
- **Honest on fake data:** nothing planted is called real at most 1 time in 10; a planted effect comes back at about its size.
- **Shorter:** each rebuilt script against its original, in characters. **Claude's odds: 60% that the total halves; middle 55% shorter, 80% range 25 to 75%.**
- Runs in under a minute on a normal table. Tests in `tests/validation/`.

**What went wrong before:** a harness existed and only 8 scripts used it. If a one-line example isn't enough to use a function, it is too hard. Put a half-page "how to" in `src/pcf/validation/CLAUDE.md`.

**Out of scope:** no change to the harness, the vault lock or any published result. Sealed weeks stay sealed (`pcf.core.seal`).
