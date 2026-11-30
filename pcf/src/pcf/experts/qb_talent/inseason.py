"""The in-season update: the next game and the rest of the season (the brief's three rungs;
decision 0061, calls 12-15).

Rows are every QB game with a dropback, in time order; each forecast uses only games before it.
Scored on QB games with 15+ dropbacks, the squared error weighted by that game's dropbacks (the
next game), or by his remaining dropbacks (the rest of the season: his EPA per dropback over this
game and every later game that season). Every forecast's last step is one slope fit on earlier
seasons' rows, so a rung wins by what it reads, not by its scale.

1. **Rung 1, the brief's first update:** his season-start value (last season's M1 times the second
   pull's slope, 0 without a 200+ season) carried as k dropbacks of prior, then this season's
   earlier dropbacks through the same shrink.
2. **Rung 2 (I221):** this season's earlier dropbacks and the two seasons before, weighted 1, delta
   and delta^2, shrunk by k, beside the opponent's pooled allowed rate (this season's earlier games
   and half of last season's, shrunk by kd). delta and kd are chosen walk-forward.
3. **Rung 3 (I224):** his pre-game rating plus the defense's, the drifts chosen walk-forward.
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import rating as R
from pcf.validation import stabilize as st

c = pl.col
LO = {"how": "left", "maintain_order": "left"}
DELTAS = (0.0, 0.25, 0.5, 0.75, 1.0)
KDS = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)
N_DEFAULT = 30.0


def rating_inputs(g: pl.DataFrame, s: pl.DataFrame) -> tuple[float, float]:
    """sig2 (the per-dropback noise) and tau2 (a new QB's spread), both from 2006, the first
    season, which no test or earlier-check season reads before it's over."""
    d = D.load("dropbacks").filter(c("season") == D.FIRST)
    sig2 = float(d["epa_x"].var())
    pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
    return sig2, sig2 / pull.k(D.FIRST)


def frame(g: pl.DataFrame, s: pl.DataFrame, pre: pl.DataFrame) -> pl.DataFrame:
    """Per QB game: this season's earlier sums, the two seasons before, the defense's, the rest of
    the season, and the rating's pre-game values."""
    g = g.filter(c("db") > 0).sort("kickoff", "game_id", "id")
    cols = ("db", "epa_x", "run_n")
    g = g.with_columns(
        *[(c(x).cum_sum().over("season", "id") - c(x)).alias(f"pre_{x}") for x in cols],
        *[(c(x).sum().over("season", "id")).alias(f"tot_{x}") for x in cols],
        pre_games=pl.int_range(pl.len()).over("season", "id"),
    )
    for j in (1, 2):
        g = g.join(s.select(c("season") + j, "id", *[c(x).alias(f"h{j}_{x}") for x in ("db", "epa_x", "run_n", "n_games")]),
                   on=["season", "id"], **LO)  # fmt: skip
    dg = (
        g.group_by("season", "game_id", "defteam").agg(ae=c("epa_x").sum(), an=c("db").sum(), k_=c("kickoff").min())
        .sort("k_", "game_id")
        .with_columns(pre_ae=c("ae").cum_sum().over("season", "defteam") - c("ae"),
                      pre_an=c("an").cum_sum().over("season", "defteam") - c("an"))
    )  # fmt: skip
    ds = dg.group_by("season", "defteam").agg(h_ae=c("ae").sum(), h_an=c("an").sum())
    dg = dg.join(ds.with_columns(c("season") + 1), on=["season", "defteam"], **LO)
    g = g.join(dg.select("game_id", "defteam", "pre_ae", "pre_an", "h_ae", "h_an"), on=["game_id", "defteam"], **LO)
    g = g.join(pre.select("game_id", "id", "pre_q", "var_q", "pre_d", "var_d", "drifts"), on=["game_id", "id"], **LO)
    fill = [x for x in g.columns if x.startswith(("h1_", "h2_", "pre_", "h_"))]
    g = g.with_columns([c(x).fill_null(0.0) for x in fill])
    return g.with_columns(
        y=c("epa_x") / c("db"),
        rest_n=c("tot_db") - c("pre_db"),
        rest_y=(c("tot_epa_x") - c("pre_epa_x")) / (c("tot_db") - c("pre_db")),
    )


def season_start(s: pl.DataFrame, g: pl.DataFrame) -> dict:
    """b_T, the second pull's slope for season T (pairs with targets before T), and the M1 pull."""
    pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
    from pcf.experts.qb_talent import nextseason as N

    p = N.pairs(s, pull, K.FLOOR)
    coefs = K.walk_coefs(p["m1"].to_numpy(), p["y"].to_numpy(), p["w"].to_numpy().astype(float), p["target"].to_numpy())
    return {"pull": pull, "b": {t: float(v[0]) for t, v in coefs.items()}}


def walk(x, y, w, season) -> np.ndarray:
    return K.walk_ols(np.nan_to_num(np.asarray(x, float)), y, w, season)


def choose(cands: dict, y, w, season, order) -> tuple[np.ndarray, dict]:
    """Per season: the candidate (a design) whose fit on earlier seasons has the least in-sample
    error there (ties to the earlier, simpler one)."""
    fc = np.full(len(y), np.nan)
    pick = {}
    for T in np.unique(season):
        tr = (season < T) & np.isfinite(y)
        if tr.sum() < K.MIN_FIT:
            continue
        best, bkey = None, order[0]
        for key in order:
            X = np.nan_to_num(np.asarray(cands[key], float)).reshape(len(y), -1)
            b = st.wls(X[tr], y[tr], w[tr])
            e = float(np.sum(w[tr] * (y[tr] - X[tr] @ b) ** 2))
            if best is None or e < best - 1e-9:
                best, bkey = e, key
        pick[int(T)] = bkey
        fc[season == T] = K.walk_ols(np.nan_to_num(np.asarray(cands[bkey], float)), y, w, season)[season == T]
    return fc, pick


def rungs(fr: pl.DataFrame, start: dict, target: str = "next") -> dict:
    """The three rungs' walked forecasts for every row of `fr` (fit on rows with 15+ dropbacks
    from earlier seasons, of the chosen target)."""
    season = fr["season"].to_numpy()
    pull, b = start["pull"], start["b"]
    k = np.array([pull.k(int(t) - 1) if t > D.FIRST else np.nan for t in season])
    k = np.where(np.isfinite(k), k, np.nanmedian(k))
    mu1 = np.array([pull.mu_of(int(t) - 1) for t in season])
    n1, e1 = fr["h1_db"].to_numpy(), fr["h1_epa_x"].to_numpy()
    m_last = np.where(n1 >= K.FLOOR, n1 / (n1 + k) * (e1 / np.maximum(n1, 1) - np.nan_to_num(mu1)), 0.0)
    prior = np.array([b.get(int(t), 0.0) for t in season]) * m_last
    n0, e0 = fr["pre_db"].to_numpy(), fr["pre_epa_x"].to_numpy()
    if target == "next":
        y, w = fr["y"].to_numpy(), fr["db"].to_numpy().astype(float)
    else:
        y, w = fr["rest_y"].to_numpy(), fr["rest_n"].to_numpy().astype(float)
    fit = (fr["db"].to_numpy() >= K.GAME_FLOOR) & np.isfinite(y)
    yf = np.where(fit, y, np.nan)
    out = {"y": y, "w": w, "season": season, "ids": fr["id"].to_numpy(), "scored": fit}
    x1 = (k * prior + e0) / (k + n0)
    out["x1"] = x1
    out["r1"] = walk(x1, yf, w, season)
    pools = {}
    for dl in DELTAS:
        num = e0 + dl * fr["h1_epa_x"].to_numpy() + dl**2 * fr["h2_epa_x"].to_numpy()
        den = n0 + dl * fr["h1_db"].to_numpy() + dl**2 * fr["h2_db"].to_numpy()
        pools[dl] = num / (den + k)
    opp = {kd: ((fr["pre_ae"] + 0.5 * fr["h_ae"]) / (fr["pre_an"] + 0.5 * fr["h_an"] + kd)).to_numpy() for kd in KDS}
    cands = {(dl, kd): np.column_stack([pools[dl], opp[kd]]) for dl in DELTAS for kd in KDS}
    order = [(dl, kd) for kd in (1000.0, 500.0, 2000.0, 250.0, 4000.0, 8000.0) for dl in DELTAS]
    out["r2"], out["r2_pick"] = choose(cands, yf, w, season, order)
    out["pool_only"], out["pool_pick"] = choose(pools, yf, w, season, list(DELTAS))
    pq, pdf = fr["pre_q"].to_numpy(), fr["pre_d"].to_numpy()
    out["r3"] = walk(pq + pdf, yf, w, season)
    out["r3_no_opp"] = walk(pq, yf, w, season)
    out["r3_slope"] = K.walk_coefs(np.nan_to_num(pq + pdf), yf, w, season)
    out["pools"], out["opp"] = pools, opp
    return out


def rating_range(fr: pl.DataFrame, o: dict, sig2: float) -> dict:
    """The rating's 80% range for the next game: b^2 (var_q + var_d) + sig2 / expected dropbacks
    (his dropbacks a game so far, else last season's, else 30)."""
    season = o["season"]
    slope = np.array([o["r3_slope"].get(int(t), [np.nan])[0] for t in season])
    ng = fr["pre_games"].to_numpy()
    nexp = np.where(ng > 0, fr["pre_db"].to_numpy() / np.maximum(ng, 1),
                    np.where(fr["h1_n_games"].to_numpy() > 0, fr["h1_db"].to_numpy() / np.maximum(fr["h1_n_games"].to_numpy(), 1), N_DEFAULT))  # fmt: skip
    nexp = np.maximum(nexp, 5.0)
    var = slope**2 * (fr["var_q"].to_numpy() + fr["var_d"].to_numpy()) + sig2 / nexp
    sd = np.sqrt(var)
    return {"sd": sd, "nexp": nexp, "lo": o["r3"] - K.Z80 * sd, "hi": o["r3"] + K.Z80 * sd}


def run_all(g: pl.DataFrame | None = None) -> dict:
    g = D.qb_games() if g is None else g
    s = D.qb_seasons(g)
    sig2, tau2 = rating_inputs(g, s)
    a = R.arrays(g.filter(c("db") > 0))
    seasons = list(range(D.FIRST + 1, D.LAST + 1))
    pre, ends, pick = R.walk_forward(a, tau2, sig2, [D.FIRST, *seasons])
    fr = frame(g, s, pre)
    start = season_start(s, g)
    return {"frame": fr, "sig2": sig2, "tau2": tau2, "ends": ends, "drifts": pick, "start": start,
            "next": rungs(fr, start, "next"), "rest": rungs(fr, start, "rest")}  # fmt: skip
