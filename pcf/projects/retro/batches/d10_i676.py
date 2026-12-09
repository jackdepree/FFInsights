# ruff: noqa: E501, I001
"""D10, I676: combine speed and size set a rookie's style (D10_bets.md). Run from pcf/ with PYTHONPATH=src.

`load_combine` (raw nflverse combine, 2000 on) is read here for the first time. Known-at (DATA_SOURCES.md): the day after the
combine ends, so before the draft and the rookie's first game. The 2025 and 2026 combine rows are filtered at the read.
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import Out, c, get_config, plays, positions, raw, receivers, score  # noqa: E402

out = Out("d10_i676")
cb = pl.scan_parquet(raw("combine") / "combine.parquet").filter(c("season") <= 2024).collect()
cb = cb.with_columns(ht_in=c("ht").str.split("-").list.get(0).cast(pl.Float64, strict=False) * 12 + c("ht").str.split("-").list.get(1).cast(pl.Float64, strict=False))
cb = cb.drop_nulls("pfr_id").sort("pfr_id", "season").unique("pfr_id", keep="last").select("pfr_id", csn="season", forty="forty", ht="ht_in", wt="wt")
pl_ = pl.scan_parquet(raw("players") / "players.parquet").select("gsis_id", "pfr_id", "rookie_season", "draft_round", "draft_pick").filter(c("rookie_season") <= 2024).collect()
pl_ = pl_.drop_nulls("gsis_id")

r = receivers(plays(2009))
s = r.group_by("pid", "season").agg(*[c(k).sum() for k in ["targets", "air", "air_n", "yac", "rec_yds"]])
s = s.join(positions(), on=["pid", "season"], how="left").join(pl_, left_on="pid", right_on="gsis_id", how="left")
rk = s.filter((c("season") == c("rookie_season")) & (c("targets") >= 30) & (c("air_n") > 0) & (c("rec_yds") > 0))
rk = rk.join(cb, on="pfr_id", how="left").filter(c("csn").is_null() | (c("csn") <= c("season")))  # the combine is before his first season
rk = rk.with_columns(
    adot=c("air") / c("air_n"), yac_share=c("yac") / c("rec_yds"),
    round=c("draft_round").fill_null(8).cast(pl.Float64), pick=c("draft_pick").fill_null(260).cast(pl.Float64),
    miss=c("forty").is_null().cast(pl.Float64), forty=c("forty").fill_null(4.55), ht=c("ht").fill_null(c("ht").median()), wt=c("wt").fill_null(c("wt").median()),  # fixed prior fills for no combine row
)  # fmt: skip
# the medians above use all rookies; only the fills' level matters, and the flag carries "no combine row"
out(f"rookies with 30+ targets, 2009-2024: {rk.height} (WR {rk.filter(c('position') == 'WR').height}, TE {rk.filter(c('position') == 'TE').height}, RB {rk.filter(c('position') == 'RB').height}); with a combine row {rk.filter(c('miss') == 0).height} with a forty")
pd = rk.rename({"yac_share": "yacs"})
tests = range(2013, 2025)
for pos in ("WR", "TE", "RB"):
    d = pd.filter(c("position") == pos)
    out(f"\n== {pos} rookies ({d.height}), test 2013-2024, walk-forward by draft year" + ("  [scores the bet]" if pos == "WR" else "  [beside]"))
    out("-- first-season depth of target")
    a = score(out, f"{pos} depth: round + forty, height, weight", d, "adot", ["round"], ["forty", "ht", "wt", "miss"], tests)
    if pos == "WR":
        scored = a
        score(out, "WR depth: overall pick as base", d, "adot", ["pick"], ["forty", "ht", "wt", "miss"], tests, copies=False)
        score(out, "WR depth: the forty alone beside round", d, "adot", ["round"], ["forty", "miss"], tests, copies=False)
        for col in ("ht", "wt"):  # added after the first run: which of the columns carries it
            score(out, f"WR depth: {col} alone beside round (added after the first run)", d, "adot", ["round"], [col], tests, copies=False)
        score(out, "WR depth: round alone vs the mean (obvious input)", d.with_columns(zero=pl.lit(0.0)), "adot", ["zero"], ["round"], tests, copies=False)
    out("-- first-season yards-after-catch share")
    b = score(out, f"{pos} YAC share: round + forty, height, weight", d, "yacs", ["round"], ["forty", "ht", "wt", "miss"], tests)
    if pos == "WR":
        side = b
out(f"\nPASS RULE (WR depth: interval above 0 and beats the 19 copies): {'YES' if scored['clear'] else 'no'} (gain {scored['gain'][0]:+.2f}%, bet +8% from +2 to +20)")
out(f"SIDE (WR YAC share): {'YES' if side['clear'] else 'no'} (gain {side['gain'][0]:+.2f}%, bet +4% from -3 to +12)")
out.save()
