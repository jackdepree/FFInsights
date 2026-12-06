# ruff: noqa: E501
"""N8b / I501: catch rate beside yards a target, last season's, on the yardstick's receiving board (next game,
2019-2024, beside participation, 19 copies). Three frames: (A) NGS-qualified receivers' catch rate (the NGS floor:
40+ targets), (B) every receiver with a target last season, catch rate shrunk to the position's (k = 20 targets),
no floor, (B40) the same source as B but only the 40+ target rows, to separate the source from the floor.
Last season's number reaches every row of the next season (known by then). Gains per season saved (W13); 2018 is
the earlier season (W14). Run from pcf/."""

from __future__ import annotations

import dataclasses
import glob
import sys

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.baselines.crude import yardstick as Y  # noqa: E402

c = pl.col
D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
LAST = 2024
OUT = []


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


def pct(x):
    return f"{100 * x:+.2f}%"


HZ = sys.argv[1] if len(sys.argv) > 1 else "next"
SUF = "" if HZ == "next" else f"_{HZ}"
board = Y.load_board("receiving", HZ)
say(f"== receiving board, horizon {HZ}")
rows = board.features.select(*board.keys, "season", "position")
ps = pl.concat([pl.scan_parquet(p).filter(c("season") <= LAST).select("player_id", "season", "season_type", "position", "targets", "receptions").collect() for p in sorted(glob.glob(D + "player_stats/season=*/*.parquet")) if 2015 <= int(p.split("season=")[1][:4]) <= LAST])
ps = ps.filter(c("season_type") == "REG").group_by("player_id", "season").agg(t=c("targets").sum(), rec=c("receptions").sum(), pos=c("position").first()).filter(c("t") > 0)
pm = ps.group_by("season", "pos").agg(m=c("rec").sum() / c("t").sum())
K = 20.0
ps = ps.join(pm, on=["season", "pos"]).with_columns(cp_raw=c("rec") / c("t"), cp_shr=(c("rec") + K * c("m")) / (c("t") + K))
ngs = pl.scan_parquet(D + "ngs_receiving/ngs_receiving.parquet").filter(c("season") <= LAST).collect().filter((c("week") == 0) & (c("season_type") == "REG") & (c("targets") >= 40)).select(gsis_id="player_gsis_id", season="season", cp_ngs=c("catch_percentage") / 100)


def frame(src: pl.DataFrame, col: str, name: str, floor: int = 0) -> pl.DataFrame:
    s = src.with_columns(season=c("season") + 1)  # last season's number reaches the next season's rows
    if "player_id" in s.columns:
        s = s.rename({"player_id": "gsis_id"})
    if floor:
        s = s.filter(c("t") >= floor)
    return rows.join(s.select("gsis_id", "season", c(col).alias(name)), on=["gsis_id", "season"], how="left").select(*board.keys, name)


FR = {
    "A: NGS-qualified catch rate (40+ targets)": frame(ngs, "cp_ngs", "cp_ngs"),
    "B: every receiver, catch rate shrunk (k=20), no floor": frame(ps, "cp_shr", "cp_shr"),
    "B40: the same source, 40+ targets only": frame(ps, "cp_shr", "cp_shr40", floor=40),
    "B raw: no shrink, no floor": frame(ps, "cp_raw", "cp_raw"),
}
early = dataclasses.replace(board, test=[st.index for st in board.steps if st.season == 2018], preds={})
per = []
for name, f in FR.items():
    col = [k for k in f.columns if k not in board.keys][0]
    cover = f[col].is_not_null().mean()
    r = Y.score_input(board, f, name, beside=("participation",), copies=19, seed=2026)
    a = Y.score_input(board, f, name + " (crude alone)")
    e = Y.score_input(early, f, name + " 2018", beside=("participation",))
    from n12_common import board_seasons  # noqa: E402
    sea = board_seasons(board, f, beside=("participation",))
    flag = "  EARLIER REVERSES" if r["counts"] and e["alone_hi"] < 0 else ""
    say(f"- {name}: {100*cover:.0f}% of rows with a value; beside participation {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}{flag}")
    say(f"    crude alone {pct(a['alone'])} ({pct(a['alone_lo'])} to {pct(a['alone_hi'])}); 2018 {pct(e['alone'])} ({pct(e['alone_lo'])} to {pct(e['alone_hi'])}); range score {pct(r['range_alone'])} ({pct(r['range_lo'])} to {pct(r['range_hi'])})")
    say("    by season: " + ", ".join(f"{s} {pct(v)}" for s, v in sea.items()) + f"  ({sum(v > 0 for v in sea.values())} of {len(sea)} positive)")
    for s, v in sea.items():
        per.append({"frame": name, "season": s, "gain": v})
pl.DataFrame(per).write_csv(f"projects/retro/batches/n8b_i501_catch{SUF}_seasons.csv")
open(f"projects/retro/batches/n8b_i501_catch{SUF}.txt", "w", encoding="utf-8").write("\n".join(OUT))
