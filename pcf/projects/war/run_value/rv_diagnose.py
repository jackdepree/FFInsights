# ruff: noqa: E501
"""Added AFTER the I1239 and I1240 results, to explain them; decides nothing. Why the success
value's yardstick number swings: how much the sum repeats last season's rate, the weight each
season's forecast gave it, and the gain without 2019 (fit on 64 team-seasons)."""

import numpy as np
import polars as pl
import rv_lib as L
import rv_yardstick as Y

from pcf.core.seal import seal
from pcf.experts.voe import rct
from pcf.experts.war import data as D
from pcf.experts.war import gate as T
from pcf.experts.war import project as PR
from pcf.experts.war import ratings as R

c = pl.col


def main():
    import ideas_rebuild as I

    plays, _ = L.load()
    v = pl.read_parquet(L.out_dir() / "values_succ.parquet")
    v1 = I.values(I.tables(I.P1))["run_d"].with_columns(c("season").cast(pl.Int32))
    cols = {"succ_chosen": L.pick(v, "succ").select(gsis_id="pid", season="season", v="value"), "v1": v1}
    sums = Y.defense_sums(I.ON, cols)
    tr = Y.rates(plays, "succ_oe")
    d = rct.table(tr, sums, "defense")
    for k in cols:
        print(k, "correlation with last season's rate, by target season:", " ".join(f"{s}:{np.corrcoef(g[k], g['last'])[0, 1]:+.2f}" for (s,), g in d.group_by("season", maintain_order=True)))
        w = []
        for s in range(2019, 2025):
            a = d.filter(c("season") < s)
            X = np.column_stack([np.ones(a.height), a["last"], a[k]])
            b = np.linalg.lstsq(X, a["rate"].to_numpy(), rcond=None)[0]
            w.append(f"{s}: last {b[1]:+.2f}, sum {b[2]:+.2f}")
        print("  walk-forward weights:", "; ".join(w))
        g = rct.gain(tr, sums, "defense", [k], seasons=tuple(range(2020, 2025)))
        o = rct.gain(tr, sums, "defense", [k], seasons=rct.TEST, others=True)
        print(f"  gain 2020-2024 only {Y.fmt(g)} | weights fit on all other seasons, 2019-2024 {Y.fmt(o)}")

    print("\nvalue against V1, same rows (points of last season's error)")
    for lab, kw in (("2020-2024", {"seasons": tuple(range(2020, 2025))}), ("2019-2024, weights on all other seasons", {"others": True})):
        a, b = (rct.gain(tr, sums, "defense", [k], **kw) for k in ("succ_chosen", "v1"))
        print(f"  {lab}: {Y.vs(a, b)}")
    second_outcome_v1(plays, v1)


def second_outcome_v1(plays, v1):
    """The same partial r in the gate for V1's lineup sum, to see whether the run value's +0.048 on next-game run success is its own."""
    f = D.frames()
    on = R.on_field(f)
    g = R.centre(R.gate_raw(f.plays, on, R.meta(on), D.SEASONS), "rate").select(*R.KEYS, g="rate")
    units = PR.unit_games(f.plays)
    wt = PR.weigh(PR.lineup(f, units), PR.played_from_snaps(f), units)
    x = PR.add(units, PR.project(wt, R.voe(f.voe, R.meta(on)), "v", "Pv"))
    x = PR.add(x, PR.project(wt, g, "g", "Pg"))
    x = PR.add(x, PR.project(wt, v1.select(pid="gsis_id", season="season", side=pl.lit("d"), value="v"), "value", "Pv1"))
    pm = L.pick(pl.read_parquet(L.out_dir() / "values_succ.parquet"), "succ").select("pid", "season", "side", "value")
    x = PR.add(x, PR.project(wt, pm, "value", "Pr"))
    ru = PR.unit_games(plays.with_columns(epa=c("succ_oe"))).filter(c("side") == "d").select("team", "game_id", "side", ry="uvg", uv0r="uv0", stdr="std")
    y = x.filter(c("season").is_between(2017, 2024) & (c("side") == "d") & c("uv0").is_not_null()).join(ru, on=["team", "game_id", "side"]).drop_nulls(["uv0r", "stdr"])
    base = ["uv0r", "stdr", "Pv", "Pg"]
    for lab, b, add in (("V1", base, "Pv1"), ("run value", base, "Pr"), ("run value beside V1", [*base, "Pv1"], "Pr")):
        t = T.partial(y, b, add, y="ry", side=False)
        print(f"  next-game run success, partial r of {lab}: {t[0]:+.3f} ({t[1]:+.3f} to {t[2]:+.3f})")


if __name__ == "__main__":
    seal()
    main()
