"""The build's next-season report (rungs 1-7): every kind and position walked, climbed, checked
against trees and 19 shuffled-stage copies, with ranges, calibration, the earlier-seasons check
(W14) and gains per season (W13). Writes `projects/aging/build/next_season.txt`,
`gains_per_season.csv` and `verdicts.json`; caches each walk in `interim/aging_build/`.
"""

from __future__ import annotations

import json

import numpy as np
import polars as pl

from pcf.experts.aging import common as K
from pcf.experts.aging import ladder as L

c = pl.col
STAGE = {"years", "age"}


def walk_path(kind: str, pos: str):
    return K.cache_dir() / f"walk_{kind}_{pos}.parquet"


def _null_bar(s: pl.DataFrame, real: str, pre: str, logit: bool) -> tuple[float, int, bool]:
    e = L.log_loss if logit else L.sq_err
    r = float(e(s, real).sum())
    nulls = [float(e(s, f"{pre}null{i}").sum()) for i in range(K.COPIES)]
    beaten = sum(r < n for n in nulls)
    best = max(1 - n / L_base(s, pre, logit) for n in nulls)
    return best, beaten, beaten == K.COPIES


def L_base(s: pl.DataFrame, pre: str, logit: bool) -> float:
    e = L.log_loss if logit else L.sq_err
    return float(e(s, f"{pre}plain" if not logit else "p:life").sum())


def one(inp: L.Inputs, kind: str, pos: str, out: K.Report, gains_rows: list) -> dict:
    specs = L.all_specs(kind, pos)
    lspecs = L.logit_specs(pos)
    f = L.walk(inp, kind, pos, specs, lspecs)
    s = L.scored(f)
    champ, steps = L.climb(s, kind, pos)
    lchamp, lsteps = L.climb(s, kind, pos, logit=True)
    stage_u = bool(STAGE & set(champ))
    stage_l = bool(STAGE & set(lchamp))
    g2 = L.walk(
        inp, kind, pos, [], [], trees=champ, nulls=K.COPIES,
        null_spec=champ if stage_u else None, null_lspec=lchamp if stage_l else None,
        seed=len(pos) * 101 + (0 if kind == "touch" else 50),
    )  # fmt: skip
    extra = [x for x in g2.columns if x.startswith(("f:trees", "f:null", "p:null"))]
    f = f.join(g2.select("gsis_id", "season", *extra), on=["gsis_id", "season"], how="left")
    s = L.scored(f)
    cn, ln = L.name(champ), L.name(lchamp)
    tg = L.gain(s, "f:trees", f"f:{cn}")
    shipped = "trees" if K.clear(tg) else cn
    bar = L.gain(s, f"f:{shipped}", "f:plain")
    lbar = L.gain(s, f"p:{ln}", "p:life", True)
    nb = _null_bar(s, f"f:{cn}", "f:", False) if stage_u else (float("nan"), 0, None)
    lnb = _null_bar(s, f"p:{ln}", "p:", True) if stage_l else (float("nan"), 0, None)
    out(f"### {kind} share, {pos} ({s.height:,} scored rows, targets 2016-2024)")
    for a, on, g, kept in steps:
        out(f"- {a} on {on}: {K.fmt(g)} -> {'kept' if kept else 'not kept (tie: the simpler rung)'}")
    out(f"- trees on {cn}'s inputs: {K.fmt(tg)} -> {'ship trees' if shipped == 'trees' else 'tie or worse: linear ships'}")
    out(f"- shipped `{shipped}` against the plain baseline: {K.fmt(bar)}")
    if stage_u:
        out(f"- shuffled-stage null: beats {nb[1]} of {K.COPIES} copies (the copies' best {100 * nb[0]:+.2f}% over plain) -> {'pass' if nb[2] else 'FAIL'}")
    out("- still playing: life table, then " + "; ".join(
        f"{a} on {on} {K.fmt(g)} {'kept' if kept else 'not kept'}" for a, on, g, kept in lsteps))
    lp = L.gain(s, "p:plain", "p:life", True)
    out(f"  plain logistic against the life table {K.fmt(lp)}; shipped `{ln}` against the life table {K.fmt(lbar)}")
    if stage_l:
        out(f"  shuffled-stage null: beats {lnb[1]} of {K.COPIES} -> {'pass' if lnb[2] else 'FAIL'}")
    cal = L.calibration(s, f"p:{ln}")
    worst = float((cal["p"] - cal["s"]).abs().filter(cal["n"] >= 30).max() or 0.0)
    out(f"  calibration by tenths (bins with 30+ rows): worst gap {100 * worst:.1f} points; " + ", ".join(
        f"{r['p']:.2f}/{r['s']:.2f} (n {r['n']})" for r in cal.iter_rows(named=True)))
    # ranges (rung 7) on the shipped forecast and still-playing chance
    rf = L.ranges(f, f"f:{shipped}", f"p:{ln}")
    rs = rf.filter(c("T").is_in(list(K.TEST)))
    rsc = L.range_scores(rs)
    groups = {}
    for nm, flt in (
        ("under 26", c("age") < 26), ("26-29", (c("age") >= 26) & (c("age") < 30)),
        ("30+", c("age") >= 30), ("movers", c("moved").fill_null(False)),
        ("stayers", ~c("moved").fill_null(True)),
    ):  # fmt: skip
        groups[nm] = L.range_scores(rs.filter(flt))["coverage"]
    ok_cov = 0.75 <= rsc["coverage"] <= 0.85
    out(f"- ranges: 80% coverage {100 * rsc['coverage']:.1f}% ({'in' if ok_cov else 'OUT of'} 75-85%); range score "
        f"{rsc['range_score']:.3f} points of share; by group " + ", ".join(f"{k} {100 * v:.1f}%" for k, v in groups.items()))
    # the earlier-seasons check (W14)
    e = L.scored(f, K.EARLY)
    early = {}
    if e.height:
        early["shipped_vs_plain"] = L.gain(e, f"f:{shipped}", "f:plain")
        early["life"] = L.gain(e, f"p:{ln}", "p:life", True)
        cur: tuple[str, ...] = ("plain",)
        for a, on, g, kept in steps:
            if kept:
                nxt = tuple(x for x in ("plain", "years", "age", "mileage", "stars") if x in (*cur, a))
                early[f"{a}_kept"] = L.gain(e, f"f:{L.name(nxt)}", f"f:{L.name(cur)}")
                cur = nxt
        out(f"- earlier seasons ({e['T'].min()}-{e['T'].max()}, {e.height:,} rows): shipped against plain {K.fmt(early['shipped_vs_plain'])}; "
            f"still playing against the life table {K.fmt(early['life'])}; " + "; ".join(
                f"{k.replace('_kept', '')} as kept {K.fmt(v)}" for k, v in early.items() if k.endswith("_kept")))
    else:
        out("- earlier seasons: none walkable (snap counts begin 2013)")
    out("")
    # gains per season (W13)
    comps = [("shipped_vs_plain", f"f:{shipped}", "f:plain", False),
             ("still_vs_life", f"p:{ln}", "p:life", True)]
    cur = ("plain",)
    for a, on, g, kept in steps:
        nxt = tuple(x for x in ("plain", "years", "age", "mileage", "stars") if x in (*cur, a))
        comps.append((f"{a}_on_{L.name(cur)}", f"f:{L.name(nxt)}", f"f:{L.name(cur)}", False))
        if kept:
            cur = nxt
    allT = L.scored(f, (*K.EARLY, *K.TEST))
    for label, new, old, lg in comps:
        for T, v in L.per_season(allT, new, old, lg).items():
            gains_rows.append({"kind": kind, "pos": pos, "comparison": label, "season": T, "gain": v,
                               "window": "test" if T in K.TEST else "earlier"})
    rf.write_parquet(walk_path(kind, pos))
    return {
        "champ": cn, "shipped": shipped, "lchamp": ln,
        "steps": [[a, on, list(g), kept] for a, on, g, kept in steps],
        "lsteps": [[a, on, list(g), kept] for a, on, g, kept in lsteps],
        "trees": list(tg), "bar": list(bar), "life_bar": list(lbar), "plain_vs_life": list(lp),
        "null": [nb[0], nb[1], nb[2]], "lnull": [lnb[0], lnb[1], lnb[2]],
        "coverage": rsc["coverage"], "range_score": rsc["range_score"], "coverage_groups": groups,
        "calibration_worst": worst,
        "early": {k: list(v) for k, v in early.items()},
        "rows": s.height,
    }


def next_season(inp: L.Inputs | None = None) -> dict:
    inp = inp or L.Inputs()
    out = K.Report("next_season")
    out("# Aging's build: next season (rungs 1-7)", "",
        "Gains are the share of the simpler rung's weighted squared error (usage) or log loss (still playing) removed, "
        "on target seasons 2016-2024; 90% intervals from resampling players. A rung is kept only where its interval "
        "clears 0. The 2025 vault stays closed.", "")
    res: dict = {}
    gains_rows: list = []
    for kind in ("touch", "snap"):
        res[kind] = {}
        for pos in K.KINDS[kind]:
            res[kind][pos] = one(inp, kind, pos, out, gains_rows)
    pl.DataFrame(gains_rows).write_csv(K.report_dir() / "gains_per_season.csv")
    # pooled lines (each position weighs the same)
    for kind in ("touch", "snap"):
        bars = [v["bar"][0] for v in res[kind].values()]
        lives = [v["life_bar"][0] for v in res[kind].values()]
        out(f"Pooled {kind}: shipped against plain {100 * np.mean(bars):+.2f}% (mean over positions); still playing against the life table {100 * np.mean(lives):+.2f}%")
    out.save()
    (K.report_dir() / "verdicts.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    return res
