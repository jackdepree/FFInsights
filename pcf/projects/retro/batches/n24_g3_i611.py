"""N24 group 3, I611: split the unannounced lineman absences into game-day inactives and dressed linemen
who played under 5 snaps. Odds and pass rules: N24_g3_bets.md (committed first). 2019-2024 (game_status starts 2019).

Run from pcf/ with PCF_DATA_DIR set: <venv python> projects/retro/batches/n24_g3_i611.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n8b_lib as NL  # noqa: E402
from n17_common import LAST, Out, data_dir, seasons_txt  # noqa: E402

from pcf.data.gateway import Gateway, TableSource  # noqa: E402

c = pl.col
out = Out("n24_g3_i611")
FIRST = 2019

f_all, _, ms = NL.build("offense")
status = pl.scan_parquet(data_dir() / "tables" / "player_game" / "game_status" / "season=*" / "data.parquet").filter(c("season") <= LAST).select("gsis_id", "game_id", "status").collect()
gw = Gateway(TableSource(seasons=range(2015, LAST + 1)))
roster = gw.source.part("player_game", "roster").filter(c("on_roster")).select("gsis_id", "game_id", "team", on=pl.lit(True))
from pcf.validation import backtest as B  # noqa: E402

every = B.steps(gw.calendar, "in_season", range(2016, LAST + 1), "saturday", None)
moments = B.step_table(every).select("game_id", "as_of")
injury = (
    gw.source.part("player_game", "injury").filter(c("report_status").is_in(["Out", "Doubtful"]))
    .join(moments, on="game_id").filter(c("known_at") <= c("as_of"))
    .select("gsis_id", "game_id", ruled=pl.lit(True)).unique(["gsis_id", "game_id"])
)

m = (
    ms.select("gsis_id", "game_id", "team", "season").filter(c("season") >= FIRST)
    .join(status, on=["gsis_id", "game_id"], how="left")
    .join(roster, on=["gsis_id", "game_id", "team"], how="left")
    .join(injury, on=["gsis_id", "game_id"], how="left")
    .with_columns(c("on").fill_null(False), ruled=c("ruled").fill_null(False))
    .with_columns(kind=pl.when(c("status") == "INA").then(pl.lit("inactive")).when(c("status") == "ACT").then(pl.lit("dressed")).otherwise(pl.lit("other")))
    .with_columns(announced=c("ruled") | ~c("on"))
)
out(f"missing usual linemen {FIRST}-{LAST}: {m.height:,}; " + ", ".join(f"{k} {n:,}" for k, n in m.group_by("kind").len().sort("kind").iter_rows()))
out("  by kind, share the Saturday report/roster had named out: " + ", ".join(f"{k} {100 * v:.0f}%" for k, v in m.group_by("kind").agg(a=c("announced").mean()).sort("kind").iter_rows()))
out("  by kind, mean snaps are zero for most: see the status table; 'dressed' = ACT and under 5 snaps by construction")

k = m.group_by("game_id", "team").agg(xi=(c("kind") == "inactive").sum(), xd=(c("kind") == "dressed").sum(), xo=(c("kind") == "other").sum(),
                                        xk=c("announced").sum(), xu=(~c("announced")).sum())
f = f_all.filter(c("season") >= FIRST).join(k, on=["game_id", "team"], how="left").with_columns(c("xi", "xd", "xo", "xk", "xu").fill_null(0))


def fit(frame, cols, label, nboot=1000, planted=None):
    fr = frame
    if planted:
        for col, eff in planted.items():
            fr = fr.with_columns(y=c("y") + eff * c(col))
    beta, lo, hi, _ = NL.wfit(fr, cols, nboot=nboot)
    by = {}
    for s in range(FIRST, LAST + 1):
        b = NL.wfit(fr.filter(c("season") == s), cols, nboot=1)[0]
        by[s] = {col: 100 * float(b[i]) for i, col in enumerate(cols)}
    txt = "; ".join(f"{col} {100 * beta[i]:+.2f} ({100 * lo[i]:+.2f} to {100 * hi[i]:+.2f}, {int(frame[col].sum()):,} men)" for i, col in enumerate(cols))
    out(f"  {label}: {txt}")
    for i, col in enumerate(cols):
        out(f"      {col} by season: {seasons_txt({s: round(v[col], 2) for s, v in by.items()})}")
        out.season(f"{label}|{col}", {s: v[col] for s, v in by.items()})
    return beta, lo, hi, by


out("\n== I611: pressure over expected a missing man, by kind (fixed effects per team-season, beside the backups' term)")
beta, lo, hi, by = fit(f, ["xi", "xd", "xo", "xb"], "three kinds")
wrong = sum(v["xi"] <= 0 for v in by.values())
clear = lo[0] > 0 and wrong <= 2
out(f"  VERDICT I611: inactives {'ARE clear' if clear else 'are NOT clear'}: {100 * beta[0]:+.2f} points ({100 * lo[0]:+.2f} to {100 * hi[0]:+.2f}); {wrong} of 6 seasons at or below 0")
out(f"  reading: dressed' slope {'larger' if beta[1] > beta[0] else 'not larger'} than inactives' ({100 * beta[1]:+.2f} against {100 * beta[0]:+.2f})")
out("\n== comparison: F590's split by what Saturday knew, same window")
fit(f, ["xk", "xu", "xb"], "announced vs not")
out("\n== readings: inactives and dressed only (the others folded into one 'rest' term), and inactives against everything else")
f = f.with_columns(xr=c("xd") + c("xo"))
fit(f, ["xi", "xr", "xb"], "inactive vs rest")
fit(f.with_columns(xa=c("xi") + c("xd") + c("xo")), ["xa", "xb"], "all absences (N8's one term)")

out("\n== planted-effect check (W37): +0.85 points a man planted on each kind, one at a time, recovered by the same fit")
for col in ("xi", "xd", "xo"):
    beta, lo, hi, _ = fit(f, ["xi", "xd", "xo", "xb"], f"planted +0.85 on {col}", nboot=500, planted={col: 0.0085})
out("  (the planted kind's slope should be its real slope + 0.85, interval excluding the real one's; the other kinds unchanged)")
out.save()
