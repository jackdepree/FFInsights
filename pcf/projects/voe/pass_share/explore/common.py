# ruff: noqa: E501
"""Shared pieces of the pass-sharing tests (RULES.md): the priced plays and their two parts, the
crossed share fit (REML), and the planted-effect generator. Nothing here compares outcomes.

Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR set.
"""

from __future__ import annotations

import numpy as np
import polars as pl
import scipy.sparse as sp
from scipy.optimize import minimize
from scipy.sparse.linalg import splu

from pcf.config import get_config
from pcf.experts.voe import data as D
from pcf.experts.voe import outcome as O

c = pl.col
INTERIM = get_config().zone("interim")
TABLES = INTERIM.parent / "tables"
OUT = INTERIM / "voe_share_design"
OUT.mkdir(parents=True, exist_ok=True)
BANDS = [0, 5, 10, 20]  # depth bands: behind the line, 0-4, 5-9, 10-19, 20+


def read(t: str, lo: int = 2016) -> pl.DataFrame:
    fs = sorted((TABLES / t).glob("season=*/*.parquet")) or sorted((TABLES / t).rglob("*.parquet"))
    f = pl.concat([pl.read_parquet(x) for x in fs], how="diagonal_relaxed")
    return f.filter(c("season").is_between(lo, 2024))


def positions() -> pl.DataFrame:
    w = read("roster_week").drop_nulls("position")
    return (w.group_by("gsis_id", "season").agg(p=c("position").mode().sort().first())
            .with_columns(p=pl.when(c("p").is_in(["WR", "TE"])).then("p")
                          .when(c("p").is_in(["RB", "FB"])).then(pl.lit("RB")).otherwise(pl.lit("other")),
                          season=c("season").cast(pl.Int32)))  # fmt: skip


# ---------------------------------------------------------------- prices and parts
def price() -> pl.DataFrame:
    """Every 2016-2024 pass play with `sresid` and, for targeted ones, y, A, B (and A2, B2: the
    first down's step left in A). The smoothing model is fit once, on 2016-2024 (RULES)."""
    p = pl.read_parquet(D.cache_dir() / "plays.parquet").filter(c("season") <= 2024)
    p = p.with_columns(*[c(x).fill_null(0.0) for x in sorted(set(O.PASS_P + O.RUN_P))])
    smoothed = np.zeros(p.height)
    models = {}
    for flag, parts in ((1.0, O.PASS_P), (0.0, O.RUN_P)):
        cols = [*parts, *D.SIT]
        m = (p["pass"] == flag).to_numpy()
        tr = m & (p["season"] >= 2016).to_numpy()
        models[flag] = O._hgb().fit(p.filter(pl.Series(tr)).select(cols).to_numpy(), p["epa"].to_numpy()[tr])
        smoothed[m] = models[flag].predict(p.filter(pl.Series(m)).select(cols).to_numpy())
        print(f"smoothing model, pass={flag}: fit", flush=True)
    p = p.with_columns(smoothed=pl.Series(smoothed))
    sit = O.situation(p, "smoothed").select("game_id", "play_id", sresid="r_smoothed")
    print("situation expectation: fit", flush=True)

    # the after-catch part: the price at the real yards after the catch less at the expected yards
    comp = p.filter((c("pass") == 1) & (c("complete_pass") == 1) & c("pcf_xyac").is_not_null() & (c("sack") == 0))
    cols = [*O.PASS_P, *D.SIT]
    at_catch = (c("air_yards") >= c("ydstogo")).cast(pl.Float64)
    f = models[1.0]
    real = f.predict(comp.select(cols).to_numpy())
    ref = comp.with_columns(yards_after_catch=c("pcf_xyac"), first_down=at_catch)
    ref = f.predict(ref.select(cols).to_numpy())
    flat = comp.with_columns(first_down=at_catch)
    flat = f.predict(flat.select(cols).to_numpy())
    comp = comp.select("game_id", "play_id", "season", "air_yards").with_columns(
        Br=pl.Series(real - ref), Br2=pl.Series(flat - ref),
        band=c("air_yards").cut(BANDS, left_closed=True).to_physical())  # fmt: skip
    centre = pl.concat([
        comp.filter(c("season") < s).group_by("band").agg(m=c("Br").mean(), m2=c("Br2").mean())
        .with_columns(season=pl.lit(s, comp["season"].dtype)) for s in range(2016, 2025)])  # fmt: skip
    comp = comp.filter(c("season") >= 2016).join(centre, on=["season", "band"], how="left").select(
        "game_id", "play_id", B=c("Br") - c("m"), B2=c("Br2") - c("m2"))

    q = p.filter((c("pass") == 1) & (c("season") >= 2016)).join(sit, on=["game_id", "play_id"])
    q = q.join(comp, on=["game_id", "play_id"], how="left").with_columns(
        targeted=c("receiver_player_id").is_not_null() & c("passer_player_id").is_not_null() & (c("sack") == 0),
        season=c("season").cast(pl.Int32))  # fmt: skip
    avg = q.filter("targeted").group_by("season").agg(avg=c("sresid").mean())
    q = q.join(avg, on="season").with_columns(
        y=pl.when("targeted").then(c("sresid") - c("avg")).otherwise(c("sresid")),
        B=pl.when("targeted").then(c("B").fill_null(0.0)).otherwise(0.0),
        B2=pl.when("targeted").then(c("B2").fill_null(0.0)).otherwise(0.0))  # fmt: skip
    q = q.with_columns(A=c("y") - c("B"), A2=c("y") - c("B2"))
    q = q.join(positions(), left_on=["receiver_player_id", "season"], right_on=["gsis_id", "season"], how="left")
    return q.select(
        "game_id", "play_id", "season", "week", team="posteam", opp="defteam", q="passer_player_id",
        r="receiver_player_id", pos=c("p").fill_null("other"), air="air_yards", yac="yards_after_catch",
        comp="complete_pass", int="interception", sack="sack", loc="pass_location", down="down",
        ydstogo="ydstogo", yardline="yardline_100", targeted="targeted", sresid="sresid", y="y",
        A="A", B="B", A2="A2", B2="B2", avg="avg").sort("season", "game_id", "play_id")  # fmt: skip


def plays() -> pl.DataFrame:
    return pl.read_parquet(OUT / "priced.parquet")


# ---------------------------------------------------------------- the share fit (REML)
TERMS = ["q", "qs", "r", "rs", "t", "ts"]
PAIR = {"passer": ("q", "qs"), "receiver": ("r", "rs"), "design": ("t", "ts")}


def codes(*cols: np.ndarray) -> np.ndarray:
    key = cols[0].astype(str)
    for x in cols[1:]:
        key = np.char.add(np.char.add(key, "|"), x.astype(str))
    return np.unique(key, return_inverse=True)[1]


class Design:
    """The map of who threw to whom: cells (passer, receiver, team, season), and the terms' codes."""

    def __init__(self, f: pl.DataFrame):
        """`f`: one row per play with q, r, team, season, pos."""
        q, r, t, s = (f[k].to_numpy().astype(str) for k in ("q", "r", "team", "season"))
        self.cell = codes(q, r, t, s)
        first = np.unique(self.cell, return_index=True)[1]
        self.n = np.bincount(self.cell).astype(float)
        self.play = {"q": codes(q), "qs": codes(q, s), "r": codes(r), "rs": codes(r, s), "t": codes(t),
                     "ts": codes(t, s)}  # fmt: skip
        self.sizes = {k: v.max() + 1 for k, v in self.play.items()}
        C = len(self.n)
        self.Z = sp.hstack([sp.csr_matrix((np.ones(C), (np.arange(C), self.play[k][first])), shape=(C, self.sizes[k]))
                            for k in TERMS]).tocsr()  # fmt: skip
        pos = np.unique(f["pos"].to_numpy().astype(str)[first], return_inverse=True)[1]
        self.X = sp.csr_matrix((np.ones(C), (np.arange(C), pos)), shape=(C, pos.max() + 1))
        self.M = sp.hstack([self.X, self.Z]).tocsr()
        self.MtWM = (self.M.T @ sp.diags(self.n) @ self.M).tocsc()
        self.p = self.X.shape[1]
        self.N = len(self.cell)


def fit(d: Design, y: np.ndarray, terms=TERMS, equal: bool = False, start=None) -> dict:
    """REML for the crossed model. `terms`: those with a spread (the rest are zero); `equal`: the
    passer's lasting and season spreads are forced to add to the receiver's (for the 50/50 test).
    Returns each term's variance, sigma2, and -2 log REML (up to a constant)."""
    ybar = np.bincount(d.cell, weights=y) / d.n
    ssw = float(np.sum((y - ybar[d.cell]) ** 2))
    rhs = d.M.T @ (d.n * ybar)
    yy = float(np.sum(d.n * ybar**2))
    size = [d.p] + [d.sizes[k] for k in TERMS]
    free = list(terms)
    if equal:
        free = [k for k in terms if k not in ("r", "rs")] + ["r"]

    def gammas(x):
        g = {k: 1e-9 for k in TERMS}
        if not equal:
            g.update({k: np.exp(v) for k, v in zip(free, x, strict=True)})
        else:
            v = dict(zip(free, x, strict=True))
            total = np.exp(v.pop("r"))  # here: the receiver's lasting share of the common total
            for k, val in v.items():
                g[k] = np.exp(val)
            frac = total / (1 + total)
            passer = g["q"] + g["qs"]
            g["r"], g["rs"] = passer * frac, passer * (1 - frac)
        return g

    def nll(x):
        g = gammas(x)
        pen = np.concatenate([np.zeros(d.p)] + [np.full(d.sizes[k], 1 / g[k]) for k in TERMS])
        lu = splu((d.MtWM + sp.diags(pen)).tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0,
                  options={"SymmetricMode": True})  # fmt: skip
        sol = lu.solve(rhs)
        Q = ssw + yy - float(sol @ rhs)
        ld = float(np.sum(np.log(np.abs(lu.U.diagonal()))))
        ldg = sum(m * np.log(g[k]) for k, m in zip(TERMS, size[1:], strict=True))
        return (d.N - d.p) * np.log(Q / (d.N - d.p)) + ld + ldg

    x0 = np.full(len(free), np.log(2e-3)) if start is None else np.array(start)
    if equal and start is None:
        x0[free.index("r")] = 0.0
    bounds = [(-6.0, 6.0) if equal and k == "r" else (-11.0, 0.0) for k in free]
    res = minimize(nll, x0, method="L-BFGS-B", bounds=bounds, options={"ftol": 1e-10, "eps": 1e-4, "maxiter": 200})
    g = gammas(res.x)
    pen = np.concatenate([np.zeros(d.p)] + [np.full(d.sizes[k], 1 / g[k]) for k in TERMS])
    sol = splu((d.MtWM + sp.diags(pen)).tocsc()).solve(rhs)
    s2 = (ssw + yy - float(sol @ rhs)) / (d.N - d.p)
    return {"var": {k: (g[k] * s2 if k in free or (equal and k in ("r", "rs")) else 0.0) for k in TERMS},
            "sigma2": s2, "nll": float(res.fun), "x": res.x, "free": free}  # fmt: skip


def shares(var: dict) -> dict:
    v = {name: var[a] + var[b] for name, (a, b) in PAIR.items()}
    tot = sum(v.values())
    s = {k: x / tot if tot > 0 else 1 / 3 for k, x in v.items()}
    two = v["passer"] + v["receiver"]
    s["split"] = v["passer"] / two if two > 0 else 0.5  # the passer's share of the two
    return s


# ---------------------------------------------------------------- planting
def shuffle_games(values: np.ndarray, game: np.ndarray, rng) -> np.ndarray:
    """Noise in whole team-games: each team-game's block of values, the blocks in a random order,
    poured back into the plays team-game by team-game (the rows need not be grouped)."""
    index = np.argsort(game, kind="stable")
    g = game[index]
    blocks = np.split(index, np.flatnonzero(g[1:] != g[:-1]) + 1)
    out = np.empty_like(values)
    out[index] = values[np.concatenate([blocks[i] for i in rng.permutation(len(blocks))])]
    return out


def effects(d: Design, var: dict, rng) -> np.ndarray:
    """Each play's planted durable value: every term drawn with its variance."""
    out = np.zeros(d.N)
    for k in TERMS:
        if var.get(k, 0) > 0:
            out += rng.normal(0, np.sqrt(var[k]), d.sizes[k])[d.play[k]]
    return out


def truth_var(split: float, design: float, total: float, lasting: float) -> dict:
    """Variances with passer : receiver = split : 1 - split, design's share `design`, `total`
    durable variance, and `lasting` of each man's and team's variance lasting (the rest by season)."""
    v = {"passer": (1 - design) * split * total, "receiver": (1 - design) * (1 - split) * total,
         "design": design * total}  # fmt: skip
    return {k: v[name] * w for name, (a, b) in PAIR.items() for k, w in ((a, lasting), (b, 1 - lasting))}
