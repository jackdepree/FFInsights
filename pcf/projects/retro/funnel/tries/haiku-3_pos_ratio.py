"""Position calibration: each position's actual-to-shipped ratio over the last two seasons scales its shipped numbers."""

import polars as pl

c = pl.col
BANK = {}


def _ratios(past: pl.DataFrame, season: int) -> None:
    h = past.filter(c("played") & (c("season") >= season - 2) & c("shipped_targets").is_not_null())
    g = h.group_by("pos").agg(
        rt=(c("targets").fill_null(0).sum() + 1.0) / (c("shipped_targets").fill_null(0).sum() + 1.0),
        rc=(c("carries").fill_null(0).sum() + 1.0) / (c("shipped_carries").fill_null(0).sum() + 1.0),
    )
    BANK[season] = {p: (rt, rc) for p, rt, rc in g.iter_rows()}


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = int(now["season"].max())
    if season not in BANK:
        _ratios(past, season)
    table = BANK[season]
    pos = now["pos"].to_list()
    rt = pl.Series([table.get(p, (1.0, 1.0))[0] for p in pos], dtype=pl.Float64)
    rc = pl.Series([table.get(p, (1.0, 1.0))[1] for p in pos], dtype=pl.Float64)
    return now.select(
        "gsis_id",
        "game_id",
        t_pos=c("shipped_targets").fill_null(0) * pl.lit(rt),
        c_pos=c("shipped_carries").fill_null(0) * pl.lit(rc),
    )
