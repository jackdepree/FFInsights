# ruff: noqa: E501
"""I1240 and the runs-only VOE value in WAR's weekly gate (METHOD.md). Run from pcf/:
python projects/war/run_value/rv_gate.py"""

import sys
from pathlib import Path

import polars as pl
import rv_lib as L

from pcf.core.seal import seal
from pcf.experts.war import data as D
from pcf.experts.war import gate as T
from pcf.experts.war import project as PR
from pcf.experts.war import ratings as R

c = pl.col
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "player-or-team"))
BASE = ["uv0", "std", "Pv", "Pg"]
WALK = tuple(range(2018, 2025))


def pct(e):
    return "%+.3f%% (%+.3f to %+.3f)" % tuple(100 * q for q in e)


def pr(t):
    return "%+.3f (%+.3f to %+.3f)" % tuple(t)


def gain(x, cols, add, y="uvg", side=True):
    a = T.walk_forward(x, cols, WALK, y=y, side=side)
    b = T.walk_forward(x, [*cols, *add], WALK, y=y, side=side)
    return T.error_gain(a, b, y=y)


def by_season(x, cols, add, y="uvg", side=True):
    a = T.walk_forward(x, cols, WALK, y=y, side=side)
    b = T.walk_forward(x, [*cols, *add], WALK, y=y, side=side)
    d = a.select("season", y, pa="pred").with_columns(pb=b["pred"]).drop_nulls(["pa", "pb"])
    g = d.group_by("season").agg(g=1 - ((c(y) - c("pb")) ** 2).sum() / ((c(y) - c("pa")) ** 2).sum()).sort("season")
    return " ".join(f"{s}:{100 * v:+.2f}" for s, v in g.iter_rows())


def main():
    import ideas_rebuild as I

    f = D.frames()
    on = R.on_field(f)
    m = R.meta(on)
    g = R.centre(R.gate_raw(f.plays, on, m, D.SEASONS), "rate").select(*R.KEYS, g="rate")
    units = PR.unit_games(f.plays)
    wt = PR.weigh(PR.lineup(f, units), PR.played_from_snaps(f), units)

    values = {y: pl.read_parquet(L.out_dir() / f"values_{y}.parquet") for y in ("succ", "epa")}
    run_cols = {}
    for y, v in values.items():
        for reader in ("chosen", "one", "three"):
            name = f"Pr_{y}_{reader}"
            run_cols[name] = PR.project(wt, L.pick(v, y, reader).select("pid", "season", "side", "value"), "value", name)

    # the VOE run-defense fix, in points (V1 x the published points per unit)
    s = f.voe.schema["season"]
    ppu = I.PUB.filter((c("job") == "run_d") & (c("value").abs() > 1e-6)).group_by("season").agg(k=(c("points") / c("value")).median()).with_columns(c("season").cast(s))
    new = I.values(I.tables(I.P1))["run_d"].with_columns(c("season").cast(s)).join(ppu, on="season").select("gsis_id", "season", np_=c("v") * c("k"))
    mine = f.voe.filter(c("job") == "run_d").join(new, on=["gsis_id", "season"], how="left").with_columns(points=c("np_").fill_null(0.0))
    print("VOE run_d rows without a rebuilt value", mine["np_"].null_count(), "of", mine.height)
    fixed = pl.concat([f.voe.filter(c("job") != "run_d"), mine.select(f.voe.columns)])

    def table(voe):
        x = PR.add(units, PR.project(wt, R.voe(voe, m), "v", "Pv"))
        x = PR.add(x, PR.project(wt, g, "g", "Pg"))
        for p in run_cols.values():
            x = PR.add(x, p)
        return x.filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null()).sort("season", "week", "team", "side")

    x, xf = table(f.voe), table(fixed)
    print(f"unit-games {x.height:,} (defense {x.filter(c('side') == 'd').height:,})")
    print("reproduced: gate WAR beyond VOE", pr(T.partial(x, ["uv0", "std", "Pv"], "Pg")))

    d = x.filter(c("side") == "d")
    print("\n=== I1240: a run value beside gate WAR (squared error removed, 2018-2024 walk-forward)")
    for name in run_cols:
        print(f"  {name:16s} both sides {pct(gain(x, BASE, [name]))} | defense only {pct(gain(d, BASE, [name], side=False))} | partial r {pr(T.partial(x, BASE, name))}, defense {pr(T.partial(d, BASE, name, side=False))}")
    print("  success chosen by season, both sides:", by_season(x, BASE, ["Pr_succ_chosen"]))

    print("\n=== second outcome: the defense's run success over expected in the game")
    plays, _ = L.load()
    ru = PR.unit_games(plays.with_columns(epa=c("succ_oe"))).filter(c("side") == "d")
    ru = ru.select("team", "game_id", "side", ry="uvg", uv0r="uv0", stdr="std")
    y = d.join(ru, on=["team", "game_id", "side"]).drop_nulls(["uv0r", "stdr"])
    print(f"  defense games joined {y.height:,} of {d.height:,}")
    base2 = ["uv0r", "stdr", "Pv", "Pg"]
    for name in run_cols:
        print(f"  {name:16s} squared error removed {pct(gain(y, base2, [name], y='ry', side=False))} | partial r {pr(T.partial(y, base2, name, y='ry', side=False))}")
    print("  success chosen by season:", by_season(y, base2, ["Pr_succ_chosen"], y="ry", side=False))

    print("\n=== planted (0.1 sd of the target per sd of the success value)")
    px = T.planted(x, "Pr_succ_chosen", 0.1)
    print("  gate, both sides:", pct(gain(px, BASE, ["Pr_succ_chosen"])), "partial r", pr(T.partial(px, BASE, "Pr_succ_chosen")))
    py = T.planted(y, "Pr_succ_chosen", 0.1, y="ry")
    print("  run success:", pct(gain(py, base2, ["Pr_succ_chosen"], y="ry", side=False)), "partial r", pr(T.partial(py, base2, "Pr_succ_chosen", y="ry", side=False)))

    print("\n=== the runs-only VOE value in the gate")
    print("  gate WAR beyond the fixed VOE", pr(T.partial(xf, ["uv0", "std", "Pv"], "Pg")), "| fixed VOE itself", pr(T.partial(xf, ["uv0", "std"], "Pv")), "| published VOE itself", pr(T.partial(x, ["uv0", "std"], "Pv")))
    e = T.error_gain(T.walk_forward(x, BASE, WALK), T.walk_forward(xf, BASE, WALK))
    print("  squared error removed by the fix:", pct(e))
    print("  success value beside the fixed VOE:", pct(gain(xf, BASE, ["Pr_succ_chosen"])), "partial r", pr(T.partial(xf, BASE, "Pr_succ_chosen")))


if __name__ == "__main__":
    seal()
    main()
