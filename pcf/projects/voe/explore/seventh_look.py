# ruff: noqa: E501
"""voe, sixth look continued (2026-12-03): H178 (smoothed EPA, the CEO's, 40%) and I446 (a built outcome).
The harness is sixth_look.py's reference arm (ridge plus-minus with half of last season's value as the
prior); only the outcome the values are fit on changes. The roster-change test's target stays the team's
raw EPA over expected. Pass rules committed before the run (EXPLORATION.md; f1951b7). Discovery only.
Run from pcf/:  python projects/voe/explore/seventh_look.py > projects/voe/explore/seventh_look.txt 2> projects/voe/explore/seventh_look.log
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

sys.path.insert(0, str(Path(__file__).parent))
import first_look as fl  # noqa: E402
import sixth_look as sx  # noqa: E402

c = pl.col
PASS_P = ["sack", "qb_hit", "interception", "complete_pass", "air_yards", "yards_after_catch", "first_down"]
RUN_P = ["yards_gained", "first_down"]


def by_other_seasons(p, X, y, model):
    out = np.zeros(p.height)
    s = p["season"].to_numpy()
    for t in np.unique(s):
        tr, te = s != t, s == t
        out[te] = model().fit(X[tr], y[tr]).predict(X[te])
    return out


def outcomes(p: pl.DataFrame) -> pl.DataFrame:
    extra = fl.part("play", "pbp", range(2010, 2025), ["game_id", "play_id", "cp", *sorted(set(PASS_P + RUN_P))]).with_columns(c("play_id").cast(pl.Int64))
    p = p.join(extra, on=["game_id", "play_id"], how="left").with_columns(*[c(x).cast(pl.Float64).fill_null(0.0) for x in sorted(set(PASS_P + RUN_P))], c("cp").cast(pl.Float64))
    p = p.with_columns(cpoe_=pl.when(c("pass") == 1).then(c("complete_pass") - c("cp").fill_null(c("complete_pass"))).otherwise(0.0),
                       air_c=c("air_yards") * c("complete_pass"), run_cap=pl.when(c("pass") == 0).then(c("yards_gained").clip(-10, 10)).otherwise(0.0))
    sm = np.zeros(p.height)
    bu = np.zeros(p.height)
    for flag, parts in [(1.0, PASS_P), (0.0, RUN_P)]:
        m = (p["pass"] == flag).to_numpy()
        q = p.filter(c("pass") == flag)
        hgb = lambda: HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31, min_samples_leaf=200, random_state=0)  # noqa: E731
        sm[m] = by_other_seasons(q, q.select(*parts, *fl.SIT).to_numpy(), q["epa"].to_numpy(), hgb)
        bparts = ["sack", "qb_hit", "interception", "cpoe_", "air_c"] if flag else ["run_cap"]
        bu[m] = by_other_seasons(q, q.select(bparts).to_numpy(), q["epa"].to_numpy(), LinearRegression)
    return p.with_columns(smoothed=pl.Series(sm), built=pl.Series(bu))


def resid_for(p: pl.DataFrame, col: str) -> pl.DataFrame:
    out = []
    for s in fl.SEASONS:
        tr = p.filter(c("season") != s)  # plays() keeps 2016-2024 only, so the situation model is fit on the other seasons
        m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31, min_samples_leaf=200, random_state=0)
        m.fit(tr.select(fl.SIT).to_numpy(), tr[col].to_numpy())
        te = p.filter(c("season") == s)
        out.append(te.with_columns(resid=c(col) - pl.Series(m.predict(te.select(fl.SIT).to_numpy()))))
    return pl.concat(out)


def team_halves(p: pl.DataFrame, label: str) -> None:
    h = p.with_columns(h=pl.when(c("week") % 2 == 1).then(pl.lit("odd")).otherwise(pl.lit("even")))
    for side, tcol, sgn in (("offense", "posteam", 1), ("defense", "defteam", -1)):
        t = h.group_by(team=c(tcol), season=c("season"), h=c("h")).agg(v=sgn * c("resid").mean()).pivot(on="h", index=["team", "season"], values="v")
        print(f"    {label}, {side}: a team's season rate, odd weeks against even {fl.rr(t['odd'], t['even'])}")


def main() -> None:
    raw = fl.plays()
    tr = fl.team_rates(raw.filter(c("season").is_in(fl.SEASONS)))  # the target: raw EPA over expected
    full = outcomes(raw)
    fl.log("outcomes built")
    for col in ["smoothed", "built"]:
        r_ = np.corrcoef(full["epa"], full[col])[0, 1]
        print(f"  {col}: correlation with the play's EPA {r_:.2f}; sd {full[col].std():.3f} against EPA's {full['epa'].std():.3f}")
    print("\n== TEAM REPEATS (a team's season rate on each outcome, 2016-2024) ==")
    res = {}
    for label, col in [("raw EPA (reference)", None), ("H178 smoothed EPA", "smoothed"), ("I446 built outcome", "built")]:
        p = raw if col is None else resid_for(full.drop("resid"), col)
        team_halves(p.filter(c("season").is_in(fl.SEASONS)), label)
        on = fl.on_field(p)
        info = fl.player_info(on)
        v = sx.arm(on, info, pooled=False, group_prior=False)
        print(f"  == {label}: the roster-change test (target: raw EPA over expected) ==")
        g = fl.travel(tr, fl.roster_sum(on, v, "pm"), label)
        res[label] = (g["offense"] + g["defense"]) / 2
        print(f"    mean of the two sides {100 * res[label]:+.2f}%; values season to season (300+ plays both) {sx.repeat(v)}")
    ref = res["raw EPA (reference)"]
    for k in res:
        if k != "raw EPA (reference)":
            print(f"  {k}: {100 * (res[k] - ref):+.2f} points over raw EPA (pass needs +1 and no side's interval wholly below zero)")


if __name__ == "__main__":
    main()
