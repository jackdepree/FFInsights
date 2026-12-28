# ruff: noqa: E401, E402, E501, E702, E741
"""AFTER THE ANSWER: I1593 rechecked (REVIEW_SPLIT_AND_DATA.md). Needs `without_voe.py` from
`claude/war-voe-disagreements-12978f` (projects/war/disagree) on the path. About 80 seconds."""

import sys
import without_voe as Q, polars as pl, numpy as np
from pcf.experts.war import data as D, ratings as R, project as P, opponent as OPP

c = pl.col
Q.seal()
f = D.frames()
pl.Config.set_tbl_cols(30)
print(f.voe.schema)
v = f.voe.with_columns(c("season").cast(pl.Int32))
p = f.plays.with_columns(c("season").cast(pl.Int32))
print([x for x in p.columns if "id" in x or "pass" in x])


def cnt(col, job, flt):
    return (
        p.filter(flt & c(col).is_not_null())
        .group_by("season", gsis_id=c(col))
        .agg(now=pl.len())
        .with_columns(job=pl.lit(job))
    )


now = pl.concat(
    [
        cnt("passer_player_id", "qb", c("passer_player_id").is_not_null()),
        cnt("receiver_player_id", "receiver", c("passer_player_id").is_not_null()),
        cnt("rusher_player_id", "back", c("passer_player_id").is_null()),
    ]
)
x = v.join(now, on=["gsis_id", "season", "job"], how="left").with_columns(r=c("chances") / c("now"))
print(
    x.filter(c("now") >= 60)
    .group_by("job")
    .agg(pl.len(), lo=c("r").quantile(0.1), med=c("r").median(), hi=c("r").quantile(0.9))
)
print(
    x.filter((c("now") >= 60) & (c("season") >= 2018))
    .group_by("job")
    .agg(n=pl.len(), med=c("r").median())
)
fixed = x.with_columns(
    chances=pl.when(c("job").is_in(["qb", "receiver", "back"]))
    .then(c("now").fill_null(0).cast(v["chances"].dtype))
    .otherwise(c("chances"))
).select(v.columns)
orig = R.voe
U0 = Q.units_table()
R.voe = lambda fv, m, raw=False: orig(fixed, m, raw)
U1 = Q.units_table()
a = Q.forecast(U0, Q.COLS)
b = Q.forecast(U0, [z for z in Q.COLS if z != "Pv"])
d = Q.forecast(U1, Q.COLS)
S = {}
for nm, z in (("no VOE", b), ("VOE this-season counts", d)):
    for side in "od":
        k = (a["season"].is_in(Q.TEST) & (a["side"] == side)).to_numpy()
        print(nm, side, [round(100 * t, 3) for t in Q.losses(a, z["mean"].to_numpy(), side)])
        if side == "d":
            Q.TEST = [2020, 2022, 2023, 2024]
            print(
                "   without 2021",
                [round(100 * t, 3) for t in Q.losses(a, z["mean"].to_numpy(), side)],
            )
            Q.TEST = list(range(2020, 2025))
print(
    "no VOE against VOE with this-season counts, defense",
    [round(100 * t, 3) for t in Q.losses(d, b["mean"].to_numpy(), "d")],
)
# opponent step weights
for nm, z in (("v7", a), ("noVOE", b)):
    for s in (2020, 2021, 2022, 2023, 2024):
        q = z.filter((c("side") == "d") & (c("season") < s) & c("opp").is_not_null())
        X = np.column_stack([np.ones(q.height), q["own"], q["opp"], q["opp_qb"].fill_null(0)])
        print(nm, s, np.round(np.linalg.lstsq(X, q["uvg"].to_numpy(), rcond=None)[0][1:], 2))
