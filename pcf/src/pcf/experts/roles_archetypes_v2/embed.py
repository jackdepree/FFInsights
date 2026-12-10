"""The ladder PCA -> NMF -> autoencoder on position-less rates, and the gate.

Columns are divided by their fit-season spread and not centred, so zero stays zero (PCA centres
inside its own fit). The gate separates the two meanings of zero: `applies` (exposure to the events
a code reads) and `value` (where he sits among the players it applies to).
"""

# ruff: noqa: E501, E702, E731, I001, UP037
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable

import numpy as np
import polars as pl
from sklearn.decomposition import NMF

c = pl.col
K = 8
APPLIES_AT = 0.5  # a code applies to a player-season at this exposure
ACTIVE_SHARE = 0.05  # a code is active when this share of player-seasons has it apply
OFF_BELOW = 0.05  # the value is 0 below this applies
RUNGS = ("PCA", "NMF", "autoencoder")  # simplest first: a tie goes left (rule k)


class Scale:
    """Divide by the fit seasons' spread, cap at their 99.9th percentile, never centre."""

    def __init__(self, x: np.ndarray):
        self.sd = x.std(0) + 1e-9
        self.cap = np.quantile(x / self.sd, 0.999, axis=0)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return np.clip(x / self.sd, 0, self.cap)


@dataclass
class Rung:
    name: str
    f: Callable[[np.ndarray], np.ndarray]
    kept: float  # the share of the fit's variance the codes keep
    seed: int | None = None


def fit_pca(X: np.ndarray, k: int = K) -> Rung:
    mu, sd = X.mean(0), X.std(0) + 1e-9
    _, S, Vt = np.linalg.svd((X - mu) / sd, full_matrices=False)
    V = Vt[:k].T
    return Rung("PCA", lambda A: ((A - mu) / sd) @ V, float((S[:k] ** 2).sum() / (S**2).sum()))


def fit_nmf(X: np.ndarray, k: int = K) -> Rung:
    m = NMF(n_components=k, init="nndsvda", max_iter=2000, random_state=0).fit(X)
    kept = 1 - ((m.inverse_transform(m.transform(X)) - X) ** 2).mean() / X.var(0).mean()
    return Rung("NMF", lambda A: m.transform(A), float(kept))


def fit_ae(X: np.ndarray, seed: int = 0, k: int = K, l1: float = 0.005, epochs: int = 2500) -> Rung:
    """The autoencoder: ReLU gate on the middle layer, a sparsity penalty on it. The light penalty is
    the fourth look's refit (the first run's strong one killed half the codes)."""
    import torch

    torch.manual_seed(seed)
    torch.set_num_threads(2)
    p = X.shape[1]
    enc = torch.nn.Sequential(torch.nn.Linear(p, 32), torch.nn.ReLU(), torch.nn.Linear(32, k), torch.nn.ReLU())
    dec = torch.nn.Sequential(torch.nn.Linear(k, 32), torch.nn.ReLU(), torch.nn.Linear(32, p))
    opt = torch.optim.Adam([*enc.parameters(), *dec.parameters()], lr=0.005, weight_decay=1e-5)
    xt = torch.tensor(X, dtype=torch.float32)
    for _ in range(epochs):
        opt.zero_grad()
        z = enc(xt)
        loss = ((dec(z) - xt) ** 2).mean() + l1 * z.abs().mean()
        loss.backward()
        opt.step()
    enc.eval()
    with torch.no_grad():
        rec = ((dec(enc(xt)) - xt) ** 2).mean().item()
    f = lambda A: enc(torch.tensor(A, dtype=torch.float32)).detach().numpy().astype(float)  # noqa: E731
    return Rung("autoencoder", f, float(1 - rec / X.var(0).mean()), seed)


def gate_weights(X: np.ndarray, Z: np.ndarray, signed: bool = False) -> np.ndarray:
    """(rates x codes): each code's non-negative correlation with each rate on the fit seasons (the
    absolute correlation for PCA, whose codes have an arbitrary sign)."""
    W = np.zeros((X.shape[1], Z.shape[1]))
    for k in range(Z.shape[1]):
        if Z[:, k].std() == 0:
            continue
        for j in range(X.shape[1]):
            if X[:, j].std() > 0:
                r = float(np.corrcoef(X[:, j], Z[:, k])[0, 1])
                W[j, k] = abs(r) if signed else max(0.0, r)
    return W


def applies(E: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Weight-averaged exposure of each row to the rates a code reads: 0 (nothing it reads can happen
    to him) to 1. E is rows x rates, in [0, 1]."""
    den = W.sum(0)
    den = np.where(den > 0, den, 1.0)
    return (E @ W) / den


class Placed:
    """One fitted rung with its gate, frozen: places any rows, gives codes, applies and values."""

    def __init__(self, rung: Rung, scale: Scale, W: np.ndarray, centre: np.ndarray):
        self.rung, self.scale, self.W, self.centre = rung, scale, W, centre

    def place(self, rates: np.ndarray, expo: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        Z = self.rung.f(self.scale(rates))
        A = applies(expo, self.W)
        V = np.where(A >= OFF_BELOW, Z - self.centre, 0.0)
        return Z, A, V


def freeze(rung: Rung, scale: Scale, X: np.ndarray, E: np.ndarray) -> Placed:
    """Fit-season X (scaled rates) and E (exposures): the gate's weights, and each code's centre."""
    Z = rung.f(X)
    W = gate_weights(X, Z, signed=rung.name == "PCA")
    A = applies(E, W)
    centre = np.array([Z[A[:, k] >= APPLIES_AT, k].mean() if (A[:, k] >= APPLIES_AT).any() else 0.0 for k in range(Z.shape[1])])
    return Placed(rung, scale, W, centre)


def active_codes(A: np.ndarray) -> list[int]:
    return [k for k in range(A.shape[1]) if (A[:, k] >= APPLIES_AT).mean() >= ACTIVE_SHARE]
