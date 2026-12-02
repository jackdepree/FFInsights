"""The season plus-minus (seat racing, method 2; decision 0064, calls 17-18): each season, a ridge on
every dropback's pressure over expected (the defense's habit out): the offensive linemen on the
field and the passer, +1 each, no intercept. A player's value `pm` is his coefficient in points of
pressure rate a dropback (above 0: more pressure than the average, worse for a lineman).

The strength is picked walk-forward: season s's fit uses the strength with the least held-out error
(5 folds of games) summed over seasons up to s, so a value made from season s reads nothing later.
Retrospective (participation): it feeds the in-season rating only from completed seasons.
"""

# ruff: noqa: E501

from __future__ import annotations

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

from pcf.experts.line_play import common as K
from pcf.experts.line_play import data as D
from pcf.experts.line_play import frame as F

c = pl.col
ALPHAS = (100.0, 300.0, 1000.0, 3000.0)


def design(ids: list[list[str]], qbs: list[str]) -> tuple[sp.csr_matrix, list[str]]:
    names = sorted({p for row in ids for p in row} | {f"QB:{q}" for q in qbs})
    ix = {n: i for i, n in enumerate(names)}
    ri, ci = [], []
    for k, (row, q) in enumerate(zip(ids, qbs, strict=True)):
        for p in row:
            ri.append(k)
            ci.append(ix[p])
        ri.append(k)
        ci.append(ix[f"QB:{q}"])
    return sp.csr_matrix((np.ones(len(ri)), (ri, ci)), shape=(len(ids), len(names))), names


def plays() -> pl.DataFrame:
    """Dropbacks 2016 on with their poe (the target's: the defense's season habit out) and linemen."""
    d = F.dropback_frame().filter(c("pres").is_not_null(), c("passer_player_id").is_not_null())
    g = F.team_games().select("game_id", "team", "p_loo")
    d = d.join(g.rename({"team": "posteam"}), on=["game_id", "posteam"], how="inner").with_columns(
        poe=c("p_res") - c("p_loo")
    )
    lines = D.load("play_lines").rename({"team": "posteam"}).drop("season")
    return d.join(lines, on=["game_id", "play_id", "posteam"], how="inner").select(
        "season", "game_id", "posteam", "passer_player_id", "ids", "poe"
    )


def values(refresh: bool = False) -> pl.DataFrame:
    """Per season: every lineman's and passer's `pm` (points of pressure rate), the strength used
    and his dropbacks on the field. Cached."""
    path = D.cache_dir() / "ridge_values.parquet"
    if path.exists() and not refresh:
        return pl.read_parquet(path)
    r = plays()
    g = K.rng(7)
    cv = {a: 0.0 for a in ALPHAS}
    out = []
    for s in sorted(r["season"].unique().to_list()):
        x = r.filter(c("season") == s)
        X, names = design(x["ids"].to_list(), x["passer_player_id"].to_list())
        y = x["poe"].to_numpy()
        ug = np.unique(x["game_id"].to_numpy())
        fold = dict(zip(ug, g.integers(0, 5, len(ug)), strict=True))
        f = np.array([fold[q] for q in x["game_id"].to_numpy()])
        for a in ALPHAS:
            for k in range(5):
                m = Ridge(alpha=a, fit_intercept=False).fit(X[f != k], y[f != k])
                cv[a] += float(np.sum((y[f == k] - m.predict(X[f == k])) ** 2))
        best = min(ALPHAS, key=lambda a: cv[a])
        m = Ridge(alpha=best, fit_intercept=False).fit(X, y)
        cnt = np.asarray(X.sum(0)).ravel()
        out.append(pl.DataFrame({"pid": names, "pm": 100 * m.coef_, "season": [s] * len(names),
                                 "alpha": [best] * len(names), "db_on": cnt}))  # fmt: skip
    v = pl.concat(out).with_columns(
        qb=c("pid").str.starts_with("QB:"), pid=c("pid").str.replace("^QB:", "")
    )
    v.write_parquet(path)
    return v
