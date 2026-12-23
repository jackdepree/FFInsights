"""Role overlap, fitted (v2): each position's target and carry shares regressed on how many RB, WR and TE mates were out (not played, one definition in every season; earlier seasons only, once a season); now, the expected mates out times those weights."""

import numpy as np
import polars as pl

c = pl.col
POS = ["RB", "WR", "TE"]
FIT: dict = {}


def _pivot_counts(df: pl.DataFrame, col: str) -> pl.DataFrame:
    w = df.group_by("team", "game_id", "pos").agg(v=c(col).sum()).pivot(
        index=["team", "game_id"], on="pos", values="v", aggregate_function="first"
    )
    for p in POS:
        if p not in w.columns:
            w = w.with_columns(pl.lit(0.0).alias(p))
    return w.select("team", "game_id", *POS).fill_null(0.0)


def _fit(past: pl.DataFrame, season: int) -> dict:
    if season in FIT:
        return FIT[season]
    ins = past.with_columns(out=(~c("played")).cast(pl.Float64))
    cnt = _pivot_counts(ins, "out").rename({p: "m_" + p for p in POS})
    p = ins.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0)).join(
        cnt, on=["team", "game_id"], how="left"
    )
    p = p.with_columns(
        ts=c("targets") / c("team_targets").clip(1),
        cs=c("carries") / c("team_carries").clip(1),
    )
    out: dict = {}
    for pos in POS:
        d = p.filter(c("pos") == pos).fill_null(0.0)
        X = np.column_stack([np.ones(d.height)] + [d["m_" + q].to_numpy().astype(float) for q in POS])
        for key in ("ts", "cs"):
            if d.height < 200:
                b = np.zeros(3)
            else:
                b = np.linalg.lstsq(X, d[key].to_numpy().astype(float), rcond=None)[0][1:]
            out[(pos, key)] = [float(v) for v in b]
    FIT[season] = out
    return out


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    season = int(now["season"].min())
    coef = _fit(past, season)
    nw = now.with_columns(xo=(1 - c("p_active").fill_null(1.0)).clip(0.0, 1.0))
    ex = _pivot_counts(nw, "xo").rename({p: "e_" + p for p in POS})
    nw = nw.join(ex, on=["team", "game_id"], how="left", maintain_order="left")
    nw = nw.with_columns(
        [(c("e_" + q) - pl.when(c("pos") == q).then(c("xo")).otherwise(0.0)).alias("m_" + q) for q in POS]
    )
    parts = []
    for pos in POS:
        bt, bc = coef[(pos, "ts")], coef[(pos, "cs")]
        d = nw.filter(c("pos") == pos).with_columns(
            t_xreg=(c("m_RB") * bt[0] + c("m_WR") * bt[1] + c("m_TE") * bt[2]) * c("team_targets_fc"),
            c_xreg=(c("m_RB") * bc[0] + c("m_WR") * bc[1] + c("m_TE") * bc[2]) * c("team_carries_fc"),
        )
        parts.append(d.select("gsis_id", "game_id", "t_xreg", "c_xreg"))
    return pl.concat(parts)
