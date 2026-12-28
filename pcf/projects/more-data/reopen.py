# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""Runs the reopened items (RULES.md, part A).

python -X utf8 projects/more-data/reopen.py count   # rows per era, no answer computed
python -X utf8 projects/more-data/reopen.py plant   # planted checks, no answer computed
python -X utf8 projects/more-data/reopen.py open    # answers, only for items the check passed
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from items import ITEMS  # noqa: E402

c = pl.col
CUT = 2015
OLD, NEW = (lambda s: s <= CUT), (lambda s: s > CUT)


def weights(n: int, draws: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=draws).astype(float)


# ---- each kind returns a function (season mask) -> (estimate, draws)


def walk(X: np.ndarray, y: np.ndarray, season: np.ndarray) -> np.ndarray:
    """Walk-forward squared error per row (nan until two earlier seasons exist)."""
    err = np.full(len(y), np.nan)
    seasons = np.unique(season)
    A = np.column_stack([np.ones(len(y)), X])
    xx, xy = 0.0, 0.0
    for i, s in enumerate(seasons):
        m = season == s
        if i >= 2:
            beta = np.linalg.lstsq(xx, xy, rcond=None)[0]
            err[m] = (y[m] - A[m] @ beta) ** 2
        xx = xx + A[m].T @ A[m]
        xy = xy + A[m].T @ y[m]
    return err


def gain_rows(d: pl.DataFrame, spec: dict):
    y = d["y"].to_numpy().astype(float)
    season = d["season"].to_numpy()
    off = d[spec["offset"]].to_numpy() if spec["offset"] else 0.0
    mat = lambda cols: d.select(cols).to_numpy().astype(float) if cols else np.zeros((len(y), 0))
    return walk(mat(spec["base"]), y - off, season), walk(mat(spec["alt"]), y - off, season)


def clustered(cl: np.ndarray, rows: np.ndarray) -> np.ndarray:
    ids, inv = np.unique(cl, return_inverse=True)
    out = np.zeros((len(ids), *rows.shape[1:]))
    np.add.at(out, inv, rows)
    return out


def gain_stat(e0, e1, cl, mask, draws, seed=1):
    m = mask & np.isfinite(e0)
    S = clustered(cl[m], np.column_stack([e0[m] - e1[m], e0[m]]))
    boot = weights(len(S), draws, seed) @ S
    tot = S.sum(0)
    return 100 * tot[0] / tot[1], 100 * boot[:, 0] / boot[:, 1], int(m.sum())


def demean(a: np.ndarray, season: np.ndarray) -> np.ndarray:
    out = a.copy()
    for s in np.unique(season):
        m = season == s
        out[m] -= a[m].mean(0)
    return out


def coef_stat(X, y, season, cl, draws, seed=1):
    """Coefficient on X's first column, season means removed."""
    X, y = demean(X, season), demean(y, season)
    xx = clustered(cl, np.einsum("ni,nj->nij", X, X))
    xy = clustered(cl, X * y[:, None])
    k = X.shape[1]
    ridge = 1e-12 * np.eye(k)
    est = np.linalg.solve(xx.sum(0) + ridge, xy.sum(0))[0]
    W = weights(len(xx), draws, seed)
    bxx = np.einsum("bc,cij->bij", W, xx)
    boot = np.linalg.solve(bxx + ridge, (W @ xy)[..., None])[:, 0, 0]
    return est, boot


def mean_stat(y, cl, draws, seed=1):
    S = clustered(cl, np.column_stack([y, np.ones(len(y))]))
    boot = weights(len(S), draws, seed) @ S
    return y.mean(), boot[:, 0] / boot[:, 1]


def design(d, spec):
    x = np.prod([d[k].to_numpy().astype(float) for k in spec["x"]], axis=0)
    return np.column_stack([x, *[d[k].to_numpy().astype(float) for k in spec["controls"]]])


def estimate(kind, d, spec, mask_of, draws, seed=1):
    """(estimate, bootstrap draws, rows) on the seasons the mask keeps."""
    season = d["season"].to_numpy()
    cl = d["cl"].cast(pl.String).to_numpy()
    mask = mask_of(season)
    if kind == "gain":
        e0, e1 = gain_rows(d, spec)
        return gain_stat(e0, e1, cl, mask, draws, seed)
    if mask.sum() < 5 or len(np.unique(cl[mask])) < 5:
        return np.nan, np.full(draws, np.nan), int(mask.sum())
    y = d["y"].to_numpy().astype(float)[mask]
    if kind == "coef":
        est, boot = coef_stat(design(d, spec)[mask], y, season[mask], cl[mask], draws, seed)
    else:
        est, boot = mean_stat(y, cl[mask], draws, seed)
    return est, boot, int(mask.sum())


def shuffle_within(season, rng):
    idx = np.arange(len(season))
    for s in np.unique(season):
        m = np.flatnonzero(season == s)
        idx[m] = rng.permutation(m)
    return idx


def plant(kind, d, spec, size, mask_of, sims=100, draws=400) -> float:
    """Share of planted runs whose 90% range clears zero on the claim's side."""
    season = d["season"].to_numpy()
    d = d.filter(pl.Series(mask_of(season)))
    season = d["season"].to_numpy()
    if d.height < 10:
        return 0.0
    y = d["y"].to_numpy().astype(float)
    sign = spec.get("sign", 1)
    keep = lambda s: np.ones(len(s), bool)

    if kind == "mean" or (kind == "gain" and spec["replace"]):
        # no predictor to shuffle: power from the test's own noise (the estimate is not reported)
        _, boot, _ = estimate(kind, d, spec, keep, 2000)
        se = np.nanstd(boot)
        from math import erf, sqrt

        z = size / se - 1.645
        return 0.5 * (1 + erf(z / sqrt(2)))

    hits = 0
    rng = np.random.default_rng(7)
    mse0 = None
    if kind == "gain":
        e0, _ = gain_rows(d, spec)
        mse0 = np.nanmean(e0)
        added = [k for k in spec["alt"] if k not in spec["base"]]
    for i in range(sims):
        p = shuffle_within(season, rng)
        if kind == "gain":
            fake = d.with_columns([pl.Series(k, d[k].to_numpy()[p]) for k in added])
            z = np.zeros(len(y))
            for k in added:
                v = fake[k].to_numpy().astype(float)
                if v.std() > 0:
                    z += (v - v.mean()) / v.std()
            z = demean(z, season)
            z /= z.std()
            g = size / 100
            fake = fake.with_columns(y=pl.Series(y + np.sqrt(g / (1 - g) * mse0) * z))
            _, boot, _ = estimate(kind, fake, spec, keep, draws, seed=i)
        else:
            col = spec["perm"]
            fake = d.with_columns(pl.Series(col, d[col].to_numpy()[p]))
            x = design(fake, spec)[:, 0]
            fake = fake.with_columns(y=pl.Series(y + sign * size * x))
            _, boot, _ = estimate(kind, fake, spec, keep, draws, seed=i)
        boot = sign * boot
        hits += bool(np.nanquantile(boot, 0.05) > 0)
    return hits / sims


def main(mode: str) -> None:
    res = HERE / "explore"
    res.mkdir(exist_ok=True)
    only = sys.argv[2:]
    out = {}
    path = res / f"{mode}.json"
    if path.exists() and only:
        out = json.loads(path.read_text())
    checks = json.loads((res / "plant.json").read_text()) if mode == "open" else {}
    for name, (build, size, matters, value) in ITEMS.items():
        if only and name not in only:
            continue
        kind, d, spec = build()
        season = d["season"].to_numpy()
        if mode == "count":
            if kind == "gain":
                e0, _ = gain_rows(d, spec)
                season = season[np.isfinite(e0)]
            r = {"old": int(OLD(season).sum()), "new": int(NEW(season).sum())}
        elif mode == "plant":
            r = {
                "old": plant(kind, d, spec, size, OLD),
                "pooled": plant(kind, d, spec, size, lambda s: s > 0, sims=50),
            }
        else:
            if checks[name]["old"] < 0.6:
                continue
            sign = spec.get("sign", 1)
            r = {
                "kind": kind,
                "sign": sign,
                "two": spec.get("two", False),
                "size": size,
                "matters": matters,
            }
            eras = {}
            for era, f in (("old", OLD), ("new", NEW), ("pooled", lambda s: s > 0)):
                est, boot, n = estimate(kind, d, spec, f, 20000)
                eras[era] = sign * boot
                r[era] = {
                    "est": float(est),
                    "lo": float(np.quantile(boot, 0.05)),
                    "hi": float(np.quantile(boot, 0.95)),
                    "n": n,
                }
            b = eras["pooled"]
            p = (1 + (b <= 0).sum()) / (1 + len(b))
            if r["two"]:
                p = min(1.0, 2 * min(p, (1 + (b >= 0).sum()) / (1 + len(b))))
            r["p"] = float(p)
            diff = eras["new"] - eras["old"][np.random.default_rng(3).permutation(len(b))]
            r["diff"] = {
                "est": float(sign * (r["new"]["est"] - r["old"]["est"])),
                "lo": float(np.quantile(diff, 0.05)),
                "hi": float(np.quantile(diff, 0.95)),
            }
        out[name] = r
        print(name, json.dumps(r), flush=True)
        path.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
