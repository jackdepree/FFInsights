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
from pcf.experts.war import run as X

sys.path.insert(0, str(Path(__file__).parent))
from pipeline import FEATS  # noqa: E402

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


def full_units(out: Path, name: str) -> pl.DataFrame:
    """Units from 2017 on (the training rows too): the walk file holds 2018 on, so 2017 comes from
    the saved training frame."""
    return pl.read_parquet(out / f"train_{name}.parquet").sort("season", "week", "team", "side")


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


def rc(tr, on, out, name, col, seasons) -> dict:
    a = rc_gain(rc_table(tr, on, values_for(out, "v5", col), col), seasons)
    b = rc_gain(rc_table(tr, on, values_for(out, name, col), col), seasons)
    d, lo, hi = rct.versus(b, a)
    return {"v5": a.gain, "new": b.gain, "diff": d, "lo": lo, "hi": hi}


# ---------------------------------------------------------------- planted
def _lstsq(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def plant_weekly(base: pl.DataFrame, new: pl.DataFrame, size: float, seed: int = 7) -> dict:
    """base, new: the training frames (2017 on) of v5 and the variant, same row order."""
    season = base["season"].to_numpy()
    wk = (base["season"] * 100 + base["week"]).to_numpy()
    y = base["uvg"].to_numpy()
    side = base["side"].to_numpy()
    team = base["team"].to_numpy()
    Xa, Xb = T._design(base, FEATS, True), T._design(new, FEATS, True)

    def walk(X, yy):
        p = np.full(len(yy), np.nan)
        for s in (2017, *X_WALK):
            tr = season <= 2017 if s == 2017 else season < s
            te = season == s
            p[te] = X[te] @ _lstsq(X[tr], yy[tr])
        return p

    pa, pn = walk(Xa, y), walk(Xb, y)
    resid = y - pa
    # the part of one forecast that the other one's columns can't rebuild: a gain is planted in the
    # variant's, a loss in version 5's
    r = hidden(pn, Xa) if size > 0 else hidden(pa, Xb)
    weeks = {s: np.unique(wk[season == s]) for s in np.unique(season)}
    byweek = {w: resid[wk == w] for w in np.unique(wk)}
    scored = np.isin(season, MAIN) & (side == "o")
    _, ti = np.unique(team[scored], return_inverse=True)

    def draws(n):
        rng = np.random.default_rng(seed)
        out = []
        for _ in range(n):
            e = np.empty(len(y))
            for s, ws in weeks.items():
                for w in ws:
                    src = byweek[rng.choice(ws)]
                    e[wk == w] = rng.choice(src, (wk == w).sum())
            out.append(e)
        return out

    def one(k, e):
        yy = pa + k * r + e
        ea = (yy - walk(Xa, yy))[scored] ** 2
        eb = (yy - walk(Xb, yy))[scored] ** 2
        return np.bincount(ti, ea), np.bincount(ti, eb)

    es = draws(DRAWS)

    def mean_gain(k):
        g = [one(k, e) for e in es[:50]]
        return float(np.mean([1 - b.sum() / a.sum() for a, b in g]))

    k = calibrate(mean_gain, size)
    rng = np.random.default_rng(11)
    found, rule, gains = 0, 0, []
    for e in es:
        a, b = one(k, e)
        idx = rng.integers(0, len(a), (2000, len(a)))
        boot = 1 - b[idx].sum(1) / a[idx].sum(1)
        lo, hi = np.percentile(boot, [5, 95])
        g = 1 - b.sum() / a.sum()
        gains.append(g)
        found += (lo > 0) if size > 0 else (hi < 0)
        rule += (g >= -0.001)
    return {"size": size, "k": k, "mean_gain": float(np.mean(gains)), "sd_gain": float(np.std(gains)),
            "found": found / DRAWS, "noharm_rule_passes": rule / DRAWS}


def hidden(p: np.ndarray, X: np.ndarray) -> np.ndarray:
    return p - X @ _lstsq(X, p)


def calibrate(mean_gain, size: float) -> float:
    """k >= 0 giving the average gain `size`: a larger k raises the gain for a planted gain and
    lowers it for a planted loss. At k = 0 the average is already past a tiny target only by
    fitting noise; then k is 0."""
    sign = 1 if size > 0 else -1
    lo, hi = 0.0, 1.0
    if sign * mean_gain(0.0) >= sign * size:
        return 0.0
    for _ in range(20):
        if sign * mean_gain(hi) >= sign * size:
            break
        lo, hi = hi, hi * 2
    for _ in range(18):
        mid = (lo + hi) / 2
        if sign * mean_gain(mid) < sign * size:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def rc_rows(dsa: pl.DataFrame, dsb: pl.DataFrame):
    """Matched arrays for the planted roster-change test."""
    j = dsa.join(dsb.select("team", "season", v2="v"), on=["team", "season"], how="left").sort("season", "team")
    return j


def plant_rc(j: pl.DataFrame, size: float, base_cols: list[str], new_cols: list[str], targets=MAIN, seed: int = 7, others=(2018,)) -> dict:
    """j: team-season rows with `rate`, `last` and both column sets. `size` in points of last
    season's error (0.003 = 0.3 points)."""
    season = j["season"].to_numpy()
    team = j["team"].to_numpy()
    y = j["rate"].to_numpy()
    one_ = np.ones(len(y))
    X0 = np.column_stack([one_, j["last"].to_numpy()])
    Xa = np.column_stack([X0] + [j[c_].to_numpy() for c_ in base_cols])
    Xb = np.column_stack([X0] + [j[c_].to_numpy() for c_ in new_cols])

    def walk(X, yy):
        p = np.full(len(yy), np.nan)
        for s in np.unique(season):
            te = season == s
            tr = (season != s) if s in others else (season < s)
            if tr.sum() >= 20:
                p[te] = X[te] @ _lstsq(X[tr], yy[tr])
        return p

    pa, pn = walk(Xa, y), walk(Xb, y)
    ok = ~np.isnan(pa)
    resid = np.where(ok, y - pa, 0.0)
    pa = np.where(ok, pa, y)
    pn = np.where(ok, pn, y)
    d = np.where(ok, hidden(np.where(ok, pn, pa), Xa) if size > 0 else hidden(pa, Xb), 0.0)
    teams, ti = np.unique(team, return_inverse=True)
    rows = [np.flatnonzero(ti == i) for i in range(len(teams))]
    pool = [resid[r][ok[r]] for r in rows]
    scored = np.isin(season, targets)

    rng = np.random.default_rng(seed)
    es = []
    for _ in range(DRAWS):
        e = np.empty(len(y))
        for i, r in enumerate(rows):
            e[r] = rng.choice(pool[rng.integers(0, len(teams))], len(r))
        es.append(e)

    def one(k, e):
        yy = pa + k * d + e
        p0, p1, p2 = walk(X0, yy), walk(Xa, yy), walk(Xb, yy)
        return tuple(np.bincount(ti[scored], ((yy - p)[scored]) ** 2, len(teams)) for p in (p0, p1, p2))

    def mean_gain(k):
        g = [one(k, e) for e in es[:50]]
        return float(np.mean([(a.sum() - b.sum()) / z.sum() for z, a, b in g]))

    k = calibrate(mean_gain, size)
    rng = np.random.default_rng(11)
    found, rule, gains = 0, 0, []
    for e in es:
        z, a, b = one(k, e)
        idx = rng.integers(0, len(teams), (1000, len(teams)))
        boot = (a[idx].sum(1) - b[idx].sum(1)) / z[idx].sum(1)
        lo, hi = np.percentile(boot, [5, 95])
        g = (a.sum() - b.sum()) / z.sum()
        gains.append(g)
        found += (lo > 0) if size > 0 else (hi < 0)
        rule += (g >= 0)
    return {"size": size, "k": k, "mean_gain": float(np.mean(gains)), "sd_gain": float(np.std(gains)),
            "found": found / DRAWS, "rule_says_no_fall": rule / DRAWS}


X_WALK = X.WALK


def planted(out: Path) -> None:
    tr, on = load_rct(out)
    res = {}
    base = full_units(out, "v5")
    for name, sizes in (("A", (0.0005, -0.001)), ("B", (0.0015, -0.001))):
        new = full_units(out, name)
        for s in sizes:
            res[f"{name} weekly {100 * s:+.2f}%"] = plant_weekly(base, new, s)
            print(name, "weekly", s, res[f"{name} weekly {100 * s:+.2f}%"], flush=True)
        ja = rc_table(tr, on, values_for(out, "v5", "forward"), "forward")
        j = rc_rows(ja, rc_table(tr, on, values_for(out, name, "forward"), "forward"))
        for s in (-0.003, 0.003):
            res[f"{name} roster {100 * s:+.1f}"] = plant_rc(j, s, ["v"], ["v2"])
            print(name, "roster", s, res[f"{name} roster {100 * s:+.1f}"], flush=True)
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
