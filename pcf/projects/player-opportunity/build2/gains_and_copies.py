# ruff: noqa: E501
"""Gains per season (W13) for every rung and idea scored on the cached walks, and N1's copies (G9) and range scores (no noise).
Run from pcf/:  python -W ignore projects/player-opportunity/build2/gains_and_copies.py > projects/player-opportunity/build2/gains_and_copies.txt"""
import importlib.util, pathlib
import polars as pl
from pcf.composites.player_opportunity import build as B, frame as F, model as M, ros as R, season as S

c = pl.col
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
ns = {}
src = pathlib.Path(__file__).with_name("nextseason.py").read_text(encoding="utf-8").replace("\nmain()\n", "\n")
exec(compile(src, "nextseason", "exec"), ns)
d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
x = pl.read_parquet(F.cache_dir() / "next_frame.parquet")
rows = []
rr = c("season").is_between(2019, 2024) & c("ros_ok")
P = {k: pl.read_parquet(F.cache_dir() / f"ros_{k}.parquet") for k in ("r0", "r1", "r2", "r3")}
for a, b, lab in (("r1", "r0", "ROS R1 vs R0"), ("r2", "r1", "ROS R2 vs R1"), ("r3", "r2", "ROS R3 (I149, MinT) vs R2")):
    for col, truth in (("targets_pred", "ros_targets"), ("carries_pred", "ros_carries"), ("opps_pred", "ros_opps")):
        g, lo, hi, per = R.gain_table(P[a], P[b], d, rr, col, truth, 0)
        for s, v in per.items():
            rows.append({"horizon": "rest of season", "comparison": lab, "target": truth, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g, "lo_pct": 100 * lo, "hi_pct": 100 * hi})
N = {k: pl.read_parquet(F.cache_dir() / f"next_{k}.parquet") for k in ("n0", "n1", "n1b", "n2", "n2b", "n3lvl", "n3")}
nr = c("season").is_between(2019, 2024)
for a, b, lab in (("n1", "n0", "next season N1 vs N0"), ("n2", "n1", "N2 vs N1"), ("n2b", "n1", "N2b (N1 + the composition) vs N1"), ("n1b", "n1", "I203 aging's shares vs N1"), ("n3lvl", "n1", "role levels vs N1"), ("n3", "n3lvl", "I152 role drift vs levels")):
    g, lo, hi, per = S.gain(N[a], N[b], "y_opps", nr)
    for s, v in per.items():
        rows.append({"horizon": "next season", "comparison": lab, "target": "y_opps", "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g, "lo_pct": 100 * lo, "hi_pct": 100 * hi})
pl.DataFrame(rows).write_csv(pathlib.Path(__file__).with_name("gains_by_season.csv"))
print(f"gains by season: {len(rows)} rows")
# N1's copies: his last two seasons' counts moved among players of the same season and position
best = -9
for sd in range(1, 20):
    cp = ns["run"](x, d, "n1", shuffle=["o1_targets", "o1_carries", "o2_targets", "o2_carries", "gp1"], seed=sd)
    best = max(best, S.gain(cp, N["n0"], "y_opps", nr)[0])
g = S.gain(N["n1"], N["n0"], "y_opps", nr)
print(f"N1 against N0: {pct(g[0])} ({pct(g[1])} to {pct(g[2])}); copies' best (19) against N0: {pct(best)}")
# no noise: range score of N1 against N0's ranges (N0 forecasts scaled the same way)
for k in ("n0", "n1"):
    rg = S.range_walk(N[k], "y_opps", list(range(2019, 2025)))
    rs = float(M.pinball(rg.select("q10", "q50", "q90").to_numpy(), rg["y_opps"].to_numpy()).mean())
    print(f"  {k}: range score {rs:.4f}; coverage " + ", ".join(f"{p} {100 * float(((rg.filter(c('pos') == p)['y_opps'] >= rg.filter(c('pos') == p)['q10']) & (rg.filter(c('pos') == p)['y_opps'] <= rg.filter(c('pos') == p)['q90'])).mean()):.1f}%" for p in ("RB", "WR", "TE")))
