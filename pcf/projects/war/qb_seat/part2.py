# ruff: noqa: E501
"""QB_SEAT_RULES.md part 2: WAR on voe/job_values 3 against today's (version 1).

    python -u projects/war/qb_seat/part2.py <v1 build folder> <v3 build folder> <out folder>
"""

import sys
from pathlib import Path

import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.experts.war import gate as T
from pcf.experts.war import run as W

c = pl.col
SHIP = ["uv0", "std", "Pv", "Pg", "P820", "Pgu"]
WALK, TEST = range(2018, 2025), range(2020, 2025)
old, new, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
K = ["game_id", "team", "side"]

for job, v in (("voe", None),):
    a, b = (Gateway().view(END_OF_TIME, "retrospective", {"voe/job_values": n}).output("voe/job_values").filter(c("season") <= 2024) for n in (1, 3))
    j = a.join(b, on=["gsis_id", "season", "job"], suffix="_3")
    print(f"job_values 1 -> 3: rows {a.height:,} and {b.height:,}, matched {j.height:,}")
    print("  changed points by job: " + ", ".join(f"{r['job']} {r['n']:,}/{r['of']:,} (r {r['r']:.2f})" for r in j.group_by("job").agg(n=((c("points") - c("points_3")).abs() > 1e-9).sum(), of=pl.len(), r=pl.corr("points", "points_3")).sort("job").iter_rows(named=True)))

u1, u3 = (pl.read_parquet(p / "units_full.parquet").sort(K) for p in (old, new))
assert u1.select(K).equals(u3.select(K))
u = u1.with_columns(Pv3=u3["Pv"], wk=c("season").cast(pl.String) + "_" + c("week").cast(pl.String))
for col in ("Pg", "P820", "Pgu", "uvg", "uv0", "std"):
    assert float((u1[col] - u3[col]).abs().max()) < 1e-12, col


def pct(g):
    return f"{100 * g[0]:+.3f}% (90% {100 * g[1]:+.3f} to {100 * g[2]:+.3f})"


def gain(a, b, m, cluster="team", y="uvg"):
    return T.error_gain(a.filter(m), b.filter(m), y=y, cluster=cluster)


test = c("season").is_in(list(TEST))
ALL3 = [x if x != "Pv" else "Pv3" for x in SHIP]
for name, one, three in (("shipped forecast", SHIP, ALL3), ("VOE's projection beside the unit's own rate", ["uv0", "std", "Pv"], ["uv0", "std", "Pv3"])):
    a, b = T.walk_forward(u, one, WALK), T.walk_forward(u, three, WALK)
    print(f"\n{name}: squared error version 3 removes from version 1's, 2020-2024")
    for lab, m in (("both sides", test), ("offense", test & (c("side") == "o")), ("defense", test & (c("side") == "d"))):
        print(f"  {lab}: teams {pct(gain(a, b, m))}; weeks {pct(gain(a, b, m, 'wk'))}")
    print("  by season, both sides: " + " ".join(f"{s} {100 * gain(a, b, c('season') == s)[0]:+.3f}" for s in WALK))
    base = T.walk_forward(u, ["uv0", "std"], WALK)
    print(f"  against the unit's own rate alone, 2018-2024: version 1 {pct(gain(base, a, c('season') >= 2018))}; version 3 {pct(gain(base, b, c('season') >= 2018))}")
a, b = T.walk_forward(u, SHIP, WALK), T.walk_forward(u, ALL3, WALK)
move = (b["pred"] - a["pred"]).fill_null(0)
p = u.with_columns(y2=c("uvg") + 0.1 * u["uvg"].std() * (move - move.mean()) / move.std())
print(f"planted 0.1 sd of (new - old forecast): version 3 {pct(gain(T.walk_forward(p, SHIP, WALK, y='y2'), T.walk_forward(p, ALL3, WALK, y='y2'), test, y='y2'))}")
for name, cols, x in (("version 1", SHIP, u), ("version 3", ALL3, u)):
    r = W.ranges(x, cols).filter(test)
    print(f"  coverage {name}: q10-q90 holds {float(((r['uvg'] >= r['q10']) & (r['uvg'] <= r['q90'])).mean()):.1%}")

# next season: WAR's rates and ranges, which don't read VOE
r1, r3 = (pl.read_parquet(p / "ratings.parquet").sort("pid", "season", "side") for p in (old, new))
diff = {k: float((r1[k] - r3[k]).abs().max()) for k in ("rate", "mean", "q10", "q90", "forward_points", "season_points")}
print(f"\nratings and next-season ranges, largest change: {max(diff.values()):.1e} over {len(diff)} columns")
b1, b3 = (pl.read_parquet(p / "board.parquet") for p in (old, new))
j = b1.join(b3, on=["pid", "side"], suffix="_3")
print(f"2024 board: {b1.height} and {b3.height} players, matched {j.height}; largest change war_forward {float((j['war_forward'] - j['war_forward_3']).abs().max()):.1e}, war_season {float((j['war_season'] - j['war_season_3']).abs().max()):.1e}")
j = j.with_columns(r1=c("voe_war").rank("ordinal", descending=True).over("grp"), r3=c("voe_war_3").rank("ordinal", descending=True).over("grp"))
g = j.group_by("grp").agg(
    n=pl.len(), fwd=pl.corr("war_forward", "war_forward_3", method="spearman"), voe=pl.corr("voe_war", "voe_war_3", method="spearman"),
    top10=((c("r1") <= 10) & (c("r3") <= 10)).sum(), total1=c("voe_war").sum(), total3=c("voe_war_3").sum(),
    sd1=c("voe_war").std(), sd3=c("voe_war_3").std(), flag1=c("flag").sum(), flag3=c("flag_3").sum(),
).sort("grp")  # fmt: skip
print("by position: players, rank agreement war_forward, voe_war, old voe top 10 still top 10, voe_war total old -> new, sd, disagreement flags")
for r in g.iter_rows(named=True):
    big = abs(r["total3"] - r["total1"]) > 1 or abs(r["total3"] - r["total1"]) > 0.2 * abs(r["total1"])
    print(f"  {r['grp']}: {r['n']}, {r['fwd']:.3f}, {r['voe']:.3f}, {r['top10']}, {r['total1']:+.1f} -> {r['total3']:+.1f}{' MOVED' if big else ''}, {r['sd1']:.3f} -> {r['sd3']:.3f}, {int(r['flag1'])} -> {int(r['flag3'])}")
m = j.with_columns(up=c("r1").cast(pl.Int32) - c("r3").cast(pl.Int32))
cols = ["name", "grp", "r1", "r3", "voe_war", "voe_war_3", "war_forward"]
for name, desc in (("risers", True), ("fallers", False)):
    top = m.sort("up", "pid", descending=[desc, False]).head(10).select(cols)
    print(f"ten biggest {name} by voe_war rank within position:")
    for r in top.iter_rows(named=True):
        print(f"  {r['name']} ({r['grp']}) {r['r1']} -> {r['r3']}; {r['voe_war']:+.2f} -> {r['voe_war_3']:+.2f} wins; WAR's own {r['war_forward']:+.2f}")
m.select("pid", "name", "grp", "war_forward", "voe_war", "voe_war_3", "r1", "r3").sort("grp", "r3").write_csv(out / "board_voe1_voe3.csv", float_precision=3)

# Added after the result: the planted check above was badly designed (the planted signal is
# a difference of two columns and each fit holds only one). This one plants what only Pv3 carries.
import numpy as np  # noqa: E402

X = T._design(u, SHIP, True)
own = u["Pv3"].to_numpy() - X @ np.linalg.lstsq(X, u["Pv3"].to_numpy(), rcond=None)[0]
p = u.with_columns(y2=c("uvg") + 0.1 * u["uvg"].std() * pl.Series((own - own.mean()) / own.std()))
print(f"(after) planted 0.1 sd of what only version 3's Pv carries: version 3 {pct(gain(T.walk_forward(p, SHIP, WALK, y='y2'), T.walk_forward(p, ALL3, WALK, y='y2'), test, y='y2'))}")
