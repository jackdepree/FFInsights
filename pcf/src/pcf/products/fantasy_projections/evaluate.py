"""Comparing scored frames: the gain (% of the other's range score removed) with a 90% interval
over resampled weeks, gains per season and position, shuffled copies and planted effects."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.validation.compare import block_interval

c = pl.col
KEYS = ["gsis_id", "game_id"]


def paired(a: pl.DataFrame, b: pl.DataFrame) -> pl.DataFrame:
    j = a.select(*KEYS, "week_id", "season", "position", "loss").join(
        b.select(*KEYS, other="loss"), on=KEYS, how="inner"
    )
    return j.drop_nulls(["loss", "other"])


def gain(a: pl.DataFrame, b: pl.DataFrame) -> dict:
    """a against b on the rows both score; positive: a is better."""
    j = paired(a, b)
    per = (
        j.group_by("week_id")
        .agg(d=(c("other") - c("loss")).sum(), n=pl.len(), base=c("other").sum())
        .sort("week_id")
    )
    d, n = per["d"].to_numpy(), per["n"].to_numpy().astype(float)
    lo, hi = block_interval(d, n, seed=0)
    base = per["base"].sum() / n.sum()
    return {
        "rows": int(n.sum()),
        "gain": float(100 * d.sum() / n.sum() / base),
        "lo": float(100 * lo / base),
        "hi": float(100 * hi / base),
    }


def fmt(g: dict) -> str:
    return f"{g['gain']:+.2f}% ({g['lo']:+.2f} to {g['hi']:+.2f})"


def by(a: pl.DataFrame, b: pl.DataFrame, column: str) -> dict:
    """The gain within each value of `column` (season, position)."""
    return {
        v: round(gain(a.filter(c(column) == v), b)["gain"], 2)
        for v in sorted(paired(a, b)[column].unique().to_list())
    }


def summary(d: pl.DataFrame) -> dict:
    d = d.drop_nulls("loss")
    return {"rows": d.height, "score": float(d["loss"].mean()), "cover": float(d["cover"].mean())}


def on_rows(d: pl.DataFrame, rows: pl.DataFrame) -> pl.DataFrame:
    return d.join(rows.select(KEYS), on=KEYS, how="semi")


def shuffled(f: pl.DataFrame, cols: Sequence[str], seed: int, team: bool = False) -> pl.DataFrame:
    """A signal-free copy of `cols`, moved together: among the rows of a week and position, or
    (`team`) among the team-games of a week for a team's value."""
    rng = np.random.default_rng(seed)
    cols = list(cols)
    if team:
        t = f.group_by("game_id", "team").agg(c("week_id").first(), *[c(x).first() for x in cols])
        t = t.sort("week_id", "game_id", "team").with_columns(_r=pl.Series(rng.random(t.height)))
        values = t.sort("week_id", "_r").select(cols)
        t = t.select("game_id", "team").hstack(values)
        return f.drop(cols).join(t, on=["game_id", "team"], how="left", maintain_order="left")
    g = f.with_columns(_r=pl.Series(rng.random(f.height))).with_row_index("_i")
    slots = g.sort("week_id", "position", "_i")["_i"]
    values = g.sort("week_id", "position", "_r").select(cols).with_columns(slots).sort("_i")
    return f.with_columns(values[x] for x in cols)


def planted(f: pl.DataFrame, col: str, size: float, target: str = "y") -> pl.DataFrame:
    """A known effect: `size` points per standard deviation of `col` added to the outcome."""
    x = c(col).cast(pl.Float64).fill_null(0).fill_nan(0)
    z = (x - x.mean()) / (x.std() + 1e-9)
    return f.with_columns((c(target) + size * z).alias(target))
