"""Rank, not level, for carries: his last-8 games' share of team carries read through the share each carry rank on his team got that season."""

import polars as pl

c = pl.col
_TABLE = {}


def _ranked(df: pl.DataFrame) -> pl.DataFrame:
    p = df.filter(c("played") & c("pos").is_in(["RB", "WR", "TE"]) & (c("team_carries") > 0))
    return p.with_columns(rk=c("carries").rank("min", descending=True).over(["game_id", "team"]).clip(1, 4))


def _table(past: pl.DataFrame, season: int) -> pl.DataFrame:
    if season not in _TABLE:
        prior = past.filter(c("season") < season)
        _TABLE[season] = (
            _ranked(prior)
            .group_by(["pos", "rk"])
            .agg(sh=(c("carries") / c("team_carries")).mean())
        )
    return _TABLE[season]


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = int(now["season"][0])
    tb = _table(past, season)
    rr = (
        _ranked(past)
        .join(tb, on=["pos", "rk"], how="left")
        .group_by("gsis_id")
        .agg(sh_rank=c("sh").tail(8).mean())
    )
    r = now.join(rr, on="gsis_id", how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", c_rank=c("sh_rank") * c("team_carries_fc"))
