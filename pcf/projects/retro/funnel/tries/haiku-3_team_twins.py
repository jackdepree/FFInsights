"""Team twins: past team-weeks with similar team volume and defence set the team's miss ratio, which scales each shipped number."""

import polars as pl
from scipy.spatial import cKDTree

c = pl.col
LOOK = ["team_targets_fc", "team_carries_fc", "o_a_targets_r", "o_a_carries_r"]
K = 20


def _bank(past: pl.DataFrame):
    tw = (
        past.filter(c("team_targets").is_not_null() & c("team_carries").is_not_null())
        .group_by(["season", "week", "team"], maintain_order=True)
        .agg(
            team_targets_fc=c("team_targets_fc").first(),
            team_carries_fc=c("team_carries_fc").first(),
            o_a_targets_r=c("o_a_targets_r").first(),
            o_a_carries_r=c("o_a_carries_r").first(),
            at=c("team_targets").first(),
            ac=c("team_carries").first(),
        )
        .drop_nulls()
        .sort(["season", "week", "team"])
    )
    if tw.height < 50:
        return None
    X = tw.select([c(x).cast(pl.Float64) for x in LOOK]).to_numpy()
    mean, scale = X.mean(axis=0), X.std(axis=0) + 1e-9
    rt = ((tw["at"].cast(pl.Float64) + 0.5) / (tw["team_targets_fc"].cast(pl.Float64) + 0.5)).to_numpy()
    rc = ((tw["ac"].cast(pl.Float64) + 0.5) / (tw["team_carries_fc"].cast(pl.Float64) + 0.5)).to_numpy()
    return (cKDTree((X - mean) / scale), mean, scale, rt, rc)


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    # rebuilt from `past` each week, so nothing from a later week can leak in
    base = now.select("gsis_id", "game_id")
    bank = _bank(past)
    if bank is None:
        return base.with_columns(
            t_team=now["shipped_targets"].fill_null(0), c_team=now["shipped_carries"].fill_null(0)
        )
    tree, mean, scale, rt, rc = bank
    Q = now.select([c(x).cast(pl.Float64).fill_null(0) for x in LOOK]).to_numpy()
    _, nb = tree.query((Q - mean) / scale, k=min(K, len(rt)))
    t = now["shipped_targets"].fill_null(0).to_numpy().astype(float)
    k = now["shipped_carries"].fill_null(0).to_numpy().astype(float)
    return base.with_columns(
        t_team=pl.Series(t * rt[nb].mean(axis=1)),
        c_team=pl.Series(k * rc[nb].mean(axis=1)),
    )
