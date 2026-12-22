"""Rank, not level: his last-8 games' share of team targets read through the share each rank on his team got that season."""

import polars as pl

c = pl.col
_TABLE = {}


def _ranked(df: pl.DataFrame) -> pl.DataFrame:
    p = df.filter(c("played") & c("pos").is_in(["RB", "WR", "TE"]) & (c("team_targets") > 0))
    return p.with_columns(rk=c("targets").rank("min", descending=True).over(["game_id", "team"]).clip(1, 6))


def _table(past: pl.DataFrame, season: int) -> pl.DataFrame:
    if season not in _TABLE:
        prior = past.filter(c("season") < season)
        _TABLE[season] = (
            _ranked(prior)
            .group_by(["pos", "rk"])
            .agg(sh=(c("targets") / c("team_targets")).mean())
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
    return r.select("gsis_id", "game_id", t_rank=c("sh_rank") * c("team_targets_fc"))
