# ruff: noqa: E501
"""All together (QB_SEAT_RULES.md), and the candidate versions saved. Moves no pin.

    python -u projects/war/qb_seat/together.py <v1 build> <v3 build> <scratch with seats and qb_next>
"""

import sys
import uuid
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.core.contract import check_output
from pcf.experts.war import gate as T
from pcf.experts.war import run as W
from pcf.experts.war import seat as S

c = pl.col
SHIP = ["uv0", "std", "Pv", "Pg", "P820", "Pgu"]
WALK, TEST = range(2018, 2025), range(2020, 2025)
K = ["game_id", "team", "side"]
old, new, scratch = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
HERE = Path(__file__).parent
war = get_config().zone("outputs") / "war"
today = war / "a8774897749247efa568f2b4e8a69108"

seat = pl.read_parquet(scratch / "seats.parquet")
u = {v: S.add(pl.read_parquet(p / "units_full.parquet").sort(K), seat) for v, p in ((1, old), (3, new))}
variants = {"seat": (1, [*SHIP, "qb"]), "voe3": (3, SHIP), "both": (3, [*SHIP, "qb"])}
base = T.walk_forward(u[1], SHIP, WALK)
test = c("season").is_in(list(TEST))
print("squared error removed from today's forecast, 2020-2024, season-weeks resampled")
wk = c("season").cast(pl.String) + "_" + c("week").cast(pl.String)
for name, (v, cols) in variants.items():
    got = T.walk_forward(u[v], cols, WALK)
    line = []
    for lab, m in (("offense", c("side") == "o"), ("defense", c("side") == "d"), ("both", c("side").is_in(["o", "d"]))):
        a, b = base.with_columns(wk=wk).filter(test & m), got.with_columns(wk=wk).filter(test & m)
        g = T.error_gain(a, b, cluster="wk")
        line.append(f"{lab} {100 * g[0]:+.3f}% (90% {100 * g[1]:+.3f} to {100 * g[2]:+.3f})")
    per = " ".join(f"{s} {100 * T.error_gain(base.filter(c('season') == s), got.filter(c('season') == s), nb=2)[0]:+.2f}" for s in TEST)
    print(f"  {name}: " + "; ".join(line) + f"; both sides by season {per}")

# the candidate versions, in the shipped columns' schema
saved = pl.read_parquet(today / "units.parquet")
hist = pl.read_parquet(today / "history.parquet")
for version, (name, (v, cols)) in enumerate(variants.items(), start=2):
    rid = uuid.uuid4().hex
    fc = W.ranges(u[v], cols).select(*K, "Pv", *(["qb"] if "qb" in cols else []), "mean", "q10", "q50", "q90")
    out = saved.drop("Pv", "mean", "q10", "q50", "q90").join(fc, on=K, how="left", maintain_order="left")
    out = out.with_columns(model=pl.lit("war:" + "+".join(x for x in cols if x not in ("uv0", "std"))), model_version=pl.lit(str(version)), run_id=pl.lit(rid))
    h = hist.with_columns(model_version=pl.lit(str(version)), run_id=pl.lit(rid))
    if v == 3:
        r = pl.read_parquet(new / "ratings.parquet").select(gsis_id="pid", season="season", side="side", vp="voe_points")
        h = h.join(r, on=["gsis_id", "season", "side"], how="left", maintain_order="left").with_columns(voe_points="vp").drop("vp")
    assert out.height == saved.height and out["mean"].null_count() == 0
    check_output(h, ["gsis_id", "season", "side"])
    check_output(out, K)
    folder = war / rid
    folder.mkdir(parents=True)
    out.write_parquet(folder / "units.parquet")
    h.write_parquet(folder / "history.parquet")
    board = pl.read_parquet((old if v == 1 else new) / "board.parquet")
    board.write_parquet(folder / "board.parquet")
    pl.read_parquet(today / "multipliers.parquet").write_parquet(folder / "multipliers.parquet")
    print(f"saved war candidate version {version} ({name}): {rid}")

# the combined 2024 board: version 3's VOE column, qb-talent's next-season quarterback number
board = pl.read_parquet(new / "board.parquet")
q = pl.read_parquet(scratch / "qb_next.parquet").rename({"mean": "qm", "q10": "ql", "q90": "qh"})
b = board.join(q, on="pid", how="left", maintain_order="left")
qbm = (c("grp") == "QB") & c("qm").is_not_null()
b = b.with_columns(
    next_rate_war=c("next_rate"),
    next_rate=pl.when(qbm).then("qm").otherwise("next_rate"),
    next_q10=pl.when(qbm).then("ql").otherwise("next_q10"),
    next_q90=pl.when(qbm).then("qh").otherwise("next_q90"),
)
cols = ["name", "grp", "team", "n", "war_forward", "war_season", "voe_war", "grade", "next_rate", "next_q10", "next_q90", "next_rate_war", "disagree", "flag"]
b.select(cols).sort("war_forward", descending=True).write_csv(HERE / "board_2024_candidate.csv", float_precision=3)
x = b.filter(c("grp") == "QB")
print(f"2024 quarterbacks on the board: {x.height}, with qb-talent's number {x.filter(c('qm').is_not_null()).height}; rank agreement of next_rate with WAR's own {x.select(pl.corr('next_rate', 'next_rate_war', method='spearman')).item():.3f}")
x = x.with_columns(r1=c("next_rate_war").rank("ordinal", descending=True), r2=c("next_rate").rank("ordinal", descending=True))
x = x.with_columns(up=c("r1").cast(pl.Int32) - c("r2").cast(pl.Int32))
for lab, desc in (("rise", True), ("fall", False)):
    print(f"  biggest {lab}: " + "; ".join(f"{r['name']} {r['r1']} -> {r['r2']}" for r in x.sort("up", "pid", descending=[desc, False]).head(5).iter_rows(named=True)))
print("  top 8 by the new number: " + ", ".join(x.sort("next_rate", descending=True)["name"].head(8)))
print("  top 8 by WAR's own: " + ", ".join(x.sort("next_rate_war", descending=True)["name"].head(8)))
