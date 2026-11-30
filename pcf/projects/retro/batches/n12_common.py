# ruff: noqa: E501
"""Night batch N12 (environment v2): what the batch's scripts share. Environment's own package
reads the data and fits the walks (`pcf.experts.environment`); this only builds the build's frames
the same way `run.mix` and `run.totals` do, so each script starts from the shipped rows."""

from __future__ import annotations

import polars as pl

from pcf.config import get_config
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
SEED = get_config().seed
TEST = list(S.TEST)
EARLIER = list(S.EARLIER)


def load() -> tuple[pl.DataFrame, pl.DataFrame]:
    v = D.view()
    g = D.games(v)
    return g, D.team_games(v, g)


def base_cols(o: str) -> list[str]:
    return [f"{o}_prior", f"{o}_opp", "spread", "total_line"]


def mix_rows(t: pl.DataFrame, o: str) -> pl.DataFrame:
    """The play-mix rows for outcome `o`, as `run.mix` builds them."""
    b = base_cols(o)
    return L.with_bands(t.filter(c("has_weather") & c(o).is_not_null() & c(o).is_finite()).drop_nulls(b))


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def board_seasons(board, frame: pl.DataFrame, fill: float | None = None, beside=()) -> dict[int, float]:
    """Each season's share of the crude forecast's squared error that `frame`'s columns remove on a
    yardstick board (W13), the same forecasts `score_input` scores."""
    cols = [k for k in frame.columns if k not in board.keys]
    feats = board.features.join(frame, on=board.keys, how="left").with_columns(
        c(k).fill_null(c(k).median() if fill is None else fill) for k in cols
    )
    added = tuple(sorted(beside))
    crude = board.forecast(added).select(*board.keys, "season", "y", base="mean")
    new = board.forecast(added, extra=cols, feats=feats).select(*board.keys, "mean")
    d = crude.join(new, on=board.keys, how="inner").drop_nulls(["y", "mean", "base"])
    agg = d.group_by("season").agg(a=((c("mean") - c("y")) ** 2).sum(), b=((c("base") - c("y")) ** 2).sum()).sort("season")
    return {int(s): float(1 - a / b) for s, a, b in agg.iter_rows()}
