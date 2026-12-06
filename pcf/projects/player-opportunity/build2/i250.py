# ruff: noqa: E501
"""I250 (N6): the QB room's rotation added to aging's shipped QB touch-share rung (`plain+years+age`), on 2016-2024 and
2010-2015, players resampled, 19 copies with the rotation moved among QBs of the same target season. Aging's own walk
(`pcf.experts.aging`), as night batch N2's I229 look 4 ran it.
Run from pcf/:  python -W ignore projects/player-opportunity/build2/i250.py > projects/player-opportunity/build2/i250.txt"""
import numpy as np
import polars as pl
from pcf.composites.player_opportunity import model as M
from pcf.experts.aging import common as K, frame as F, ladder as L

c = pl.col
SPEC = ("plain", "years", "age")
EARLY, TEST = list(range(2010, 2016)), list(range(2016, 2025))


def rotation(seasons):
    s = seasons.filter((c("pos") == "QB") & (c("t_num") > 0))
    return s.group_by("team", "season").agg(rot=1 - c("t_num").max() / c("t_num").sum())


def walk(inp, rot, seed=None):
    R = inp.base["touch"].filter(c("pos") == "QB").join(rot, on=["team", "season"], how="left")
    out = []
    for T in range(2007, K.LAST + 1):
        k = inp.k("touch", "QB", T)
        if not np.isfinite(k):
            continue
        P = F.pulled(R, {"QB": k})
        tr = P.filter((c("T") < T) & c("y").is_not_null())
        te = P.filter((c("T") == T) & c("y").is_not_null())
        if tr.height < 100 or te.height == 0:
            continue
        if seed is not None:
            te = M.shuffle_within(te.with_columns(rot=c("rot").fill_null(0.0)), ["rot"], ["T"], seed)
            tr = M.shuffle_within(tr.with_columns(rot=c("rot").fill_null(0.0)), ["rot"], ["T"], seed)
        y, w = tr["y"].to_numpy(), tr["w"].to_numpy()
        base = F.design(tr, SPEC), F.design(te, SPEC)
        rt = tr["rot"].fill_null(0.0).to_numpy()[:, None], te["rot"].fill_null(0.0).to_numpy()[:, None]
        cols = {}
        for nm, (A, B) in {"shipped": base, "rot": (np.column_stack([base[0], rt[0]]), np.column_stack([base[1], rt[1]]))}.items():
            sc = F.Scaler(A)
            cols[f"f:{nm}"] = F.apply(F.wls(sc(A), y, w), sc(B))
        out.append(te.with_columns(**{k_: pl.Series(v) for k_, v in cols.items()}))
    return pl.concat(out, how="diagonal_relaxed")


def g(f, Ts):
    x = f.filter(c("T").is_in(list(Ts))).drop_nulls(["f:rot", "f:shipped"])
    return L.gain(x, "f:rot", "f:shipped", seed=250)


inp = L.Inputs()
rot = rotation(inp.seasons)
f = walk(inp, rot)
print("I250: QB next-season touch share, aging's shipped rung (plain+years+age) with and without the QB room's rotation")
res = {}
for lab, Ts in (("2016-2024", TEST), ("2010-2015", EARLY)):
    res[lab] = g(f, Ts)
    print(f"- {lab}: rotation added to the shipped rung {K.fmt(res[lab])}; rows {f.filter(c('T').is_in(Ts)).height}")
print("- by target season: " + ", ".join(f"{T} {100 * v:+.1f}%" for T, v in L.per_season(f, "f:rot", "f:shipped").items()))
best = {"2016-2024": -9, "2010-2015": -9}
for sd in range(1, 20):
    fc = walk(inp, rot, seed=sd)
    for lab, Ts in (("2016-2024", TEST), ("2010-2015", EARLY)):
        best[lab] = max(best[lab], g(fc, Ts)[0])
print("- copies' best (19), the rotation moved among QBs of the same target season: " + "; ".join(f"{k} {100 * v:+.2f}%" for k, v in best.items()))
