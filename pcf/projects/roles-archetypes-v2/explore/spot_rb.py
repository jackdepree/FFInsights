"""Spot-check (2026-12-10): the receiving backs who changed teams, by name, under RBs' three-group
mixture: did each keep the role at the new team? With targets a pass snap before and after."""
# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import first_look as FL
import frames as F
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
s, h = F.season_frames()
s, h = FL.derive(s), FL.derive(h)
save = FL.LOG[:]
_, P, meth, Z = FL.run_group("RB", s, h, FL.staff_table(), k_force=3)
FL.LOG[:] = save
m = meth["mixture"][0](Z(P), P.select(list(FL.G["RB"][5])).to_numpy())
raw = s.select("gsis_id", "season", tgt=c("targets") / c("db_snaps"), short_share=c("short") / c("carries"))  # raw sums: P's feature columns are shrunk rates
L = P.select("gsis_id", "season", "team").with_columns(catch=pl.Series(m["H204 catching"]), short=pl.Series(m["H204 short-yardage"])).join(raw, on=["gsis_id", "season"])
v = Gateway(TableSource(seasons=list(range(2016, 2025)))).view(END_OF_TIME, "retrospective", {"player_game": ("roster",)})
names = v.table("player_game", seasons=list(range(2016, 2025))).select("gsis_id", "full_name").unique("gsis_id")
nx = L.select("gsis_id", season=c("season") - 1, team_n="team", catch_n="catch", short_n="short", tgt_n="tgt", short_share_n="short_share")
pr = L.join(nx, on=["gsis_id", "season"]).join(names, on="gsis_id", how="left").with_columns(moved=c("team") != c("team_n"))
for kind, col in (("receiving back", "catch"), ("short-yardage back", "short")):
    mv = pr.filter(c("moved") & c(col)).sort("season")
    st = pr.filter(~c("moved") & c(col))
    print(f"\n{kind}s who moved ({mv.height}); kept the role at the new team: {mv[col + '_n'].sum()} ({mv[col + '_n'].mean():.0%}); stayers kept it {st[col + '_n'].mean():.0%} (n {st.height})")
    for r in mv.iter_rows(named=True):
        print(f"  {r['season']}->{r['season'] + 1} {r['full_name']}: {r['team']} -> {r['team_n']}; kept {r[col + '_n']}; targets a pass snap {r['tgt']:.3f} -> {r['tgt_n']:.3f}; short-yardage share {r['short_share']:.2f} -> {r['short_share_n']:.2f}")
