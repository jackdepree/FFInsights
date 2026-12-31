"""I1980 and I1981: does VOE's one rate for each position group favor some positions? POSITION_RATES.md."""

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parents[1] / "player-or-team"))
sys.argv = ["x", "links", "x"]
import ideas_rebuild as B  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402

c = pl.col
FINE = {"DE": "DE", "DT": "IDL", "NT": "IDL", "OLB": "OLB", "ILB": "ILB", "MLB": "ILB",
        "CB": "CB", "FS": "S", "SS": "S"}  # fmt: skip
p = B.P0
on = V.on_with_plays(p, D.load()["on_field"])
info = V.player_info(on)
pos = on.filter(c("side") == "defense").group_by("gsis_id", "season").agg(fine=c("position").mode().sort().first())
fine = info.join(pos, on=["gsis_id", "season"], how="left").with_columns(
    fine=c("fine").replace_strict(FINE, default=None).fill_null(c("group")))
info2 = fine.with_columns(group=c("fine"))
CR = {"run_d": (V.run_d_credit(p), "run"), "rush": (V.credit(p, D.RUSH_IDS, D.RUSH_W), "pass")}
ship, new, both = {}, {}, {}
for job, (cr, kind) in CR.items():
    a, b = (V.rate_xn(on, i, cr, kind, True) for i in (info, info2))
    ship[job], new[job] = (V.value(t, V.K[job], False).select("gsis_id", "season", "v") for t in (a, b))
    n = on.filter((c("side") == "defense") & (c("play_type") == kind)).group_by("gsis_id", "season").len("n")
    x = n.join(cr, on=["gsis_id", "season"], how="left").fill_null(0).join(fine, on=["gsis_id", "season"])
    print(f"\n{job}: credits per 100 {kind} snaps, by position and era")
    for f in ("DE", "IDL", "OLB", "ILB", "CB", "S"):
        q = [x.filter((c("fine") == f) & c("season").is_between(*e)) for e in ((2016, 2024), (2016, 2020), (2021, 2024))]
        print(f"  {f:4s}", *[f"{100 * t['cr'].sum() / t['n'].sum():6.2f}" for t in q], " snaps", q[0]["n"].sum())
    if job == "run_d":
        g = x.filter(c("fine").is_in(["DE", "IDL"])).group_by("gsis_id", "fine").agg(c("cr").sum(), c("n").sum())
        rng, r = np.random.default_rng(1), []
        e, i = (g.filter(c("fine") == f).select("cr", "n").to_numpy() for f in ("DE", "IDL"))
        for _ in range(2000):
            u, w = e[rng.integers(0, len(e), len(e))].sum(0), i[rng.integers(0, len(i), len(i))].sum(0)
            r.append(u[0] / u[1] / (w[0] / w[1]) - 1)
        print("  ends against interior, 90% by player:", np.round(100 * np.quantile(r, [0.05, 0.95]), 1))
    j = ship[job].join(new[job], on=["gsis_id", "season"], suffix="2").join(fine, on=["gsis_id", "season"]).join(n, on=["gsis_id", "season"]).filter(c("n") >= 150)
    print("  mean value x100, shipped and finer; correlation within DL and LB")
    print("   ", [(k[0], round(100 * t["v"].mean(), 3), round(100 * t["v2"].mean(), 3)) for k, t in j.group_by("fine") if k[0] in ("DE", "IDL", "OLB", "ILB")])
    for g_ in ("DL", "LB"):
        t = j.filter(c("group") == g_)
        nx = t.join(t.select("gsis_id", c("season") - 1, w="v", w2="v2"), on=["gsis_id", "season"])
        print(f"    {g_}: shipped against finer r {np.corrcoef(t['v'], t['v2'])[0, 1]:.2f}; repeats next season {np.corrcoef(nx['v'], nx['w'])[0, 1]:.2f} shipped, {np.corrcoef(nx['v2'], nx['w2'])[0, 1]:.2f} finer ({nx.height} pairs)")
tr = rct.team_rates(p)
s0 = rct.sums_of(on, ship)
g0 = rct.gain(tr, s0, "defense", L.SHIP_COLS["defense"])
print(f"\nVOE's defense score, shipped: {100 * g0.gain:+.2f} ({100 * g0.lo:+.2f} to {100 * g0.hi:+.2f})")
for lab, v in (("both finer", new), ("run defense finer", {**ship, "run_d": new["run_d"]}), ("pass rush finer", {**ship, "rush": new["rush"]})):
    g = rct.gain(tr, rct.sums_of(on, v), "defense", L.SHIP_COLS["defense"])
    d, lo, hi = rct.versus(g, g0)
    up = sum(g.by_season[k] > g0.by_season[k] for k in g.by_season)
    print(f"  {lab:18s} over shipped {100 * d:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f}); better in {up} of {len(g.by_season)} seasons")
