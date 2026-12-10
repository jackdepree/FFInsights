# ruff: noqa: E501, I001
"""qb-talent build 2: shared pieces (BUILD2_BETS.md). Import after seal()."""

from __future__ import annotations

import urllib.request

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.qb_talent import common as K

c = pl.col
URL = "https://github.com/nflverse/nflverse-data/releases/download/espn_data/qbr_week_level.parquet"
LAST = 2024
DRAWS = 2000


def gain_by(y, w, base, model, cluster, draws: int = DRAWS, seed: int = 0) -> dict:
    """1 - weighted squared error of model / base, with a 90% interval resampling season-weeks."""
    y, w, base, model = (np.asarray(a, float) for a in (y, w, base, model))
    ok = np.isfinite(y) & np.isfinite(base) & np.isfinite(model) & np.isfinite(w)
    y, w, base, model, cl = y[ok], w[ok], base[ok], model[ok], np.asarray(cluster)[ok]
    eb, em = w * (y - base) ** 2, w * (y - model) ** 2
    _, inv = np.unique(cl, return_inverse=True)
    a, b = np.bincount(inv, em), np.bincount(inv, eb)
    idx = np.random.default_rng(get_config().seed + seed).integers(0, len(a), (draws, len(a)))
    gs = 1 - a[idx].sum(1) / b[idx].sum(1)
    lo, hi = np.percentile(gs, [5, 95])
    return {"gain": float(1 - em.sum() / eb.sum()), "lo": float(lo), "hi": float(hi), "n": int(ok.sum())}


def fmt(g: dict) -> str:
    return f"{100 * g['gain']:+.2f}% ({100 * g['lo']:+.2f} to {100 * g['hi']:+.2f}), n {g['n']}"


def qbr_games() -> pl.DataFrame:
    """ESPN's QBR per QB game, joined to a gsis id (D9's loader). Regular season, through LAST."""
    path = get_config().zone("raw") / "espn_qbr" / "qbr_week_level.parquet"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, path)
    q = (pl.scan_parquet(path).filter((c("season") <= LAST) & (c("season_type") == "Regular"))
         .select("season", "week_num", "player_id", "qbr_total", "qbr_raw", "qb_plays").collect())
    ids = (pl.scan_csv(get_config().zone("raw") / "nflverse" / "player_ids" / "db_playerids.csv", infer_schema_length=0, null_values="NA")
           .select("espn_id", "gsis_id").collect().drop_nulls().unique("espn_id"))
    out = q.join(ids, left_on="player_id", right_on="espn_id", how="left").drop_nulls("gsis_id")
    return out.select(id="gsis_id", season=c("season").cast(pl.Int32), week=c("week_num").cast(pl.Int32), qbr=c("qbr_total"), qbr_raw=c("qbr_raw"), plays=c("qb_plays"))


def qbr_before(rows: pl.DataFrame, qbr: pl.DataFrame, col: str = "qbr", window: int = 8) -> np.ndarray:
    """For rows (id, season, week): the play-weighted mean of `col` over his last `window` QBR
    games strictly before (season, week), across seasons; NaN if none. Also returns the count."""
    by = {k[0]: v for k, v in qbr.sort("season", "week").group_by("id", maintain_order=True)}
    out = np.full(rows.height, np.nan)
    cnt = np.zeros(rows.height)
    ids, sea, wk = rows["id"].to_list(), rows["season"].to_list(), rows["week"].to_list()
    cache = {}
    for i, (q, s, w) in enumerate(zip(ids, sea, wk)):
        if q not in by:
            continue
        if q not in cache:
            d = by[q]
            cache[q] = (d["season"].to_numpy() * 100 + d["week"].to_numpy(), d[col].to_numpy().astype(float), d["plays"].to_numpy().astype(float))
        key, v, p = cache[q]
        n = int(np.searchsorted(key, s * 100 + w, side="left"))
        lo = max(0, n - window)
        vv, pp = v[lo:n], p[lo:n]
        m = np.isfinite(vv) & np.isfinite(pp) & (pp > 0)
        if m.any():
            out[i] = float(np.average(vv[m], weights=pp[m]))
            cnt[i] = float(m.sum())
    return out, cnt


def seed_mean(preds: list[pl.DataFrame], keys: list[str]) -> pl.DataFrame:
    """Forecasts averaged over seeds (decision 0083: the verdict is read from the five seeds together)."""
    p = pl.concat(preds)
    cols = [x for x in ("mean", "q10", "q50", "q90") if x in p.columns]
    return p.group_by(keys, maintain_order=True).agg([*[c(x).mean() for x in cols], c("y").first(), *[c(x).first() for x in p.columns if x not in (*keys, *cols, "y")]])
