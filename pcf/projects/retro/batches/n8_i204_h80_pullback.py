# ruff: noqa: E501
"""N8 / I204: H80 (outside linebackers are two roles: rushers and coverage players) under the
pull-back null (`pcf.validation.pullback`). Frame as skill-over-expected's third look: PFR
pressures and coverage targets per defender-game, on-field dropbacks from participation (2018-2024).
Label: rusher = rush share over 2/3 in season t (rush share = pressures / (pressures + targets)).
Outcomes in t+1: pressure rate and coverage-target rate per dropback on the field. Levels: his own
pressure and target rates in t, and in t-1 where he has them. Fit on all outside AND inside
linebackers' earlier seasons (the pull-back is learned on every player), scored on outside only."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import polars as pl

from pcf.data.gateway import Gateway
from pcf.validation.pullback import pullback_null

c = pl.col
ROOT = Path("projects/skill-over-expected/explore")
spec = importlib.util.spec_from_file_location("fl", ROOT / "first_look.py")
fl = importlib.util.module_from_spec(spec); spec.loader.exec_module(fl)  # noqa: E702

src = Gateway().source
fl.LAST = 2023  # main_team reads LAST+1: keeps every read at 2024 or earlier (the vault stays closed)
teams = fl.main_team(src)
sch = src.part("game", "schedule").select("game_id", "season", "week", "game_type")
reg = sch.filter((c("game_type") == "REG") & c("season").is_between(2018, 2024)).drop("game_type")
pb = src.part("play", "pbp").select("game_id", "play_id", "qb_dropback").join(reg, on="game_id")
of = src.part("player_play", "on_field").filter((c("side") == "defense") & c("season").is_between(2018, 2024))
on = of.join(pb.filter(c("qb_dropback") == 1).select("game_id", "play_id"), on=["game_id", "play_id"]).group_by(pid="gsis_id", game_id="game_id").agg(nd=pl.len())
pfr = src.part("player_game", "pfr").select(pid="gsis_id", game_id="game_id", press=c("pfr_def_def_pressures").fill_null(0), tgt=c("pfr_def_def_targets").fill_null(0))
dg = on.join(reg, on="game_id").join(pfr, on=["pid", "game_id"], how="left").with_columns(c("press", "tgt").fill_null(0))
pos = teams.filter(c("position").is_in(["OLB", "ILB", "MLB"])).select("pid", "season", "position")
s = dg.join(pos, on=["pid", "season"]).group_by("pid", "season", "position").agg(c("press", "tgt", "nd").sum()).filter(c("nd") >= 150)
s = s.with_columns(
    outside=(c("position") == "OLB"),
    press_rate=c("press") / c("nd"), tgt_rate=c("tgt") / c("nd"),
    rusher=((c("press") / (c("press") + c("tgt")).clip(lower_bound=1)) > 2 / 3).cast(pl.Float64),
    coverer=((c("press") / (c("press") + c("tgt")).clip(lower_bound=1)) < 1 / 3).cast(pl.Float64),
)
nxt = s.select("pid", (c("season") - 1).alias("season"), press_next=c("press_rate"), tgt_next=c("tgt_rate"), nd_next=c("nd"))
lag = s.select("pid", (c("season") + 1).alias("season"), press_l1=c("press_rate"), tgt_l1=c("tgt_rate"))
d = s.join(nxt, on=["pid", "season"]).join(lag, on=["pid", "season"], how="left").rename({"pid": "gsis_id"})
print(f"rows {d.height}; OLB {d.filter(c('outside')).height}; rushers among OLB {int(d.filter(c('outside'))['rusher'].sum())}; coverers {int(d.filter(c('outside'))['coverer'].sum())}")
LV = ["press_rate", "tgt_rate", "press_l1", "tgt_l1"]
out = []
for claim, y, label in (
    ("rushers' next-season pressure rate (label: rusher)", "press_next", "rusher"),
    ("rushers' next-season coverage-target rate", "tgt_next", "rusher"),
    ("coverers' next-season pressure rate (label: coverage player)", "press_next", "coverer"),
    ("coverers' next-season coverage-target rate", "tgt_next", "coverer"),
):
    r = pullback_null(d, y, label, LV, claim=claim, weight="nd_next", rows=c("outside"), min_train=100, seed=8)
    print(r.line(scale=100, unit=" pts"))
    out.append({"claim": claim, "rows": r.rows, "raw": r.raw[0], "raw_lo": r.raw[1], "raw_hi": r.raw[2], "beyond": r.beyond[0], "beyond_lo": r.beyond[1], "beyond_hi": r.beyond[2], "verdict": r.verdict})
# the same, scored per season (W13): beyond effect by season
import numpy as np
from pcf.validation.pullback import leftovers
L = leftovers(d, "press_next", LV, "nd_next", min_train=100).filter(c("outside"))
print("\nper season, rushers' beyond-level pressure effect (pts of pressure rate):")
for sea, g in L.group_by("season", maintain_order=True):
    a, b = g.filter(c("rusher") == 1), g.filter(c("rusher") == 0)
    if a.height and b.height:
        print(f"  {sea[0]}: n={g.height} rushers {a.height}: {100*(a['_left'].mean()-b['_left'].mean()):+.3f}")
pl.DataFrame(out).write_csv("projects/retro/batches/n8_i204_h80_pullback_seasons.csv")
