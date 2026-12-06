# ruff: noqa: E501
"""N8b / I502: why a defensive lineman's absence grew in 2021-2024 (F501). Three checks on the pressure-made
effect (team-season fixed effect, every absence at once): (1) the starter definition against rotation (usual snap
share), (2) the depth chart's DL counts (front size), (3) the team's blitz rate (participation, pass rushers)."""

from __future__ import annotations

import glob

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
import n8b_lib as L  # noqa: E402  (the lib calls seal() too)

c = pl.col
B = L.B
OUT = []


def say(s=""):
    print(s)
    OUT.append(s)


def row(lab, f, cols, nboot=500):
    beta, lo, hi, _ = L.wfit(f, cols, nboot=nboot)
    return beta, lo, hi


def fmt(b, lo, hi, i=0):
    return f"{100*b[i]:+.2f} pts ({100*lo[i]:+.2f} to {100*hi[i]:+.2f})"


rows = []
fD, startersD, msD = L.build("defense")
fO, _, _ = L.build("offense")
ERA = {"2016-2020": (2016, 2020), "2021-2024": (2021, 2024)}

say("== 0. the effect by era (starter missing, per man; 90% from resampling team-seasons)")
for side, f in (("DL made", fD), ("OL allowed (placebo for the era)", fO)):
    for e, (a, z) in ERA.items():
        b, lo, hi = row(e, f.filter(c("season").is_between(a, z)), ["xs"])
        say(f"  {side:34s} {e}: {fmt(b, lo, hi)}")
        rows.append({"check": "era", "side": side, "era": e, "term": "xs", "beta_pts": 100 * b[0], "lo": 100 * lo[0], "hi": 100 * hi[0]})

say("\n== 1. rotation: do starters rotate more in 2021-24? (usual snap share of the top 4 by snaps, relative to the busiest DL)")
tab = startersD.group_by("season").agg(u=c("usual").mean(), n=pl.len(), lo=(c("usual") < 0.75).mean()).sort("season")
for r_ in tab.iter_rows(named=True):
    say(f"  {r_['season']}: usual share {r_['u']:.3f}, starters under 0.75: {100*r_['lo']:.1f}% ({r_['n']} starters)")
for e, (a, z) in ERA.items():
    d = fD.filter(c("season").is_between(a, z))
    b, lo, hi = row(e, d, ["xhi", "xlo"])
    say(f"  {e}: a missing starter who usually plays 75%+ of the line's snaps {fmt(b, lo, hi, 0)}; one who plays under 75% {fmt(b, lo, hi, 1)}")
    for i, nm in enumerate(["xhi", "xlo"]):
        rows.append({"check": "rotation", "side": "DL made", "era": e, "term": nm, "beta_pts": 100 * b[i], "lo": 100 * lo[i], "hi": 100 * hi[i]})
    b2, l2, h2 = row(e, d, ["xw"])
    say(f"  {e}: per unit of the missed men's usual share (a full-time starter = 1) {fmt(b2, l2, h2)}")
    rows.append({"check": "rotation", "side": "DL made", "era": e, "term": "xw", "beta_pts": 100 * b2[0], "lo": 100 * l2[0], "hi": 100 * h2[0]})
# a stricter starter: top 3 by snaps and a rotation-free (60% snaps) bar
f3, _, _ = L.build("defense", k=3, thr=0.5)
for e, (a, z) in ERA.items():
    b, lo, hi = row(e, f3.filter(c("season").is_between(a, z)), ["xs"])
    say(f"  {e}: starter = top 3 at 50%+ of the busiest: {fmt(b, lo, hi)}")
    rows.append({"check": "rotation", "side": "DL made", "era": e, "term": "top3", "beta_pts": 100 * b[0], "lo": 100 * lo[0], "hi": 100 * hi[0]})

say("\n== 2. the depth chart's DL counts (club-week count of depth-team-1 players with a defensive-line label)")
DLRE = r"^(L|R)?(DE|DT)$|^(NT|DL|EDGE|LE|RE|LEO|DT/NT|DE/DT)$"
dc = pl.concat([pl.scan_parquet(p).filter(c("season") <= L.LAST).select("season", "club_code", "week", "depth_team", "depth_position", "game_type").collect() for p in sorted(glob.glob(B + "raw/nflverse/depth_charts/season=*/*.parquet")) if 2016 <= int(p.split("season=")[1][:4]) <= L.LAST])
dc = dc.filter((c("game_type") == "REG") & (c("depth_team").cast(pl.String) == "1") & c("depth_position").str.contains(DLRE) & c("week").is_not_null()).group_by("season", "club_code", "week").agg(nfront=pl.len())
say("  mean DL starters listed per team-week: " + ", ".join(f"{s}: {m:.2f}" for s, m in dc.group_by("season").agg(m=c("nfront").mean()).sort("season").iter_rows()))
tmap = {"LA": "LAR", "LAR": "LAR", "OAK": "LV", "LVR": "LV", "SD": "LAC", "STL": "LAR", "JAC": "JAX", "ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU", "WSH": "WAS"}
dc = dc.with_columns(team=c("club_code").replace(tmap)).group_by("season", "team", "week").agg(nfront=c("nfront").max())
fD2 = fD.join(dc, on=["season", "team", "week"], how="left")
say(f"  team-games with a depth-chart count: {fD2['nfront'].is_not_null().mean()*100:.1f}%")
fD2 = fD2.with_columns(four=(c("nfront") >= 4).cast(pl.Float64), tsm=c("nfront").median().over("team", "season")).filter(c("nfront").is_not_null())
say("  share of team-weeks listing 4+ DL starters, by season: " + ", ".join(f"{s}: {100*m:.0f}%" for s, m in fD2.group_by("season").agg(m=c("four").mean()).sort("season").iter_rows()))
fD2 = fD2.with_columns(xs4=c("xs") * c("four"), xs3=c("xs") * (1 - c("four")))
for e, (a, z) in ERA.items():
    d = fD2.filter(c("season").is_between(a, z))
    b, lo, hi = row(e, d, ["xs4", "xs3"])
    say(f"  {e}: absence when 4+ DL listed {fmt(b, lo, hi, 0)}; when 3 or fewer {fmt(b, lo, hi, 1)} ({int((d['xs4']>0).sum())} and {int((d['xs3']>0).sum())} absence games)")
    for i, nm in enumerate(["xs_four", "xs_three"]):
        rows.append({"check": "depth", "side": "DL made", "era": e, "term": nm, "beta_pts": 100 * b[i], "lo": 100 * lo[i], "hi": 100 * hi[i]})

say("\n== 3. the team's blitz rate (participation's pass rushers on dropbacks)")
dbk = L.rd(B + "interim/line-play/dropbacks.parquet").select("game_id", c("play_id").cast(pl.Int64), "season", team="defteam")
part = pl.concat([pl.scan_parquet(p).select("nflverse_game_id", c("play_id").cast(pl.Int64), c("number_of_pass_rushers").cast(pl.Float64)).collect() for p in sorted(glob.glob(B + "raw/nflverse/participation/season=*/*.parquet")) if 2016 <= int(p.split("season=")[1][:4]) <= L.LAST]).rename({"nflverse_game_id": "game_id"})
bl = dbk.join(part, on=["game_id", "play_id"]).drop_nulls("number_of_pass_rushers")
bts = bl.group_by("season", "team").agg(rush=c("number_of_pass_rushers").mean(), b5=(c("number_of_pass_rushers") >= 5).mean())
say("  league mean pass rushers on a dropback, by season: " + ", ".join(f"{s}: {m:.3f}" for s, m in bts.group_by("season").agg(m=c("rush").mean()).sort("season").iter_rows()))
say("  share of dropbacks with 5+ rushers, by season: " + ", ".join(f"{s}: {100*m:.1f}%" for s, m in bts.group_by("season").agg(m=c("b5").mean()).sort("season").iter_rows()))
fD3 = fD.join(bts, on=["season", "team"], how="left").drop_nulls("b5")
fD3 = fD3.with_columns(bd=c("b5") - c("b5").mean().over("season"))
fD3 = fD3.with_columns(xsb=c("xs") * c("bd"))
for e, (a, z) in ERA.items():
    d = fD3.filter(c("season").is_between(a, z))
    b, lo, hi = row(e, d, ["xs", "xsb"])
    say(f"  {e}: absence at the league's blitz rate {fmt(b, lo, hi, 0)}; per +10 points of the team's 5+ rusher rate {100*b[1]*0.10:+.2f} pts ({100*lo[1]*0.10:+.2f} to {100*hi[1]*0.10:+.2f})")
    rows.append({"check": "blitz", "side": "DL made", "era": e, "term": "xs_at_mean", "beta_pts": 100 * b[0], "lo": 100 * lo[0], "hi": 100 * hi[0]})
    rows.append({"check": "blitz", "side": "DL made", "era": e, "term": "xs_x_blitz_per10", "beta_pts": 100 * b[1] * 0.1, "lo": 100 * lo[1] * 0.1, "hi": 100 * hi[1] * 0.1})
    hi_ = d.filter(c("bd") >= 0); lo_ = d.filter(c("bd") < 0)
    bh, lh, hh = row(e, hi_, ["xs"]); bl_, ll, hl = row(e, lo_, ["xs"])
    say(f"    high-blitz half {fmt(bh, lh, hh)}; low-blitz half {fmt(bl_, ll, hl)}")

say("\n== 4. all three together, 2021-2024 (the rotation-weighted absence, with the front-size and blitz interactions)")
fa = fD2.join(bts, on=["season", "team"], how="left").drop_nulls("b5").with_columns(bd=c("b5") - c("b5").mean().over("season"))
fa = fa.with_columns(xwb=c("xw") * c("bd"), xw4=c("xw") * c("four"))
for e, (a, z) in ERA.items():
    d = fa.filter(c("season").is_between(a, z))
    b, lo, hi = row(e, d, ["xw", "xw4", "xwb"])
    say(f"  {e}: rotation-weighted absence at 3 listed and mean blitz {fmt(b, lo, hi, 0)}; extra with 4+ listed {fmt(b, lo, hi, 1)}; per 10 points of blitz {100*b[2]*0.1:+.2f} ({100*lo[2]*0.1:+.2f} to {100*hi[2]*0.1:+.2f})")
    for i, nm in enumerate(["xw", "xw_four", "xw_x_blitz"]):
        rows.append({"check": "all", "side": "DL made", "era": e, "term": nm, "beta_pts": 100 * b[i], "lo": 100 * lo[i], "hi": 100 * hi[i]})
pl.DataFrame(rows).write_csv("projects/retro/batches/n8b_i502_dl_seasons.csv")
# per season, the plain absence and the rotation-weighted one
ps = []
for s in range(2016, 2025):
    d = fD.filter(c("season") == s)
    b, lo, hi = row("", d, ["xs"], nboot=300); b2, l2, h2 = row("", d, ["xw"], nboot=300)
    ps.append({"season": s, "xs_pts": 100 * b[0], "xs_lo": 100 * lo[0], "xs_hi": 100 * hi[0], "xw_pts": 100 * b2[0], "xw_lo": 100 * l2[0], "xw_hi": 100 * h2[0]})
pdf = pl.DataFrame(ps); pdf.write_csv("projects/retro/batches/n8b_i502_dl_by_season.csv")
say("\n== per season: plain starter-missing and the rotation-weighted version")
for r_ in ps:
    say(f"  {r_['season']}: plain {r_['xs_pts']:+.2f} ({r_['xs_lo']:+.2f} to {r_['xs_hi']:+.2f}); weighted {r_['xw_pts']:+.2f} ({r_['xw_lo']:+.2f} to {r_['xw_hi']:+.2f})")
open("projects/retro/batches/n8b_i502_dl.txt", "w", encoding="utf-8").write("\n".join(OUT))
