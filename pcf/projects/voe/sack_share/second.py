# ruff: noqa: E501
"""The second round (RULES.md) and the plain movers fit. `python second.py plant`."""

from __future__ import annotations

import json
import sys

import common as C
import numpy as np
import plant

FITS = ("three", "two", "movers")


def movers(cells: C.Cells, y: np.ndarray) -> dict:
    """Quarterback against team side, fixed effects on cell means: the raw fit and the fit with the
    leave-one-cell-out correction (Kline, Saggio and Solvsten 2020). Spreads are dropback-weighted,
    in squared points. `cells` must be a two-owner Cells."""
    n = cells.n
    ybar = np.bincount(cells.cell, weights=y) / n
    q, p = cells.id["q"], cells.id["l"]
    keep = largest_set(q, p)
    for _ in range(20):
        qk, pk = C.codes(q[keep]), C.codes(p[keep])
        nq, np_ = qk.max() + 1, pk.max() + 1
        w = n[keep]
        X = np.zeros((len(w), nq + np_ - 1))
        X[np.arange(len(w)), qk] = 1
        later = pk > 0
        X[np.flatnonzero(later), nq + pk[later] - 1] = 1
        Xs = X * np.sqrt(w)[:, None]
        ys = ybar[keep] * np.sqrt(w)
        S = np.linalg.pinv(Xs.T @ Xs, hermitian=True)
        XS = Xs @ S
        lev = np.einsum("ij,ij->i", XS, Xs)
        bad = lev > 1 - 1e-8
        if not bad.any():
            break
        idx = np.flatnonzero(keep)
        keep = keep.copy()
        keep[idx[bad]] = False
        keep &= largest_set(q, p, keep)
    b = S @ (Xs.T @ ys)
    e = ys - Xs @ b
    sig = (ys - np.average(ys, weights=np.sqrt(w))) * e / (1 - lev)
    wt = w / w.sum()
    out = {"cells": int(keep.sum())}
    for name, block in (("q", slice(0, nq)), ("l", slice(nq, nq + np_ - 1))):
        D = np.zeros_like(X)
        D[:, block] = X[:, block]
        D = D - wt @ D
        A = D.T @ (wt[:, None] * D)
        plug = float(b @ A @ b)
        corr = float(np.einsum("ij,ij->i", XS @ A, XS) @ sig)
        out[f"{name}_raw"], out[name] = plug * 1e4, (plug - corr) * 1e4
    return out


def largest_set(q: np.ndarray, p: np.ndarray, keep: np.ndarray | None = None) -> np.ndarray:
    keep = np.ones(len(q), bool) if keep is None else keep
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i in np.flatnonzero(keep):
        parent[find(("q", q[i]))] = find(("p", p[i]))
    roots = [find(("q", q[i])) if keep[i] else None for i in range(len(q))]
    names = [r for r in roots if r is not None]
    top = max(set(names), key=names.count)
    return np.array([r == top for r in roots])


def q_share(fit: str, var: dict) -> float:
    if fit == "movers":
        tot = max(var["q"], 0) + max(var["l"], 0)
        return max(var["q"], 0) / tot if tot > 0 else 0.5
    return C.shares(var)[0]


def run(fit: str, cells: dict, y: np.ndarray) -> dict:
    return movers(cells["two"], y) if fit == "movers" else cells[fit].fit(y)


def setup(outcome: str):
    d = C.outcome(outcome)
    cells = {"three": C.Cells(d), "two": C.Cells(d, two=True)}
    cols = {"q": d["qb"], "l": d["line"].cast(str), "c": d["caller"], "ts": d["team"] + "|" + d["season"].cast(str)}
    cells["three"].names = {k: np.unique(v.to_numpy().astype(str)) for k, v in cols.items()}
    return d, cells, C.Noise(d)


def run_plant(n: int = 200):
    out = {}
    scale = 1.4 / 6.2
    tests = {"S1": ("all", (0.50, 0.35, 0.15), None, plant.TOTAL, plant.SEASON),
             "S2": ("outside", (0.75, 0.17, 0.08), (0.50, 0.40, 0.10), plant.TOTAL * scale, plant.SEASON * scale)}  # fmt: skip
    for test, (outcome, share, null, total, season) in tests.items():
        _, cells, noise = setup(outcome)
        got = {key: {f: [] for f in FITS} for key in ("planted", "null")}
        for i in range(n):
            for key, sh in (("planted", share), ("null", null)):
                rng = np.random.default_rng([2026, i])
                z = plant.terms_z(rng, cells["three"])[0]
                tot, sea = (total, season) if sh else (0.0, 0.0)
                y = C.planted(cells["three"], noise, rng, z, sh or (1 / 3,) * 3, tot, sea)
                for f in FITS:
                    got[key][f].append(q_share(f, run(f, cells, y)))
        out[test] = {}
        for f in FITS:
            a, b = np.array(got["planted"][f]), np.array(got["null"][f])
            row = {"planted_average": float(a.mean()), "errors_80": np.quantile(a - share[0], [0.1, 0.9]).tolist()}
            if test == "S1":
                row["found"] = float(np.mean(np.abs(a - share[0]) <= 0.10))
                row["null_80"] = np.quantile(b, [0.1, 0.9]).tolist()
            else:
                row["bar"] = float(np.quantile(b - 0.5, 0.9))
                row["found"] = float(np.mean(a - 0.5 > row["bar"]))
            out[test][f] = row
        print(test, json.dumps(out[test]), flush=True)
    (C.OUT / "plant_second.json").write_text(json.dumps(out))


if __name__ == "__main__" and sys.argv[1] == "plant":
    run_plant()
