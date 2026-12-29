"""The regressions of RULES.md: the two-direction half-season slope, and the absences."""

import numpy as np
import pandas as pd
from team import SPECS, TARGETS, Z90, controls

SHUFFLE = {name: ("franchise" if "franchise" in held else "season") for name, held in SPECS.items()}
ABSENT = ["lead_out", "line_out"]
AWAY = ["run_over", "third_dist", "moved"]


def shuffle(rng, groups: np.ndarray) -> np.ndarray:
    out = np.empty(len(groups), int)
    out[np.lexsort((rng.random(len(groups)), groups))] = np.argsort(groups, kind="stable")
    return out


def cluster_weights(n: int, draws: int, seed: int = 1) -> np.ndarray:
    """Row 0 is the data as it is; the rest are resamples of whole clusters."""
    rng = np.random.default_rng(seed)
    w = [np.ones(n)]
    for _ in range(draws):
        w.append(np.bincount(rng.integers(0, n, n), minlength=n).astype(float))
    return np.array(w)


def solve(gram: np.ndarray, nx: int, keep: int) -> np.ndarray:
    """(draws, keep, targets) from (draws, k, k) cross-products of [regressors, targets]."""
    out = []
    for g in gram:
        out.append(np.linalg.lstsq(g[:nx, :nx], g[:nx, nx:], rcond=None)[0][:keep])
    return np.array(out)


class Plain:
    """Both directions of the half-season comparison under one spec."""

    def __init__(self, frames: list[pd.DataFrame], spec: str, span: str):
        if span == "short":
            frames = [f[f.season >= 2022].reset_index(drop=True) for f in frames]
        self.x, self.ctrl, self.y = [], [], []
        for f in frames:
            self.x.append(f.x.to_numpy(float))
            self.ctrl.append(controls(f, spec))
            y = f[TARGETS].astype(float)
            self.y.append(y.fillna(y.mean()).fillna(0.0).to_numpy())
        assert (frames[0].offense == frames[1].offense).all()
        self.n = len(frames[0])
        self.group = pd.factorize(frames[0][SHUFFLE[spec]])[0]
        fake = [f.pa_rate.astype(float).mean() for f in frames]
        self.fake_rate = float(np.nan_to_num(np.mean(fake)))

    def residual(self, d: int, x: np.ndarray) -> np.ndarray:
        c = self.ctrl[d]
        return x - c @ np.linalg.lstsq(c, x, rcond=None)[0]

    def slopes(self, w: np.ndarray, x=None, y=None) -> np.ndarray:
        """(draws, targets): per SD of run quality, the mean of the two directions."""
        x = self.x if x is None else x
        y = self.y if y is None else y
        out = 0
        for d in (0, 1):
            z = np.column_stack([x[d], self.ctrl[d], y[d]])
            gram = np.einsum("dr,ri,rj->dij", w, z, z, optimize=True)
            out = out + solve(gram, 1 + self.ctrl[d].shape[1], 1)[:, 0] / 2
        return out


def parts(s: np.ndarray, b: np.ndarray, span: str, fake_rate: float) -> dict:
    """The readings from the slopes (draws, TARGETS) and the box and fake values (draws, k)."""
    col = {t: s[:, i] for i, t in enumerate(TARGETS)}
    out = {
        "third-down distance": col["third_dist"],
        "later-dropback distance": col["drop_dist"],
        "gained before third down": col["early"],
        "total": col["moved"],
        "distance": col["dist"],
        "box": col["box_x"] * b[:, 0],
        "epa": col["epa"],
    }
    if span == "short":
        out["play action, how often"] = col["pa_x"] * b[:, 1]
        out["play action, how well"] = col["pa_gain"] * fake_rate
        fake = out["play action, how often"] + out["play action, how well"]
        out["play action"] = fake
        out["distance less box"] = out["distance"] - out["box"]
        out["distance less play action"] = out["distance"] - fake
        out["box less play action"] = out["box"] - fake
    return out


class Absent:
    """Offense-games, the offense-season's starting quarterback compared with himself."""

    def __init__(self, a: pd.DataFrame):
        self.cluster = pd.factorize(a.offense)[0]
        self.n = self.cluster.max() + 1
        self.group = pd.factorize(a.group)[0]
        self.x = a[ABSENT].to_numpy(float)
        self.ctrl = a[["def_pass", "def_run", "home"]].to_numpy(float)
        y = a[AWAY].astype(float)
        self.y = y.fillna(y.mean()).to_numpy()
        self.rows = len(a)

    def held(self, m: np.ndarray) -> np.ndarray:
        return m - pd.DataFrame(m).groupby(self.group).transform("mean").to_numpy()

    def residual(self, x: np.ndarray) -> np.ndarray:
        z, c = self.held(x), self.held(self.ctrl)
        return z - c @ np.linalg.lstsq(c, z, rcond=None)[0]

    def slopes(self, w: np.ndarray, x=None, y=None) -> np.ndarray:
        """(draws, 2 absences, targets)."""
        x = self.x if x is None else x
        y = self.y if y is None else y
        z = self.held(np.column_stack([x, self.ctrl, y]))
        k = z.shape[1]
        gram = np.empty((self.n, k, k))
        order = np.argsort(self.cluster, kind="stable")
        ends = np.searchsorted(self.cluster[order], np.arange(self.n + 1))
        for g in range(self.n):
            zz = z[order[ends[g] : ends[g + 1]]]
            gram[g] = zz.T @ zz
        return solve(np.tensordot(w, gram, 1), 2 + self.ctrl.shape[1], 2)


def interval(v: np.ndarray) -> tuple[float, float, float]:
    sd = v[1:].std()
    return v[0], v[0] - Z90 * sd, v[0] + Z90 * sd
