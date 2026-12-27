# ruff: noqa: E501
"""The two judges of I1523 and I1524 and their planted checks (TESTS_RULES.md). Run from pcf/:
python projects/debate/credit/tests/judge.py OUT planted     (first)
python projects/debate/credit/tests/judge.py OUT results"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal
from pcf.experts.voe import rct
from pcf.experts.war import gate as T

c = pl.col
MAIN = (2021, 2022, 2023, 2024)
EARLY_W = (2018, 2019, 2020)
EARLY_R = (2018, 2019, 2020)
DRAWS = 200


def load_rct(out: Path):
    import os

    d = Path(os.environ["PCF_DATA_DIR"]) / "interim" / "voe"
    plays = pl.read_parquet(d / "outcomes.parquet").filter(c("season") <= 2024)
    keys = plays.select("game_id", "play_id", "season", "posteam", "defteam")
    on = pl.read_parquet(d / "on_field.parquet").join(keys, on=["game_id", "play_id"]).drop_nulls("gsis_id")
    on = on.with_columns(team=pl.when(c("side") == "offense").then(c("posteam")).otherwise(c("defteam")))
    return rct.team_rates(plays), on


def units_of(out: Path, name: str) -> pl.DataFrame:
    return pl.read_parquet(out / f"units_{name}.parquet").sort("season", "week", "team", "side")


# ---------------------------------------------------------------- weekly
def weekly(base: pl.DataFrame, new: pl.DataFrame, seasons, side: str = "o") -> dict:
    j = base.select("season", "week", "team", "side", "uvg", pa="mean").join(
        new.select("team", "season", "week", "side", pb="mean"), on=["team", "season", "week", "side"]
    )
    j = j.filter(c("season").is_in(list(seasons)) & (c("side").is_in([side] if side != "both" else ["o", "d"])))
    j = j.with_columns(wk=c("season").cast(pl.String) + "_" + c("week").cast(pl.String)).sort("season", "week", "team", "side")
    a, b = j.rename({"pa": "pred"}), j.rename({"pb": "pred"})
    teams = T.error_gain(a, b, cluster="team")
    weeks = T.error_gain(a, b, cluster="wk")
    return {"gain": teams[0], "lo": teams[1], "hi": teams[2], "wk_lo": weeks[1], "wk_hi": weeks[2]}


# ---------------------------------------------------------------- roster change
def values_for(out: Path, name: str, col: str) -> pl.DataFrame:
    v = pl.read_parquet(out / f"values_{name}.parquet").filter(c("side") == "o")
    v = v.with_columns(v=c("forward_points") / c("n") if col == "forward" else c("g"))
    return v.drop_nulls("v").select(gsis_id="pid", season=c("season").cast(pl.Int32), v="v")


def rc_table(tr, on, vals, col: str, side: str = "offense") -> pl.DataFrame:
    sums = rct.sums_of(on, {"v": vals}).with_columns(c("season").cast(pl.Int32))
    first = 2018 if col == "forward" else 2017
    return rct.table(tr, sums, side).filter(c("season") >= first)


def rc_gain(ds: pl.DataFrame, seasons, cols=("v",)) -> rct.Gain:
    se0, se1, keys, ss = [], [], [], []
    for t in seasons:
        others = t == 2018
        a = ds.filter(c("season") != t) if others else ds.filter(c("season") < t)
        b = ds.filter(c("season") == t)
        if b.height == 0 or a.height < 20:
            continue
        y = b["rate"].to_numpy()
        se0.append((y - rct._fit_predict("ols", a, b, ["last"])) ** 2)
        se1.append((y - rct._fit_predict("ols", a, b, ["last", *cols])) ** 2)
        keys.append(b["team"].to_numpy())
        ss.append(np.full(b.height, t))
    se0, se1, keys, ss = (np.concatenate(x) for x in (se0, se1, keys, ss))
    return rct.summarize(se0, se1, keys, ss)


def rc_fit(ds: pl.DataFrame, seasons, cols) -> rct.Gain:
    """`rc_gain` with the forecasts kept: `.pred`, `.y`, and `.r0` (last season's alone, error)."""
    g = rc_gain(ds, seasons, cols)
    pred, ys, r0 = [], [], []
    for t in seasons:
        a = ds.filter(c("season") != t) if t == 2018 else ds.filter(c("season") < t)
        b = ds.filter(c("season") == t)
        if b.height == 0 or a.height < 20:
            continue
        y = b["rate"].to_numpy()
        pred.append(rct._fit_predict("ols", a, b, ["last", *cols]))
        r0.append(y - rct._fit_predict("ols", a, b, ["last"]))
        ys.append(y)
    g.pred, g.y, g.r0 = np.concatenate(pred), np.concatenate(ys), np.concatenate(r0)
    return g


def rc(tr, on, out, name, col, seasons) -> dict:
    a = rc_gain(rc_table(tr, on, values_for(out, "v5", col), col), seasons)
    b = rc_gain(rc_table(tr, on, values_for(out, name, col), col), seasons)
    d, lo, hi = rct.versus(b, a)
    return {"v5": a.gain, "new": b.gain, "diff": d, "lo": lo, "hi": hi}


# ---------------------------------------------------------------- planted
def _lstsq(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def lam_for(size: float, D: float, E: float) -> float:
    """y = pa + lam (pn - pa) + e makes pn's expected error removed (2 lam - 1) D / (lam^2 D + E):
    the lam for `size`, by bisection on the rising part of that curve."""
    g = lambda x: (2 * x - 1) * D / (x * x * D + E)
    mid = 0.5
    top = (1 + np.sqrt(1 + 4 * E / D)) / 2
    lo, hi = (1 - top, mid) if size < 0 else (mid, top)
    if not g(lo) <= size <= g(hi):
        raise ValueError(f"size {size} can't be planted: the two forecasts differ too little")
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if g(m) < size else (lo, m)
    return (lo + hi) / 2


def plant_weekly(base: pl.DataFrame, new: pl.DataFrame, size: float, seed: int = 7) -> dict:
    """base, new: the walk-forward units of v5 and the variant. Forecasts stay as they are; only
    the outcome is made up."""
    j = base.select("season", "week", "team", "side", "uvg", pa="mean").join(
        new.select("team", "season", "week", "side", pn="mean"), on=["team", "season", "week", "side"]
    ).sort("season", "week", "team", "side")
    season, wk = j["season"].to_numpy(), (j["season"] * 100 + j["week"]).to_numpy()
    pa, pn = j["pa"].to_numpy(), j["pn"].to_numpy()
    resid = j["uvg"].to_numpy() - pa
    scored = np.isin(season, MAIN) & (j["side"].to_numpy() == "o")
    d = pn - pa
    for s in MAIN:  # noise of mean zero in each season, so the planted size is what's expected
        resid[(season == s) & scored] -= resid[(season == s) & scored].mean()
    lam = lam_for(size, float((d[scored] ** 2).sum()), float((resid[scored] ** 2).sum()))
    weeks = {s: np.unique(wk[season == s]) for s in MAIN}
    at = {w: np.flatnonzero((wk == w) & scored) for s in MAIN for w in weeks[s]}
    _, ti = np.unique(j["team"].to_numpy()[scored], return_inverse=True)
    rng = np.random.default_rng(seed)
    found, rule, gains = 0, 0, []
    for _ in range(DRAWS):
        e = np.zeros(len(pa))
        for s in MAIN:
            for w in weeks[s]:
                src = at[rng.choice(weeks[s])]
                e[at[w]] = resid[rng.choice(src, len(at[w]))]
        y = pa + lam * d + e
        a = np.bincount(ti, ((y - pa)[scored]) ** 2)
        b = np.bincount(ti, ((y - pn)[scored]) ** 2)
        idx = rng.integers(0, len(a), (2000, len(a)))
        boot = 1 - b[idx].sum(1) / a[idx].sum(1)
        lo, hi = np.percentile(boot, [5, 95])
        g = 1 - b.sum() / a.sum()
        gains.append(g)
        found += (lo > 0) if size > 0 else (hi < 0)
        rule += g >= -0.001
    return {"size": size, "lam": lam, "mean_gain": float(np.mean(gains)), "sd_gain": float(np.std(gains)),
            "found": float(found / DRAWS), "noharm_rule_passes": float(rule / DRAWS)}


def plant_rc(a_: rct.Gain, b_: rct.Gain, size: float, seed: int = 7) -> dict:
    """a_, b_: v5's and the variant's real fits (same rows). Their forecasts stay; the team's rate
    is made up from v5's forecast. `size` in points of last season's error (0.003 = 0.3 points)."""
    pa, pn, y0, last_err, teams = a_.pred, b_.pred, a_.y, a_.se0, a_.teams
    resid = y0 - pa
    for s in np.unique(a_.seasons):
        resid[a_.seasons == s] -= resid[a_.seasons == s].mean()
    d = pn - pa
    u, ti = np.unique(teams, return_inverse=True)
    rows = [np.flatnonzero(ti == i) for i in range(len(u))]
    D, E, S0 = float((d**2).sum()), float((resid**2).sum()), float(last_err.sum())
    want = size * S0  # the drop in squared error the variant should have over v5
    lam = (1 + want / D) / 2  # ((y - pa)^2 - (y - pn)^2) summed = (2 lam - 1) D
    p0 = y0 - a_.r0  # the forecast from last season's rate alone
    rng = np.random.default_rng(seed)
    found, rule, gains = 0, 0, []
    for _ in range(DRAWS):
        e = np.empty(len(pa))
        for r in rows:
            e[r] = resid[rng.choice(rows[rng.integers(0, len(u))], len(r))]
        y = pa + lam * d + e
        z = np.bincount(ti, (y - p0) ** 2)
        a = np.bincount(ti, (y - pa) ** 2)
        b = np.bincount(ti, (y - pn) ** 2)
        idx = rng.integers(0, len(u), (1000, len(u)))
        boot = (a[idx].sum(1) - b[idx].sum(1)) / z[idx].sum(1)
        lo, hi = np.percentile(boot, [5, 95])
        g = (a.sum() - b.sum()) / z.sum()
        gains.append(g)
        found += (lo > 0) if size > 0 else (hi < 0)
        rule += g >= 0
    return {"size": size, "lam": lam, "lam2D_over_E": lam**2 * D / E, "mean_gain": float(np.mean(gains)),
            "sd_gain": float(np.std(gains)), "found": float(found / DRAWS), "rule_says_no_fall": float(rule / DRAWS)}


def planted(out: Path) -> None:
    tr, on = load_rct(out)
    res = {}
    base = units_of(out, "v5")
    for name, sizes in (("A", (0.0005, -0.001)), ("B", (0.0015, -0.001))):
        new = units_of(out, name)
        for s in sizes:
            key = f"{name} weekly {100 * s:+.2f}%"
            res[key] = plant_weekly(base, new, s)
            print(key, res[key], flush=True)
        fa = rc_fit(rc_table(tr, on, values_for(out, "v5", "forward"), "forward"), MAIN, ["v"])
        fb = rc_fit(rc_table(tr, on, values_for(out, name, "forward"), "forward"), MAIN, ["v"])
        assert np.allclose(fa.y, fb.y)
        for s in (-0.003, 0.003):
            key = f"{name} roster {100 * s:+.1f}"
            res[key] = plant_rc(fa, fb, s)
            print(key, res[key], flush=True)
    (out / "planted.json").write_text(json.dumps(res, indent=1))


# ---------------------------------------------------------------- results
def results(out: Path) -> None:
    tr, on = load_rct(out)
    base = units_of(out, "v5")
    res = {}
    for name, ref in (("A", "v5"), ("B", "v5"), ("B", "A"), ("Awhole", "v5"), ("Aruns", "v5"), ("Awhole", "A"), ("Aruns", "A")):
        key = f"{name} vs {ref}"
        r = {}
        b, n = units_of(out, ref), units_of(out, name)
        r["weekly"] = {"main": weekly(b, n, MAIN), "earlier": weekly(b, n, EARLY_W),
                       **{str(s): weekly(b, n, (s,)) for s in (*EARLY_W, *MAIN)},
                       "main defense": weekly(b, n, MAIN, "d"), "main both": weekly(b, n, MAIN, "both")}
        for col in ("forward", "rate"):
            def diff(seasons, col=col):
                a_ = rc_gain(rc_table(tr, on, values_for(out, ref, col), col), seasons)
                b_ = rc_gain(rc_table(tr, on, values_for(out, name, col), col), seasons)
                d, lo, hi = rct.versus(b_, a_)
                return {"ref": a_.gain, "new": b_.gain, "diff": d, "lo": lo, "hi": hi}

            early = EARLY_R if col == "forward" else (2017, 2018, 2019, 2020)
            r[f"roster {col}"] = {"main": diff(MAIN), "earlier": diff(early), **{str(s): diff((s,)) for s in (*early, *MAIN)}}
        res[key] = r
        print(f"\n=== {key}")
        for judge, d in r.items():
            for lab, v in d.items():
                if judge == "weekly":
                    print(f"  weekly {lab:12s} {100 * v['gain']:+.3f}% ({100 * v['lo']:+.3f} to {100 * v['hi']:+.3f}; season-weeks {100 * v['wk_lo']:+.3f} to {100 * v['wk_hi']:+.3f})")
                else:
                    print(f"  {judge} {lab:8s} {100 * v['diff']:+.2f} points ({100 * v['lo']:+.2f} to {100 * v['hi']:+.2f}); {ref} {100 * v['ref']:+.2f}, {name} {100 * v['new']:+.2f}")
    (out / "results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    seal()
    {"planted": planted, "results": results}[sys.argv[2]](Path(sys.argv[1]))
