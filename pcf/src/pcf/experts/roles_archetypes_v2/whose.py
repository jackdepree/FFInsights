"""Whose is it: code = player + team-season + match, fit by movers and stayers.

Player and team-season shares: the worker-and-firm (AKM) decomposition, identified by movers, with
variances bias-corrected by fitting odd and even weeks and taking their covariance. The match share
is the stayers' season-to-season repeat minus the movers'. Each player's own part is an
empirical-Bayes estimate (shrunk by the variance shares) with a 90% interval.
"""

# ruff: noqa: E501, E702, E731, I001, UP037
from __future__ import annotations

import numpy as np
import polars as pl
from scipy.sparse import coo_matrix, csr_matrix, hstack, vstack
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import lsqr

c = pl.col
Z90 = 1.645


def akm(pid: np.ndarray, ts: np.ndarray, ys: dict[str, np.ndarray]) -> tuple[dict[str, tuple[np.ndarray, np.ndarray]], np.ndarray]:
    """Player and team-season effects per outcome on the largest connected set; returns the per-row
    effects and the mask of rows kept."""
    up, ip = np.unique(pid, return_inverse=True)
    ut, it = np.unique(ts, return_inverse=True)
    n = len(pid)
    G = coo_matrix((np.ones(n), (ip, it)), shape=(len(up), len(ut))).tocsr()
    A = vstack([hstack([csr_matrix((len(up), len(up))), G]), hstack([G.T, csr_matrix((len(ut), len(ut)))])]).tocsr()
    _, lab = connected_components(A, directed=False)
    keep = lab[ip] == np.bincount(lab).argmax()
    D = hstack([coo_matrix((np.ones(n), (np.arange(n), ip)), shape=(n, len(up))), coo_matrix((np.ones(n), (np.arange(n), it)), shape=(n, len(ut)))]).tocsr()[keep]
    res = {}
    for name, v in ys.items():
        y = v[keep]
        b = lsqr(D, y - y.mean(), atol=1e-10, btol=1e-10, iter_lim=20000)[0]
        res[name] = (b[: len(up)][ip[keep]], b[len(up):][it[keep]])
    return res, keep


def shares(pid: np.ndarray, ts: np.ndarray, y: np.ndarray, ya: np.ndarray, yb: np.ndarray) -> dict[str, float]:
    """Bias-corrected player and team-season shares of y's variance: the covariance of the odd-week
    and even-week fits (their errors are independent)."""
    r, keep = akm(pid, ts, {"y": y, "a": ya, "b": yb})
    (aA, tA), (aB, tB) = r["a"], r["b"]
    v = y[keep].var()
    return {"player": float(np.cov(aA, aB)[0, 1] / v), "team": float(np.cov(tA, tB)[0, 1] / v), "rows": int(keep.sum())}


def match_share(pairs: pl.DataFrame) -> dict[str, float]:
    """pairs: x (code this season), x_next, moved. The stayers' repeat minus the movers'."""
    st, mv = pairs.filter(~c("moved")), pairs.filter(c("moved"))
    r = lambda d: float(np.corrcoef(d["x"], d["x_next"])[0, 1]) if d.height > 20 else float("nan")  # noqa: E731
    return {"stayers": r(st), "movers": r(mv), "match": r(st) - r(mv), "n_movers": mv.height}


def eb_parts(pid: np.ndarray, ts: np.ndarray, y: np.ndarray, sig_p: float, sig_t: float, sig_e: float, sweeps: int = 12) -> dict[str, np.ndarray]:
    """Empirical-Bayes player and team-season parts by backfitting: each effect is the mean of its
    rows' residual shrunk by n / (n + sig_e^2 / sig_x^2). Returns per-row player part, its sd and
    the team-season part."""
    up, ip = np.unique(pid, return_inverse=True)
    ut, it = np.unique(ts, return_inverse=True)
    mu = y.mean()
    a, b = np.zeros(len(up)), np.zeros(len(ut))
    n_p, n_t = np.bincount(ip).astype(float), np.bincount(it).astype(float)
    kp, kt = sig_e / max(sig_p, 1e-9), sig_e / max(sig_t, 1e-9)  # variances' ratios
    for _ in range(sweeps):
        a = np.bincount(ip, weights=y - mu - b[it], minlength=len(up)) / (n_p + kp)
        b = np.bincount(it, weights=y - mu - a[ip], minlength=len(ut)) / (n_t + kt)
    # posterior sd of the player's part (ignoring the team's uncertainty): sig_e / (n + k)^(1/2) scaled
    sd = np.sqrt(sig_e / (n_p + kp))
    return {"player": a[ip], "player_sd": sd[ip], "team": b[it]}
