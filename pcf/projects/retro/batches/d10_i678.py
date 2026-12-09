# ruff: noqa: E501, I001
"""D10, I678: a back's receiving style travels, his rushing efficiency doesn't (D10_bets.md). Run from pcf/ with PYTHONPATH=src.

Technical calls (written before the run): depth and yards-after-catch share need 10+ targets in both seasons; the two rushing
measures need 40+ carries in both. Snaps are plays the back is on the field for (dropbacks, designed runs), from participation.
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import LAST, Out, c, get_config, main_team, owners, per_season, plays, positions, raw, read, receivers, text  # noqa: E402

out = Out("d10_i678")
P = plays(2016)
rec = receivers(P)
rush = P.filter((c("rush_attempt") == 1) & (c("qb_scramble").fill_null(0) == 0) & c("rusher_player_id").is_not_null()).select(
    "season", team="posteam", pid="rusher_player_id", carries=pl.lit(1.0), ry=c("yards_gained").fill_null(0).cast(pl.Float64))
acts = pl.concat([rec.select("pid", "season", "team", n=c("targets")), rush.select("pid", "season", "team", n=c("carries"))])
teams = main_team(acts, "n")

# snaps and pass snaps on the field (participation's offense_players), RBs only
d = get_config().zone("tables") / "play" / "participation"
fs = [str(f) for s in range(2016, LAST + 1) for f in sorted((d / f"season={s}").glob("*.parquet"))]
pt = pl.concat([pl.scan_parquet(f).select("game_id", "play_id", "offense_players") for f in fs], how="vertical_relaxed").collect().with_columns(c("play_id").cast(pl.Int64))
snap_plays = P.filter(((c("qb_dropback") == 1) & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0)) | (c("rush_attempt") == 1)).select("game_id", "play_id", "season", is_pass=(c("qb_dropback") == 1))
x = snap_plays.join(pt, on=["game_id", "play_id"], how="inner").filter(c("offense_players").is_not_null())
x = x.select("season", "is_pass", pid=c("offense_players").str.split(";")).explode("pid")
pos = positions().filter(c("position") == "RB")
x = x.join(pos.select("pid", "season"), on=["pid", "season"], how="inner")
snaps = x.group_by("pid", "season").agg(snaps=pl.len(), pass_snaps=c("is_pass").sum())
out(f"RB-seasons with snaps: {snaps.height}; 100+ snaps: {snaps.filter(c('snaps') >= 100).height}; plays with participation / all snap plays: {x.height}")

tr = rec.group_by("pid", "season").agg(*[c(k).sum() for k in ["targets", "air", "air_n", "yac", "rec_yds"]])
ru = rush.group_by("pid", "season").agg(carries=c("carries").sum(), ry=c("ry").sum())
s = snaps.join(tr, on=["pid", "season"], how="left").join(ru, on=["pid", "season"], how="left").with_columns(c("targets", "air", "air_n", "yac", "rec_yds", "carries", "ry").fill_null(0.0))
# PFR season rushing: yards before contact (2018 on), joined through the PFR id
pf = pl.scan_parquet(raw("pfr_season_rush") / "pfr_season_rush.parquet").filter(c("season") <= LAST).select("season", "pfr_id", "att", "ybc").collect() if (raw("pfr_season_rush") / "pfr_season_rush.parquet").exists() else None
if pf is None:
    f = sorted((raw("pfr_season_rush")).rglob("*.parquet"))[0]
    pf = pl.scan_parquet(str(f)).filter(c("season") <= LAST).select("season", "pfr_id", "att", "ybc").collect()
ids = pl.scan_parquet(raw("players") / "players.parquet").select("gsis_id", "pfr_id", "rookie_season").filter(c("rookie_season") <= LAST).collect().drop_nulls().select("gsis_id", "pfr_id")
pf = pf.join(ids, on="pfr_id").group_by(pid="gsis_id", season=c("season").cast(pl.Int32)).agg(ybc=c("ybc").sum(), att_pfr=c("att").sum())
s = s.join(pf, on=["pid", "season"], how="left").with_columns(c("ybc", "att_pfr").fill_null(0.0))

M = {  # measure: (numerator, denominator, extra floor column, floor, first season)
    "targets_per_pass_snap": ("targets", "pass_snaps", None, 0, 2016),
    "adot": ("air", "air_n", "targets", 10, 2016),
    "yac_share": ("yac", "rec_yds", "targets", 10, 2016),
    "yards_per_carry": ("ry", "carries", "carries", 40, 2016),
    "yards_before_contact": ("ybc", "att_pfr", "att_pfr", 40, 2018),
}
seasons, res = [], {}
for m, (num, den, fcol, fl, first) in M.items():
    q = s.filter((c("snaps") >= 100) & (c(den) > 0) & (c("season") >= first))
    if fcol:
        q = q.filter(c(fcol) >= fl)
    pr = owners.season_pairs(q, list(dict.fromkeys(["snaps", num, den])), "snaps", 100, {m: (num, den)}, teams)
    pr = pr.filter(c(m).is_finite() & c(f"{m}_n").is_finite())
    k = read(pr, m)
    res[m] = k
    out(f"{m}: {text(k)}")
    seasons += per_season(pr, m, "RB")
pl.DataFrame(seasons).write_csv(Path(__file__).parent / "d10_i678_seasons.csv")
t = pl.DataFrame(seasons).filter(c("movers") >= 8)
for m in M:
    a = t.filter(c("measure") == m)
    out(f"  {m}: season pairs with 8+ movers {a.height}; movers keep half or more in {a.filter(c('kept') >= 0.5).height}; movers' r above 0 in {a.filter(c('movers_r') > 0).height}")
k1, k2 = res["targets_per_pass_snap"], res["yards_per_carry"]
a_ok = k1["stayers"] >= 0.2 and k1["share_kept"] >= 0.7 and k1["mv_lo"] > 0
b_ok = k2["share_kept"] < 0.4
out(f"\nPASS RULE: targets a pass snap passes at 70%+ kept: {'YES' if a_ok else 'no'}; yards a carry kept under 40%: {'YES' if b_ok else 'no'} ({100 * k2['share_kept']:.0f}%); both: {'YES' if a_ok and b_ok else 'no'}")
for m in ("adot", "yac_share"):
    ok = res[m]["stayers"] >= 0.2 and res[m]["share_kept"] >= 0.7 and res[m]["mv_lo"] > 0
    out(f"SIDE {m} passes at 70%+: {'YES' if ok else 'no'}")
out(f"SIDE yards before contact kept under 40%: {'YES' if res['yards_before_contact']['share_kept'] < 0.4 else 'no'} ({100 * res['yards_before_contact']['share_kept']:.0f}%)")
out.save()
