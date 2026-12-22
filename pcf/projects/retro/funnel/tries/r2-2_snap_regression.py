"""Learned snap forecast: a ridge fit, per position and season, of each player's snap share on his participation forecast, recent snap averages, last game, experience and chance of being active, on earlier seasons only; its prediction is taken as a ratio to participation's snap share."""

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge

c = pl.col
FEATS = ["snap_hat", "snap_r8", "snap_last", "hist", "years_exp", "p_active"]
_FIT = {}


def _prep(df: pl.DataFrame) -> pl.DataFrame:
    return df.with_columns(
        snap_hat=c("snap_hat").fill_null(c("snap_r8")).fill_null(0.0),
        snap_r8=c("snap_r8").fill_null(0.0),
        snap_last=c("snap_last").fill_null(0.0),
        hist=c("hist").fill_null(0).cast(pl.Float64),
        years_exp=c("years_exp").fill_null(0).cast(pl.Float64),
        p_active=c("p_active").fill_null(1.0),
    )


def _models(past: pl.DataFrame, season: int) -> dict:
    if season not in _FIT:
        tr = _prep(past.filter(c("played") & c("snap_share").is_not_null() & (c("season") < season)))
        models = {}
        for pos in ["RB", "WR", "TE"]:
            d = tr.filter(c("pos") == pos)
            models[pos] = Ridge(alpha=1.0, fit_intercept=True).fit(
                d.select(FEATS).to_numpy(), d["snap_share"].to_numpy()
            )
        _FIT[season] = models
    return _FIT[season]


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_learn=c("shipped_targets").fill_null(0.0) * adj,
        c_learn=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = int(now["season"][0])
    models = _models(past, season)
    r = _prep(now)
    parts = []
    for pos, m in models.items():
        sub = r.filter(c("pos") == pos)
        if sub.height == 0:
            continue
        pred = np.clip(m.predict(sub.select(FEATS).to_numpy()), 0.0, 1.0)
        parts.append(sub.select("gsis_id", "game_id", pred=pl.Series(pred)))
    pred_df = pl.concat(parts) if parts else pl.DataFrame(schema={"gsis_id": pl.String, "game_id": pl.String, "pred": pl.Float64})
    out = now.join(pred_df, on=["gsis_id", "game_id"], how="left", maintain_order="left")
    sh = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    out = out.with_columns(ratio=(c("pred") / sh).fill_null(1.0).clip(0.5, 1.5))
    return _out(out)
