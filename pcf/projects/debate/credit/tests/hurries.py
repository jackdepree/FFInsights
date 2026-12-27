# ruff: noqa: E501
"""I1522: do PFR's hurries add to a rusher's hits and sacks (TESTS_RULES.md)? Run from pcf/:
python projects/debate/credit/tests/hurries.py OUT planted     (first; builds the rates)
python projects/debate/credit/tests/hurries.py OUT results     (needs pipeline.py's OUT too)"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import judge as J

from pcf.core.seal import seal
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.voe import rct
from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
YEARS = range(2018, 2025)
TARGETS = tuple(range(2020, 2025))
FLOOR = 150
GROUPS = ("line", "edge", "ilb")
DECIDING = ("line", "edge")
DRAWS = 200


# ---------------------------------------------------------------- rates
def rates() -> tuple[pl.DataFrame, dict]:
    """One row per DL or LB season with 150+ dropbacks on the field: h (hits or sacks a dropback),
    u (hurries a dropback), both centred by season and group, and the main team."""
    f = D.frames(YEARS)
    on = R.on_field(f)
    snaps = R.pass_snaps(f.plays, on).filter(c("season").is_in(list(YEARS)))
    x = snaps.group_by("pid", "season").agg(drop=pl.len(), h=c("h").sum(), war=c("grp").first())
    x = x.join(R.meta(on).filter(c("side") == "d").select("pid", "season", "team"), on=["pid", "season"], how="left")
    view = Gateway(TableSource(seasons=list(YEARS))).view(END_OF_TIME, "retrospective", {"player_game": ("roster", "pfr")})
    pg = view.table("player_game").filter(c("season").is_in(list(YEARS)))
    pg = pg.join(f.plays.select("game_id").unique(), on="game_id", how="semi")
    pfr = pg.group_by(pid="gsis_id", season="season").agg(
        hur=c("pfr_def_def_times_hurried").sum(),
        rows=c("pfr_def_def_times_hurried").count(),
        press=c("pfr_def_def_pressures").sum(),
        tgt=c("pfr_def_def_targets").sum(),
        pos=c("depth_chart_position").drop_nulls().mode().sort().first(),
    )
    x = x.with_columns(c("season").cast(pl.Int32)).join(pfr.with_columns(c("season").cast(pl.Int32)), on=["pid", "season"], how="left")
    x = x.filter(c("drop") >= FLOOR)
    note = {"rusher seasons with 150+ dropbacks": x.height, "of them with no PFR defense row (left out)": x.filter(c("rows").fill_null(0) == 0).height}
    x = x.filter(c("rows") > 0)
    share = c("press") / (c("press") + c("tgt"))
    x = x.with_columns(
        group=pl.when(c("pos").is_in(["DE", "DT", "NT", "DL"])).then(pl.lit("line"))
        .when((c("pos") == "OLB") & (share > 0.5)).then(pl.lit("edge"))
        .when(c("pos").is_in(["ILB", "MLB", "LB"])).then(pl.lit("ilb"))
    )
    note["left out: other outside linebackers or positions"] = x.filter(c("group").is_null()).height
    x = x.drop_nulls("group").with_columns(h=c("h") / c("drop"), u=c("hur") / c("drop"))
    x = x.with_columns(h=c("h") - c("h").mean().over("season", "group"), u=c("u") - c("u").mean().over("season", "group"))
    return x.select("pid", "season", "group", "pos", "team", "drop", "h", "u").sort("season", "pid"), note


def pairs_of(x: pl.DataFrame) -> pl.DataFrame:
    """Season s-1's rates beside season s's hit rate; `season` is the target season."""
    last = x.select("pid", season=c("season") + 1, group0="group", team0="team", h0="h", u0="u")
    p = x.select("pid", "season", "team", y="h").join(last, on=["pid", "season"])
    return p.with_columns(group="group0", moved=c("team") != c("team0")).sort("season", "group", "pid")


# ---------------------------------------------------------------- the forecast
def design(h: np.ndarray, u: np.ndarray, hurries: bool) -> np.ndarray:
    return np.column_stack([np.ones(len(h)), h, u] if hurries else [np.ones(len(h)), h])


def walk(p: pl.DataFrame):
    """A function of the outcome giving (se from hits and sacks, se with hurries) on target rows,
    each group's least squares fit on pairs ending before the target season."""
    season, group = p["season"].to_numpy(), p["group"].to_numpy()
    h, u = p["h0"].to_numpy(), p["u0"].to_numpy()
    folds = []
    for t in TARGETS:
        for g in GROUPS:
            tr = np.flatnonzero((season < t) & (group == g))
            te = np.flatnonzero((season == t) & (group == g))
            fit = [(np.linalg.pinv(design(h[tr], u[tr], k)), design(h[te], u[te], k)) for k in (False, True)]
            folds.append((tr, te, fit))
    scored = np.isin(season, TARGETS)

    def run(y: np.ndarray):
        se = np.full((2, len(y)), np.nan)
        for tr, te, fit in folds:
            for k, (inv, X) in enumerate(fit):
                se[k, te] = (y[te] - X @ (inv @ y[tr])) ** 2
        return se[0], se[1]

    return run, scored


def gain_of(se0, se1, ids, seed: int = 0, draws: int = 2000) -> dict:
    """Squared error removed, 90% from players resampled."""
    _, i = np.unique(ids, return_inverse=True)
    a, b = np.bincount(i, se0), np.bincount(i, se1)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), (draws, len(a)))
    lo, hi = np.percentile(1 - b[idx].sum(1) / a[idx].sum(1), [5, 95])
    return {"gain": float(1 - b.sum() / a.sum()), "lo": float(lo), "hi": float(hi), "rows": len(se0), "players": len(a)}


# ---------------------------------------------------------------- planted (the deciding number)
def plant_rates(p: pl.DataFrame, size: float) -> dict:
    """Make up next season's rate as hits' own fit plus k x hurries plus its resampled residuals;
    both forecasts are refit on each draw. k is set so the expected gain is `size`."""
    run, scored = walk(p)
    group, ids = p["group"].to_numpy(), p["pid"].to_numpy()
    h, u, y = p["h0"].to_numpy(), p["u0"].to_numpy(), p["y"].to_numpy()
    base, resid, extra = np.zeros(len(y)), np.zeros(len(y)), np.zeros(len(y))
    for g in GROUPS:
        m = group == g
        X = design(h[m], u[m], False)
        b = np.linalg.lstsq(X, y[m], rcond=None)[0]
        base[m], resid[m] = X @ b, y[m] - X @ b
        extra[m] = u[m] - X @ np.linalg.lstsq(X, u[m], rcond=None)[0]  # hurries' part hits don't have
    rng = np.random.default_rng(7)
    noise = np.empty((DRAWS, len(y)))
    for g in GROUPS:
        m = np.flatnonzero(group == g)
        noise[:, m] = resid[rng.choice(m, (DRAWS, len(m)))]
    use = scored & np.isin(group, DECIDING)

    def draw(k: float, i: int):
        se0, se1 = run(base + k * extra + noise[i])
        return se0[use], se1[use]

    def mean_gain(k: float) -> float:
        return float(np.mean([1 - s1.sum() / s0.sum() for s0, s1 in (draw(k, i) for i in range(DRAWS))]))

    k = 0.0
    if size:
        lo, hi = 0.0, 1.0
        while mean_gain(hi) < size:
            hi *= 2
        for _ in range(30):
            k = (lo + hi) / 2
            lo, hi = (k, hi) if mean_gain(k) < size else (lo, k)
    gains = [gain_of(*draw(k, i), ids[use], seed=i, draws=1000) for i in range(DRAWS)]
    return {"size": size, "k": k, "mean_gain": float(np.mean([g["gain"] for g in gains])),
            "sd_gain": float(np.std([g["gain"] for g in gains])), "found": float(np.mean([g["lo"] > 0 for g in gains]))}


# ---------------------------------------------------------------- the defense roster test
def rusher_values(p: pl.DataFrame, x: pl.DataFrame, hurries: bool) -> pl.DataFrame:
    """(gsis_id, season, v): season s's rates turned into a forecast of s+1 by a fit on pairs
    ending in s or before."""
    out = []
    for s in range(2019, 2025):
        for g in GROUPS:
            tr = p.filter((c("season") <= s) & (c("group") == g))
            te = x.filter((c("season") == s) & (c("group") == g))
            b = np.linalg.lstsq(design(tr["h0"].to_numpy(), tr["u0"].to_numpy(), hurries), tr["y"].to_numpy(), rcond=None)[0]
            out.append(te.select(gsis_id="pid", season="season", v=pl.Series(design(te["h"].to_numpy(), te["u"].to_numpy(), hurries) @ b)))
    return pl.concat(out)


def pm_values(out: Path) -> pl.DataFrame:
    """Version 5's plus-minus part of a defender's forward value a play: multiplier x (rate - repl)."""
    v = pl.read_parquet(out / "values_v5.parquet").filter(c("side") == "d")
    m = pl.read_parquet(out / "mults_v5.parquet").select(grp="term", season=c("through"), m="m")
    v = v.join(m.with_columns(c("season").cast(v["season"].dtype)), on=["grp", "season"])
    v = v.with_columns(v=c("m") * (c("rate") - c("repl"))).drop_nulls("v")
    return v.select(gsis_id="pid", season=c("season").cast(pl.Int32), v="v")


def def_fit(ds: pl.DataFrame, seasons) -> rct.Gain:
    """2020's column weights come from the other seasons; later ones from earlier seasons."""
    se0, se1, keys, ss, pred, ys, r0 = [], [], [], [], [], [], []
    for t in seasons:
        a = ds.filter(c("season") != t) if t == 2020 else ds.filter(c("season") < t)
        b = ds.filter(c("season") == t)
        y = b["rate"].to_numpy()
        p0 = rct._fit_predict("ols", a, b, ["last"])
        p1 = rct._fit_predict("ols", a, b, ["last", "pm", "rush"])
        se0.append((y - p0) ** 2)
        se1.append((y - p1) ** 2)
        keys.append(b["team"].to_numpy())
        ss.append(np.full(b.height, t))
        pred.append(p1)
        ys.append(y)
        r0.append(y - p0)
    g = rct.summarize(*(np.concatenate(z) for z in (se0, se1, keys, ss)))
    g.pred, g.y, g.r0 = np.concatenate(pred), np.concatenate(ys), np.concatenate(r0)
    return g


def def_tables(out: Path, p: pl.DataFrame, x: pl.DataFrame) -> list[pl.DataFrame]:
    tr, on = J.load_rct(out)
    pm = pm_values(out)
    res = []
    for hurries in (False, True):
        sums = rct.sums_of(on, {"pm": pm, "rush": rusher_values(p, x, hurries)}).with_columns(c("season").cast(pl.Int32))
        res.append(rct.table(tr, sums, "defense").filter(c("season") >= 2020))
    return res


# ---------------------------------------------------------------- runs
def planted(out: Path) -> None:
    x, note = rates()
    x.write_parquet(out / "rush_rates.parquet")
    p = pairs_of(x)
    res = {"sample": note, "pairs": p.group_by("group", "season").len().sort("group", "season").rows()}
    for size in (0.03, 0.0):
        res[f"rates {100 * size:+.0f}%"] = plant_rates(p, size)
        print(size, res[f"rates {100 * size:+.0f}%"], flush=True)
    ta, tb = def_tables(out, p, x)
    fa, fb = def_fit(ta, J.MAIN), def_fit(tb, J.MAIN)
    assert np.allclose(fa.y, fb.y)
    for s in (-0.01, 0.01):
        key = f"defense roster {100 * s:+.0f}"
        try:
            res[key] = J.plant_rc(fa, fb, s)
        except ValueError as e:
            res[key] = {"error": str(e)}
        print(key, res[key], flush=True)
    (Path(__file__).parent / "results" / "hurries_planted.json").write_text(json.dumps(res, indent=1))


def results(out: Path) -> None:
    x = pl.read_parquet(out / "rush_rates.parquet")
    p = pairs_of(x)
    run, scored = walk(p)
    se0, se1 = run(p["y"].to_numpy())
    p = p.with_columns(se0=pl.Series(se0), se1=pl.Series(se1)).filter(pl.Series(scored))

    def row(d: pl.DataFrame) -> dict:
        return gain_of(d["se0"].to_numpy(), d["se1"].to_numpy(), d["pid"].to_numpy())

    both = p.filter(c("group").is_in(list(DECIDING)))
    res = {"deciding: line and edge": row(both)}
    for g in GROUPS:
        res[g] = row(p.filter(c("group") == g))
    res["movers, line and edge"] = row(both.filter(c("moved")))
    res["stayers, line and edge"] = row(both.filter(~c("moved")))
    for t in TARGETS:
        res[f"line and edge {t}"] = row(both.filter(c("season") == t))
        res[f"ilb {t}"] = row(p.filter((c("group") == "ilb") & (c("season") == t)))
    coefs = {}
    full = pairs_of(x)
    for g in GROUPS:
        d = full.filter(c("group") == g)
        h, u, y = (d[k].to_numpy() for k in ("h0", "u0", "y"))
        coefs[g] = {
            "hits alone": np.linalg.lstsq(design(h, u, False), y, rcond=None)[0].round(4).tolist(),
            "with hurries": np.linalg.lstsq(design(h, u, True), y, rcond=None)[0].round(4).tolist(),
        }
    res["weights on all pairs (constant, hits, hurries)"] = coefs
    ta, tb = def_tables(out, full, x)
    dr = {}
    for lab, seasons in (("main", J.MAIN), ("2020", (2020,)), *((str(t), (t,)) for t in J.MAIN)):
        a, b = def_fit(ta, seasons), def_fit(tb, seasons)
        d, lo, hi = rct.versus(b, a)
        dr[lab] = {"hits alone": a.gain, "with hurries": b.gain, "diff": d, "lo": lo, "hi": hi}
    res["defense roster"] = dr
    (Path(__file__).parent / "results" / "hurries.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    seal()
    {"planted": planted, "results": results}[sys.argv[2]](Path(sys.argv[1]))
