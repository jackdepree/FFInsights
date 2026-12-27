# ruff: noqa: E501
"""I1522 with the lineman's position held (the strategy chat's review, 2026-12-26). The target is the
first test's (next season's rate against his group); both forecasts also get the predictor season's
position: end, or unlabelled "DL", against tackle. Run after hurries.py, from pcf/:
python projects/debate/credit/tests/position.py OUT"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import hurries as H
import judge as J

from pcf.core.seal import seal
from pcf.experts.voe import rct

c = pl.col


def marks(d: pl.DataFrame, col: str) -> np.ndarray:
    pos = d[col].to_numpy()
    return np.column_stack([(pos == "DE").astype(float), (pos == "DL").astype(float)])


def design(M, h, u, hurries: bool) -> np.ndarray:
    keep = M[:, M.any(0)] if len(M) else M
    return np.column_stack([np.ones(len(h)), keep, h, *([u] if hurries else [])])


def pairs(x: pl.DataFrame) -> pl.DataFrame:
    last = x.select("pid", season=c("season") + 1, pos0="pos")
    return H.pairs_of(x).join(last, on=["pid", "season"]).sort("season", "group", "pid")


def folds_of(p: pl.DataFrame, apart: bool, position: bool):
    """(train rows, test rows, [(pinv, test design) without and with hurries]). `apart`: ends and
    interior men each get their own fit."""
    M = marks(p, "pos0") if position else np.zeros((p.height, 0))
    cell = p["group"].to_numpy().astype(object)
    if apart:
        cell = np.where((cell == "line") & (p["pos0"].to_numpy() == "DE"), "end", cell)
    season, h, u = p["season"].to_numpy(), p["h0"].to_numpy(), p["u0"].to_numpy()
    out = []
    for t in H.TARGETS:
        for g in sorted(set(cell)):
            tr = np.flatnonzero((season < t) & (cell == g))
            te = np.flatnonzero((season == t) & (cell == g))
            used = M[tr].any(0)
            fit = []
            for k in (False, True):
                Xa = np.column_stack([np.ones(len(tr)), M[tr][:, used], h[tr], *([u[tr]] if k else [])])
                Xb = np.column_stack([np.ones(len(te)), M[te][:, used], h[te], *([u[te]] if k else [])])
                fit.append((np.linalg.pinv(Xa), Xb))
            out.append((tr, te, fit))
    return out


def run(folds, y):
    se = np.full((2, len(y)), np.nan)
    pred = np.full((2, len(y)), np.nan)
    for tr, te, fit in folds:
        for k, (inv, Xb) in enumerate(fit):
            pred[k, te] = Xb @ (inv @ y[tr])
            se[k, te] = (y[te] - pred[k, te]) ** 2
    return se


def read(p: pl.DataFrame, apart: bool, position: bool) -> dict:
    se = run(folds_of(p, apart, position), p["y"].to_numpy())
    season, group, pos = p["season"].to_numpy(), p["group"].to_numpy(), p["pos0"].to_numpy()
    ids, moved = p["pid"].to_numpy(), p["moved"].to_numpy()
    sc = np.isin(season, H.TARGETS)
    both = sc & np.isin(group, H.DECIDING)
    cuts = {"line and edge": both, "line": sc & (group == "line"), "ends": sc & (group == "line") & (pos == "DE"),
            "tackles": sc & (group == "line") & (pos != "DE"), "edge": sc & (group == "edge"), "ilb": sc & (group == "ilb"),
            "movers": both & moved, **{str(t): both & (season == t) for t in H.TARGETS}}
    return {k: H.gain_of(se[0][m], se[1][m], ids[m]) for k, m in cuts.items()}


def position_alone(p: pl.DataFrame) -> dict:
    """What the position marker itself removes from the hits-and-sacks forecast's error."""
    y = p["y"].to_numpy()
    a, b = run(folds_of(p, False, False), y)[0], run(folds_of(p, False, True), y)[0]
    m = np.isin(p["season"].to_numpy(), H.TARGETS) & np.isin(p["group"].to_numpy(), H.DECIDING)
    return H.gain_of(a[m], b[m], p["pid"].to_numpy()[m])


def baselines(x: pl.DataFrame) -> dict:
    """The other way to hold position: each rate taken against its position that season (end, tackle)
    before the fit, the target unchanged. Every line is error removed against the first test's
    hits-alone forecast, so the two hits-and-sacks baselines can be compared."""
    sub = pl.when(c("pos") == "DE").then(pl.lit("end")).when(c("pos").is_in(["DT", "NT"])).then(pl.lit("tackle")).otherwise(c("group"))
    z = x.with_columns(sub=sub).with_columns(hp=c("h") - c("h").mean().over("season", "sub"), up=c("u") - c("u").mean().over("season", "sub"))
    by_pos = z.with_columns(h=c("hp"), u=c("up"))

    def se(data, marker, k):
        p = pairs(data)
        e = run(folds_of(p, False, marker), p["y"].to_numpy())[k]
        m = np.isin(p["season"].to_numpy(), H.TARGETS) & np.isin(p["group"].to_numpy(), H.DECIDING)
        return e[m], p["pid"].to_numpy()[m]

    ref, ids = se(x, False, 0)
    out = {}
    for lab, data, marker, k in (("hits, marker", x, True, 0), ("hits by position, marker", by_pos, True, 0),
                                 ("hits and hurries, marker", x, True, 1), ("hits and hurries by position, marker", by_pos, True, 1)):
        out[lab] = H.gain_of(ref, se(data, marker, k)[0], ids)
    out["hurries added, rates by position"] = H.gain_of(se(by_pos, True, 0)[0], se(by_pos, True, 1)[0], ids)
    return out


def plant(p: pl.DataFrame, size: float) -> dict:
    """hurries.plant_rates with the position in the made-up truth and in both forecasts."""
    folds = folds_of(p, False, True)
    group, ids, y = p["group"].to_numpy(), p["pid"].to_numpy(), p["y"].to_numpy()
    h, u, M = p["h0"].to_numpy(), p["u0"].to_numpy(), marks(p, "pos0")
    base, resid, extra = np.zeros(len(y)), np.zeros(len(y)), np.zeros(len(y))
    for g in H.GROUPS:
        m = group == g
        X = design(M[m], h[m], u[m], False)
        base[m] = X @ np.linalg.lstsq(X, y[m], rcond=None)[0]
        resid[m] = y[m] - base[m]
        extra[m] = u[m] - X @ np.linalg.lstsq(X, u[m], rcond=None)[0]
    rng = np.random.default_rng(7)
    noise = np.empty((H.DRAWS, len(y)))
    for g in H.GROUPS:
        for end in (True, False):
            m = np.flatnonzero((group == g) & ((p["pos0"].to_numpy() == "DE") == end))
            if len(m):
                noise[:, m] = resid[rng.choice(m, (H.DRAWS, len(m)))]
    use = np.isin(p["season"].to_numpy(), H.TARGETS) & np.isin(group, H.DECIDING)

    def draw(k, i):
        se = run(folds, base + k * extra + noise[i])
        return se[0][use], se[1][use]

    def mean_gain(k):
        return float(np.mean([1 - b.sum() / a.sum() for a, b in (draw(k, i) for i in range(H.DRAWS))]))

    k = 0.0
    if size:
        lo, hi = 0.0, 1.0
        while mean_gain(hi) < size:
            hi *= 2
        for _ in range(30):
            k = (lo + hi) / 2
            lo, hi = (k, hi) if mean_gain(k) < size else (lo, k)
    g = [H.gain_of(*draw(k, i), ids[use], seed=i, draws=1000) for i in range(H.DRAWS)]
    return {"size": size, "k": k, "mean_gain": float(np.mean([x["gain"] for x in g])), "found": float(np.mean([x["lo"] > 0 for x in g]))}


def defense(out: Path, x: pl.DataFrame, p: pl.DataFrame) -> dict:
    """The first test's defense roster reading (no verdict) with the position in the rusher's value."""
    tr, on = J.load_rct(out)
    pm = H.pm_values(out)
    tables = []
    for k in (False, True):
        vals = []
        for s in range(2019, 2025):
            for g in H.GROUPS:
                a = p.filter((c("season") <= s) & (c("group") == g))
                b = x.filter((c("season") == s) & (c("group") == g))
                Ma, Mb = marks(a, "pos0"), marks(b, "pos")
                used = Ma.any(0)
                Xa = np.column_stack([np.ones(a.height), Ma[:, used], a["h0"].to_numpy(), *([a["u0"].to_numpy()] if k else [])])
                Xb = np.column_stack([np.ones(b.height), Mb[:, used], b["h"].to_numpy(), *([b["u"].to_numpy()] if k else [])])
                beta = np.linalg.lstsq(Xa, a["y"].to_numpy(), rcond=None)[0]
                vals.append(b.select(gsis_id="pid", season="season", v=pl.Series(Xb @ beta)))
        sums = rct.sums_of(on, {"pm": pm, "rush": pl.concat(vals)}).with_columns(c("season").cast(pl.Int32))
        tables.append(rct.table(tr, sums, "defense").filter(c("season") >= 2020))
    a, b = H.def_fit(tables[0], J.MAIN), H.def_fit(tables[1], J.MAIN)
    d, lo, hi = rct.versus(b, a)
    return {"diff": d, "lo": lo, "hi": hi}


def main(out: Path) -> None:
    x = pl.read_parquet(out / "rush_rates.parquet")
    p = pairs(x)
    res = {"rusher seasons by position (line)": sorted(x.filter(c("group") == "line").group_by("pos").len().rows())}
    for size in (0.03, 0.0):
        res[f"planted {100 * size:+.0f}%"] = plant(p, size)
        print(size, res[f"planted {100 * size:+.0f}%"], flush=True)
    res["as first tested"] = read(p, apart=False, position=False)
    res["position held, one fit"] = read(p, apart=False, position=True)
    res["position held, ends fit apart"] = read(p, apart=True, position=False)
    res["position alone on hits and sacks"] = position_alone(p)
    res["against the first hits-alone forecast"] = baselines(x)
    res["defense roster, position held (no verdict)"] = defense(out, x, p)
    (Path(__file__).parent / "results" / "position.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        if isinstance(v, dict) and "line and edge" in v:
            print(f"\n{k}")
            for n, r in v.items():
                print(f"  {n:14} {100 * r['gain']:+.2f} ({100 * r['lo']:+.2f} to {100 * r['hi']:+.2f}) rows {r['rows']}")
        elif not k.startswith("planted"):
            print(k, v)


if __name__ == "__main__":
    seal()
    main(Path(sys.argv[1]))
