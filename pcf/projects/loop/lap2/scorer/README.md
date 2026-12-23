# Scrimmage 2's scorer

**What it answers:** does your column add anything to our best forecast of a receiver's (WR, TE, RB)
yards next game? The opponent is the yardstick's `receiving_next` lasso with participation's forecasts
and the shipped volume forecast (F347). Your column is added as one more input, refit each season on
earlier seasons only, and both forecasts are scored on the same rows.

```powershell
C:/Users/jacka/Documents/GitHub/FFInsights/pcf/.venv/Scripts/python.exe score.py my_try.py --stage search --by me
```

`score.py --list` shows what has been tried (read it first). The first run builds the frozen files
(`build.py`, a few minutes; it stops if F347 doesn't reproduce). A simple try takes a few seconds (3 for a trivial one; more on a busy machine).

## Writing a try

One small file: a docstring whose first line is the idea, `DIRECTION`, and `columns(data)`.

```python
"""Receivers who played fewer snaps last game."""
import polars as pl

DIRECTION = {"low_snaps": -1}  # 1: more of it means more yards than the opponent says; -1: fewer


def columns(data):
    last = data["snaps"].sort("gw").select("gsis_id", "gw", "offense_pct")
    rows = data["rows"].select("gsis_id", "game_id", "gw").sort("gw")
    out = rows.join_asof(last, on="gw", by="gsis_id", strategy="backward", allow_exact_matches=False)
    return out.select("gsis_id", "game_id", low_snaps=(pl.col("offense_pct") < 0.5).cast(pl.Float64))
```

(An illustration of the shape only. Don't count it as a tested idea.)

- Up to 5 columns. The tables and their timing are in [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).
- Write 0 where a thing didn't happen. A value left empty takes the position's median from earlier seasons.
- Imports: `numpy, polars, scipy, sklearn, math, statistics, collections, itertools, functools, dataclasses`.
- Declare the direction before you look. A pass the other way is refused.

## Stages and bars

| Stage | Seasons scored | To pass |
|---|---|---|
| `search` | 2019-2022 | gain above 0, more than 15 of 19 shuffled copies beaten, declared direction |
| `gate` | 2023-2024 | gain above 0, all 19 beaten, declared direction |
| line check | 2024 and 2025 weeks 1-13 | a clue, no bar |
| exam | 2026 | refused here: Opus's alone, once |

The gate takes only the exact file that passed search, and at most five files. The budget is 40 scored
search tries; the log counts them and says so.

**Line check** (gate passes only): `python line_check.py my_try.py`. The column's own push on the
forecast, in yards, is compared with the closing receiving-yards line: does it say which side wins,
and do his yards miss the line in its direction?

## Reading a report

- **Range score gain:** how much lower the error of the low, middle and high forecasts (10th, 50th,
  90th percentile) is than the opponent's, in percent. 90% interval, whole games redrawn.
- **Typical miss:** yards between the middle forecast and what he got.
- **Which way it pushes:** the model's weight on the column, in yards per standard deviation.
- **Shuffled copies:** the column's values handed to other players (or teams, for a team-wide column)
  within the same season, 19 times. Beating them says the gain is about *whose* number it is.

## Refused

Blank, constant (one value on over 99.5% of rows), missing on over half the rows, the same for
everyone in a week, a value that changes when later weeks are removed, extra or duplicate rows,
file or network access, the exam, a gate try that didn't pass search. Every refusal is logged.

## Choices made (the brief didn't fix them)

- Intervals redraw whole games, as the brief asks. F347's own reproduction redraws weeks, as it did.
- Coverage that differs between players who played and didn't is printed, not refused: real sources
  (Next Gen) are filled more often for players who played. The look-ahead check catches real leaks.
- `qb_talent` is held until after the game (a row exists only for quarterbacks who played).
- After-season tables stop one season before the stage's last: no row could use it.
- The line check's shift is the column's lasso term, fit before 2024 and before 2025.

Proofs: [`PROOF.md`](PROOF.md). Made-up try files: `proofs/`.
