# ruff: noqa: E501
"""The sack residual, the cells and the three-owner fit (RULES.md). Run from pcf/ with PYTHONPATH=src."""

from __future__ import annotations

import numpy as np
import polars as pl
import scipy.sparse as sp
from scipy.optimize import minimize
from scipy.sparse.linalg import splu
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.config import get_config

c = pl.col
OUT = get_config().zone("interim") / "sack_share"
SIT = ["down", "ydstogo", "yardline_100", "score_differential", "half_seconds_remaining", "shotgun"]
OWNERS = ["q", "l", "c"]
TERMS = [*OWNERS, "ts"]


def dropbacks() -> pl.DataFrame:
    return pl.read_parquet(OUT / "dropbacks.parquet")


def with_residual(d: pl.DataFrame, y: pl.Expr) -> pl.DataFrame:
    """`y` (0/1) and `res` = y less its chance from the situation, a tree model fit on these rows."""
    d = d.with_columns(y=y.cast(pl.Float64).fill_null(0.0))
    X = d.select(SIT).to_numpy().astype(float)
    m = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=500, random_state=0)
    return d.with_columns(res=pl.Series(d["y"].to_numpy() - m.fit(X, d["y"].to_numpy()).predict(X)))


def outcome(name: str) -> pl.DataFrame:
    """all | gun | under | outside (2022-2024): the dropbacks with `res`."""
    d = dropbacks()
    if name == "outside":
        return with_residual(d.filter(c("season") >= 2022), (c("sack") == 1) & c("is_qb_out_of_pocket"))
    d = with_residual(d, c("sack") == 1)
    if name == "gun":
        return d.filter(c("shotgun") == 1)
    if name == "under":
        return d.filter(c("shotgun") == 0)
    return d


def codes(x: np.ndarray) -> np.ndarray:
    return np.unique(x, return_inverse=True)[1]


class Cells:
    """Dropbacks of one passer on one team in one season: every owner is constant inside a cell."""

    def __init__(self, d: pl.DataFrame, caller: str = "caller", team: bool = False, two: bool = False):
        key = (d["qb"] + "|" + d["team"] + "|" + d["season"].cast(pl.String)).to_numpy().astype(str)
        _, first, self.cell = np.unique(key, return_index=True, return_inverse=True)
        self.n = np.bincount(self.cell).astype(float)
        cols = {"q": d["qb"].to_numpy().astype(str), "l": d["line"].to_numpy().astype(str),
                "c": d[caller].to_numpy().astype(str),
                "ts": (d["team"] + "|" + d["season"].cast(pl.String)).to_numpy().astype(str)}  # fmt: skip
        self.terms = list(TERMS)
        if two:  # the quarterback against the team side: line unit and caller as one pair
            cols["l"] = (d["line"].cast(pl.String) + "|" + d[caller]).to_numpy().astype(str)
            del cols["c"]
            self.terms.remove("c")
        if team:
            cols["tm"] = d["team"].to_numpy().astype(str)
            self.terms.append("tm")
        self.id = {k: codes(v[first]) for k, v in cols.items()}  # per cell
        self.size = {k: int(v.max()) + 1 for k, v in self.id.items()}
        C = len(self.n)
        Z = [sp.csr_matrix((np.ones(C), (np.arange(C), self.id[k])), shape=(C, self.size[k])) for k in self.terms]
        self.M = sp.hstack([sp.csr_matrix(np.ones((C, 1))), *Z]).tocsr()
        self.MtWM = (self.M.T @ sp.diags(self.n) @ self.M).tocsc()
        self.N = len(self.cell)

    def fit(self, y: np.ndarray) -> dict:
        """REML. `y` per dropback. Returns each term's variance (in squared points of sack rate)."""
        ybar = np.bincount(self.cell, weights=y) / self.n
        ssw = float(np.sum((y - ybar[self.cell]) ** 2))
        rhs = self.M.T @ (self.n * ybar)
        yy = float(np.sum(self.n * ybar**2))

        def solve(x):
            g = np.exp(x)
            pen = np.concatenate([[0.0]] + [np.full(self.size[k], 1 / v) for k, v in zip(self.terms, g, strict=True)])
            lu = splu((self.MtWM + sp.diags(pen)).tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0,
                      options={"SymmetricMode": True})  # fmt: skip
            sol = lu.solve(rhs)
            return g, lu, ssw + yy - float(sol @ rhs)

        def nll(x):
            g, lu, Q = solve(x)
            ld = float(np.sum(np.log(np.abs(lu.U.diagonal()))))
            ldg = sum(self.size[k] * np.log(v) for k, v in zip(self.terms, g, strict=True))
            return (self.N - 1) * np.log(Q / (self.N - 1)) + ld + ldg

        res = minimize(nll, np.full(len(self.terms), -7.0), method="L-BFGS-B", bounds=[(-13.0, -2.0)] * len(self.terms),
                       options={"ftol": 1e-10, "eps": 1e-3, "maxiter": 100})  # fmt: skip
        g, _, Q = solve(res.x)
        s2 = Q / (self.N - 1)
        out = {k: float(v * s2 * 1e4) for k, v in zip(self.terms, g, strict=True)}
        # a spread sitting on the floor is zero
        return {k: (0.0 if np.log(g[i]) < -12.5 else out[k]) for i, k in enumerate(self.terms)}


def shares(var: dict) -> list[float]:
    v = np.array([var.get(k, 0.0) for k in OWNERS])
    return (v / v.sum()).tolist() if v.sum() > 0 else [1 / 3] * 3


class Noise:
    """The real link shuffled away: within each season, whole team-games of residuals are dealt to
    other slots."""

    def __init__(self, d: pl.DataFrame):
        self.res = d["res"].to_numpy()
        game = codes((d["season"].cast(pl.String) + "|" + d["game_id"] + "|" + d["team"]).to_numpy().astype(str))
        season = d["season"].to_numpy()
        self.seasons = []
        for s in np.unique(season):
            rows = np.flatnonzero(season == s)
            rows = rows[np.argsort(game[rows], kind="stable")]
            cuts = np.flatnonzero(np.diff(game[rows])) + 1
            self.seasons.append((rows, np.split(rows, cuts)))

    def draw(self, rng) -> np.ndarray:
        out = np.empty_like(self.res)
        for rows, blocks in self.seasons:
            out[rows] = self.res[np.concatenate([blocks[i] for i in rng.permutation(len(blocks))])]
        return out


def planted(cells: Cells, noise: Noise, rng_noise, z: dict, share, total: float, season: float) -> np.ndarray:
    """Shuffled residuals plus lasting effects. `z`: unit normals per term (share them to plant the
    same men in two sets); `total`, `season`: squared points of sack rate."""
    var = [share[0] * total, share[1] * total, share[2] * total, season]
    eff = sum(np.sqrt(v) / 100 * z[k][cells.id[k]] for k, v in zip(TERMS, var, strict=True))
    return noise.draw(rng_noise) + eff[cells.cell]
