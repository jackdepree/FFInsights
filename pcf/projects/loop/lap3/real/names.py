"""Descriptions only, printed after the gate; no name chose anything. Where the CEO's receivers and
McVay's and Reid's offenses sit on the finished design's two new pieces (r4d: earning pooled; r4b:
defense out), as percentiles among the season's receivers with 100+ passing snaps (100 = best)."""

from pathlib import Path

from common import c, paths, pl, table  # common also puts the scorer on the path
import core

NAMES = ["Odell Beckham", "Amon-Ra St. Brown", "Terry McLaurin", "Kevin White", "Laquon Treadwell", "Jameson Williams"]
data = core.view(core.real_world(), 2024)
who = table("players").select("gsis_id", "name")
sn = data["snaps"].filter(c("position") == "WR").group_by("gsis_id", "season").agg(snaps=pl.len(), team=c("team").mode().sort().first())
sn = sn.filter(c("snaps") >= 100)
for name in ("r4d_earn_pooled", "r4b_defense_out"):
    v = core.load_try(Path(__file__).resolve().parents[1] / "tries" / f"{name}.py").credit(data).select("gsis_id", "season", "value")
    d = sn.join(v.cast({"season": sn["season"].dtype}), on=["gsis_id", "season"]).join(who, on="gsis_id", how="left")
    d = d.with_columns(pct=(100 * c("value").rank().over("season") / pl.len().over("season")).round().cast(pl.Int32))
    print(f"== {name}")
    for n in NAMES:
        x = d.filter(c("name").str.starts_with(n)).sort("season")
        print(f"  {n}: " + (", ".join(f"{s} {p}" for s, p in zip(x["season"], x["pct"])) or "no season with 100+ passing snaps found"))
    for team, coach, first in (("LA", "McVay", 2017), ("KC", "Reid", 2016)):
        x = d.filter((c("team") == team) & (c("season") >= first)).group_by("season").agg(p=(c("pct") * c("snaps")).sum() / c("snaps").sum()).sort("season")
        print(f"  {coach} ({team}) receivers, snap-weighted: " + ", ".join(f"{s} {p:.0f}" for s, p in zip(x["season"], x["p"])))
