# ruff: noqa: E501, I001
"""D12, I786: the coach's pass lean beside the rookie prior (D12_bets.md).

Odds: 30%; +1% (80% -0.5% to +3%). Pass rule (written before the run): rookie WR and TE, classes 2014-2024, career
year 1, with draft-slot's walk-forward usage prior (`draft_slot_usage`, offensive snap share). Target: the prior's residual
(actual offensive snap share minus the prior). New: the drafting team's head coach's forecast pass rate over expected
(coaching-choices `history.parquet`, hc keyed, earlier seasons only, deviation from the league) and that lean times
tight end. Fit on earlier classes (walk), held out 2021-2024. Passes if squared error of the residual falls with a 90%
interval above 0 (players resampled) and the gain is above the best of 19 copies (leans shuffled within class).
"""

from pcf.core.seal import seal

seal()

import time  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from d12_common import D, Out, c, get_config, plant_check, score  # noqa: E402
from pcf.experts.draft_slot import data as DS  # noqa: E402

out = Out("d12_i786")
out(f"I786 start {time.strftime('%H:%M')}")
cfg = get_config()
hist = sorted((cfg.zone("outputs") / "draft-slot").glob("*/history.parquet"))
out(f"draft-slot history files: {len(hist)}")
h = pl.scan_parquet(hist[0]).filter((c("season") <= 2024) & (c("career_year") == 1) & c("group").is_in(["WR", "TE"]) & (c("quantity") == "draft_slot_usage") & c("cls").is_between(2014, 2024)).collect()
h = h.select("cls", "pick", "gsis_id", "group", team=c("team").replace(D.FRANCHISE), prior="mean")
frames = DS.Frames()
ps = DS.player_seasons(frames.view()).filter(c("season") <= 2024)
ps = ps.with_columns(actual=DS.usage_of(pl.lit("off")))
j = h.join(ps.select("gsis_id", "season", "actual"), left_on=["gsis_id", "cls"], right_on=["gsis_id", "season"], how="left").with_columns(actual=c("actual").fill_null(0.0))
run = "2f4aaa9eb54740dbbf18842de6ef5631"
hh = pl.scan_parquet(cfg.zone("outputs") / "coaching-choices" / run / "history.parquet").filter((c("key_kind") == "hc") & (c("measure") == "proe") & (c("season") <= 2024)).collect()
hh = hh.select(cls="season", team="team", lean=c("mean") - c("league"), seen="seen").unique(["cls", "team"])
j = j.join(hh, on=["cls", "team"], how="left")
out(f"rookie WR/TE rows {j.height}; with a head-coach lean {j.filter(c('lean').is_not_null()).height}; lean seen from earlier seasons {j.filter(c('seen') == True).height}")  # noqa: E712
d = j.filter(c("lean").is_not_null()).with_columns(resid=c("actual") - c("prior"), te=(c("group") == "TE").cast(pl.Float64), season=c("cls"), zero=pl.lit(0.0)).with_columns(lean_te=c("lean") * c("te"))
out(f"mean prior {d['prior'].mean():.3f}, mean actual {d['actual'].mean():.3f}; residual sd {d['resid'].std():.3f}; lean sd {1000 * d['lean'].std():.1f} thousandths of pass rate; lean beside the prior's residual r {np.corrcoef(d['lean'], d['resid'])[0, 1]:+.3f}")
d = d.sort("gsis_id", "season")
tests = range(2021, 2025)
r = score(out, "residual on lean and lean x TE", d, "resid", ["zero"], ["lean", "lean_te"], tests, "gsis_id", by="season")
r1 = score(out, "residual on lean alone", d, "resid", ["zero"], ["lean"], tests, "gsis_id", by="season")
for grp in ("WR", "TE"):
    dg = d.filter(c("group") == grp)
    out(f"  {grp}: {dg.height} rows, lean beside residual r {np.corrcoef(dg['lean'], dg['resid'])[0, 1]:+.3f}")
plant_check(out, d, "resid", ["zero"], ["lean", "lean_te"], tests, "gsis_id", by="season")
out("  the same at 0.35 sd (the test has 188 held-out rows, so a small plant is hard to see):")
plant_check(out, d, "resid", ["zero"], ["lean", "lean_te"], tests, "gsis_id", by="season", size=0.35)
passed = r["clear"]
out(f"\nPASS RULE (squared error falls, 90% interval above 0, above the best copy): {'YES' if passed else 'no'}")
out(f"I786 end {time.strftime('%H:%M')}")
out.save()
