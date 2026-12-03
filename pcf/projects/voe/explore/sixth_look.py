# ruff: noqa: E501
"""voe, sixth look (2026-12-03): I445, EPA with priors and pooled seasons (the reopening's cheapest outcome).
Harness: the first look's (EPA over the situation's expectation, ridge plus-minus at alpha 10000, the
roster-change test 2019-2024). Pass rule committed before the run (EXPLORATION.md, "Sixth look"; ae3b09b).
Discovery only; the 2025 vault not read.
Run from pcf/:  python projects/voe/explore/sixth_look.py > projects/voe/explore/sixth_look.txt 2> projects/voe/explore/sixth_look.log
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import polars as pl
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr

sys.path.insert(0, str(Path(__file__).parent))
import first_look as fl  # noqa: E402

c = pl.col
ALPHA = 10000.0
DECAY = {0: 1.0, 1: 0.5, 2: 0.25}


def fit(rows: pl.DataFrame, prior: dict) -> dict:
    """Weighted ridge plus-minus toward a prior. rows: game_id, play_id, gsis_id, side, resid, w."""
    keys = rows.select("game_id", "play_id", "resid", "w").unique(["game_id", "play_id"]).with_row_index("r")
    r = rows.join(keys.select("game_id", "play_id", "r"), on=["game_id", "play_id"])
    ids = r["gsis_id"].unique().sort().to_list()
    col = {g: i for i, g in enumerate(ids)}
    sw = np.sqrt(keys["w"].to_numpy())
    ri = r["r"].to_numpy()
    sign = np.where(r["side"].to_numpy() == "offense", 1.0, -1.0) * sw[ri]
    X = sp.csr_matrix((sign, (ri, np.array([col[g] for g in r["gsis_id"].to_list()]))), shape=(keys.height, len(ids)))
    y = keys["resid"].to_numpy()
    y = (y - np.average(y, weights=keys["w"].to_numpy())) * sw
    b0 = np.array([prior.get(g, 0.0) for g in ids])
    b = lsqr(X, y - X @ b0, damp=math.sqrt(ALPHA), atol=1e-8, btol=1e-8, iter_lim=3000)[0] + b0
    return dict(zip(ids, b, strict=True))


def arm(on: pl.DataFrame, info: pl.DataFrame, pooled: bool, group_prior: bool) -> pl.DataFrame:
    base = on.select("game_id", "play_id", "gsis_id", "side", "resid", "season")
    out, prev = [], None
    for s in sorted(on["season"].unique().to_list()):
        back = DECAY if pooled else {0: 1.0}
        rows = base.filter(c("season").is_in([s - k for k in back])).with_columns(
            w=(s - c("season")).replace_strict(back, return_dtype=pl.Float64))
        prior = {}
        if prev:
            prior = {k: 0.5 * v for k, v in prev.items()}
            if group_prior:
                pv = info.filter(c("season") == s - 1).with_columns(v=c("gsis_id").replace_strict(prev, default=None)).drop_nulls("v")
                gm = dict(pv.group_by("group").agg(m=(c("v") * c("n")).sum() / c("n").sum()).iter_rows())
                cur = info.filter(c("season") == s)
                for g, grp in cur.select("gsis_id", "group").iter_rows():
                    if g not in prior:
                        prior[g] = 0.5 * gm.get(grp, 0.0)
        v = fit(rows, prior)
        prev = v
        n = on.filter(c("season") == s).group_by("gsis_id").len().rename({"len": "n"})
        out.append(pl.DataFrame({"gsis_id": list(v), "pm": list(v.values())}).with_columns(season=pl.lit(s)).join(n, on="gsis_id"))
        fl.log("arm", pooled, group_prior, s)
    return pl.concat(out)


def repeat(v: pl.DataFrame) -> str:
    j = v.join(v.with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="_n").filter((c("n") >= 300) & (c("n_n") >= 300))
    return fl.rr(j["pm"], j["pm_n"])


def main() -> None:
    p = fl.plays()
    on = fl.on_field(p)
    info = fl.player_info(on)
    tr = fl.team_rates(p.filter(c("season").is_in(fl.SEASONS)))
    print("== I445: EPA WITH PRIORS AND POOLED SEASONS (the roster-change test, 2019-2024) ==")
    res = {}
    for name, pooled, gp in [("reference: last season's prior", False, False), ("group prior", False, True), ("pooled three seasons", True, False), ("both", True, True)]:
        v = arm(on, info, pooled, gp)
        g = fl.travel(tr, fl.roster_sum(on, v, "pm"), name)
        res[name] = (g["offense"] + g["defense"]) / 2
        print(f"    {name}: mean of the two sides {100 * res[name]:+.2f}%; values season to season (300+ plays both; priors inflate this) {repeat(v)}")
    ref = res["reference: last season's prior"]
    best = max((k for k in res if not k.startswith("reference")), key=res.get)
    print(f"\n  best arm: {best}, {100 * (res[best] - ref):+.2f} points over the reference (pass needs +2 and no side's interval wholly below zero)")


if __name__ == "__main__":
    main()
