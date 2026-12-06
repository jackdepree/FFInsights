# ruff: noqa: E501
"""Round 2, next season: N0-N3, I203, I152, I184 and the ranges (N1-N5, N10-N12).
Run from pcf/:  python -W ignore projects/player-opportunity/build2/nextseason.py > projects/player-opportunity/build2/nextseason.txt"""
import numpy as np
import polars as pl
from pcf.composites.player_opportunity import frame as F, model as M, season as S

c = pl.col
TEST = list(range(2019, 2025))
WALKS = list(range(2018, 2025))
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
Z = S.Z


def feats(rung: str, y: str):
    rate = "d_tps" if y == "targets" else "d_cps"
    n1 = [f"o1_{y}", f"o2_{y}", "has2", "yrs", "gp1"]
    return {
        "n0": [f"o1_{y}"], "n1": n1, "n1b": n1 + ["ag_snap", "ag_touch"],
        "n2": ["raw", "nohist"], "n2b": n1 + ["raw", "nohist"], "n3lvl": n1 + [f"r_{z}" for z in Z],
        "n3": n1 + [f"r_{z}" for z in Z] + [f"dz_{z}" for z in Z] + ["d_snap", rate],
    }[rung]


def run(x, d, rung, test=WALKS, train_from=2017, shuffle=(), seed=0):
    out = None
    for y in ("targets", "carries"):
        f = feats(rung, y)
        sh = [k for k in shuffle if k in f or k in ("d_snap",) or k.startswith("dz_") or k in ("d_tps", "d_cps")]
        sh = [k for k in sh if k in f]
        w = S.walk(x, d, f"y_{y}", f, test, train_from, raw="x" if rung in ("n2", "n2b") else None, shuffle=sh, seed=seed)
        w = w.select("gsis_id", "season", "pos", "yrs", "team_season", f"y_{y}", "o1_targets", "o1_carries", pred=c("pred"))
        w = w.rename({"pred": f"{y}_pred"})
        out = w if out is None else out.join(w.select("gsis_id", "season", f"{y}_pred", f"y_{y}"), on=S.KEYS)
    out = out.with_columns(pred=c("targets_pred") + c("carries_pred"), y_opps=c("y_targets") + c("y_carries"))
    return out


def g(a, b, label, rows=None, truth="y_opps"):
    r = S.gain(a, b, truth, rows)
    print(f"{label}: {pct(r[0])} (90% {pct(r[1])} to {pct(r[2])}) " + " ".join(f"{s%100:02d}:{100*v:+.2f}" for s, v in r[3].items()), flush=True)
    return r


def copies(x, d, rung, base, shuffle, label, rows, n=19):
    best, vals = -9, []
    for sd in range(1, n + 1):
        cp = run(x, d, rung, shuffle=shuffle, seed=sd)
        v = S.gain(cp, base, "y_opps", rows)[0]
        vals.append(v)
    print(f"  {label}: copies' best ({n}) {pct(max(vals))}")
    return max(vals)


def main():
    d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
    x = S.frame(d)
    print(f"next-season rows {x.height:,}; 2019-2024 test rows {x.filter(c('season').is_in(TEST)).height:,}; train from 2017 (role table's first season)")
    P = {k: run(x, d, k) for k in ("n0", "n1", "n1b", "n2", "n2b", "n3lvl", "n3")}
    rows = c("season").is_in(TEST)
    print("\n== The ladder on next season's opportunities per game (2019-2024, every rostered player, unconditional)")
    for a, b in (("n1", "n0"), ("n2", "n1"), ("n2b", "n1"), ("n3lvl", "n1"), ("n3", "n3lvl"), ("n3", "n1"), ("n2", "n0")):
        for lab, tr in (("opps", "y_opps"),):
            g(P[a], P[b], f"{a} against {b}, {lab}", rows, tr)
    for tgt in ("targets", "carries"):
        for a, b in (("n1", "n0"), ("n2", "n1"), ("n2b", "n1"), ("n3", "n3lvl")):
            r = S.gain(P[a].with_columns(pred=c(f"{tgt}_pred")), P[b].with_columns(pred=c(f"{tgt}_pred")), f"y_{tgt}", rows)
            print(f"  {tgt}: {a} against {b}: {pct(r[0])} ({pct(r[1])} to {pct(r[2])})")
    for pos in ("RB", "WR", "TE"):
        r = S.gain(P["n2"], P["n1"], "y_opps", rows & (c("pos") == pos)); r2 = S.gain(P["n1"], P["n0"], "y_opps", rows & (c("pos") == pos))
        print(f"  {pos}: n1/n0 {pct(r2[0])} ({pct(r2[1])},{pct(r2[2])}); n2/n1 {pct(r[0])} ({pct(r[1])},{pct(r[2])})")
    print("\n== I203: aging's snap and touch share added beside the pulled last two seasons (N1b against N1)")
    r203 = g(P["n1b"], P["n1"], "I203 n1b against n1", rows)
    copies(x, d, "n1b", P["n1"], ["ag_snap", "ag_touch"], "I203", rows)
    print("\n== I152: role drift beside the role's level (N3 against N3lvl)")
    r152 = g(P["n3"], P["n3lvl"], "I152 n3 against n3lvl", rows)
    g(P["n3lvl"], P["n1"], "  the role's level against n1", rows)
    young = c("yrs") <= 2
    ry = g(P["n3"], P["n3lvl"], "  I152, years in the league <= 2", rows & young)
    ro = g(P["n3"], P["n3lvl"], "  I152, years in the league >= 3", rows & ~young)
    copies(x, d, "n3", P["n3lvl"], [f"dz_{z}" for z in Z] + ["d_snap", "d_tps", "d_cps"], "I152", rows)
    # ---------------- ranges
    print("\n== Ranges: 80%, next season's opportunities per game, per position; I184: the noise term from the forecast or from last season's rate")
    def ranges(p, scale, label):
        j = p.with_columns(m=c("pred"), s=c(scale).fill_null(0.0), z=None)
        j = j.with_columns(z=(c("y_opps") - c("m")) / (c("s") + 0.25).sqrt())
        out = []
        for s in TEST:
            tr = j.filter(c("season") < s)
            qs = tr.group_by("pos").agg(z10=c("z").quantile(0.1), z50=c("z").quantile(0.5), z90=c("z").quantile(0.9))
            e = j.filter(c("season") == s).join(qs, on="pos", how="left")
            sc = (c("s") + 0.25).sqrt()
            out.append(e.with_columns(q10=(c("m") + sc * c("z10")).clip(lower_bound=0.0), q50=(c("m") + sc * c("z50")).clip(lower_bound=0.0), q90=(c("m") + sc * c("z90")).clip(lower_bound=0.0)))
        r = pl.concat(out)
        line = []
        for pos in ("RB", "WR", "TE"):
            e = r.filter(c("pos") == pos)
            cov = float(((e["y_opps"] >= e["q10"]) & (e["y_opps"] <= e["q90"])).mean())
            line.append(f"{pos} cover {100*cov:.1f}%")
        rs = float(M.pinball(r.select("q10", "q50", "q90").to_numpy(), r["y_opps"].to_numpy()).mean())
        print(f"  {label}: " + "; ".join(line) + f"; range score {rs:.4f}")
        return r, rs
    n2 = P["n1"].with_columns(last=c("o1_targets") + c("o1_carries"))
    _, rs_f = ranges(n2, "pred", "scale by the forecast (N1's opportunities)")
    _, rs_l = ranges(n2, "last", "scale by last season's opportunities (plus the fitted z)")
    print(f"  I184: forecast attempts in the noise term against last season's: range score {pct(1 - rs_f / rs_l)} better (negative = worse)")
    # a plain scale: last season's rate and no refit z (N0 with a constant sd by position)
    _ = ranges(P["n3"].with_columns(last=c("o1_targets") + c("o1_carries")), "pred", "N3, scale by its forecast")
    _ = ranges(P["n2"].with_columns(last=c("o1_targets") + c("o1_carries")), "pred", "N2, scale by its forecast")
    # earlier seasons (W14)
    print("\n== Earlier seasons (W14): target seasons 2016-2018 trained from 2015 (aging's snap share exists from 2016; roles from 2017 on, so only N0-N2)")
    E = [2016, 2017, 2018]
    e = {k: run(x, d, k, test=E, train_from=2015) for k in ("n0", "n1", "n2", "n2b")}
    er = c("season").is_in(E)
    for a, b in (("n1", "n0"), ("n2", "n1"), ("n2b", "n1")):
        g(e[a], e[b], f"  {a} against {b}", er)
    for k, p in P.items():
        p.write_parquet(F.cache_dir() / f"next_{k}.parquet")
    x.write_parquet(F.cache_dir() / "next_frame.parquet")


main()
