# ruff: noqa: E501
"""team-strength, the eighth look (2026-12-07, the reopened round): H191 and H192. Pass rules: BRIEF.md, "Pass rules
for the reopened round" (committed a01bbf9 before this ran). Discovery only, regular seasons; the 2025 vault untouched.
Next game's home margin, walk-forward (tests 2019-2024), ridge, 90% intervals from resampled season-weeks.

H191: the VOE value a team is missing this week (players listed Out or Doubtful who'd have played: last season's
      value times his usual snap share, by job; their backups count as average, 0, since VOE's values are against
      average), beside Elo and the change flags (backup QB, new head coach in his first 4 games, offensive line and
      secondary starters out, the left tackle out; as the third look built them). Holds if it clearly adds.
H192: VOE's job values computed within bins (the CEO's "charters": down 1, 2, 3-4; pass, run; win chance under 25%,
      25-75%, over 75%), with VOE's own shipped code run on each bin's plays. Each bin's sum (this week's lineup,
      as the seventh look) is weighted by the team's share of its plays in that bin last season (offense's plays for
      offensive jobs, the plays its defense faced for defensive ones). Holds if the binned sums, in place of the
      plain sums, beat the plain sums beside bottom-up. The plain sums are made by the same code on all plays.

Run from pcf/ (PYTHONPATH=src, PCF_DATA_DIR set):  python projects/team-strength/explore/eighth_look.py > projects/team-strength/explore/eighth_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/team-strength/explore")
from common import TESTS, bottom_up_features, c, fmt, gain, games, hist, lazy, src, wf  # noqa: E402
from voe_game import CACHE, job_sums, to_game  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402

MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
SHIP = ["qb", "back", "receiver", "rush", "run_d"]
OFFJ = ["qb", "back", "receiver"]
g = games(2016, 2024)

# ---------------------------------------------------------------- the change flags (as the third look)
allg = games(2015, 2024)
co = pl.concat([allg.select("season", "week", team=c("home_team"), coach=c("home_coach")), allg.select("season", "week", team=c("away_team"), coach=c("away_coach"))])
last = co.sort("week").group_by("team", "season").agg(c("coach").last().alias("prev_coach")).with_columns(season=c("season") + 1)
tg = pl.concat([g.select("game_id", "season", "week", team=c("home_team"), coach=c("home_coach")), g.select("game_id", "season", "week", team=c("away_team"), coach=c("away_coach"))])
tg = tg.join(last, on=["team", "season"], how="left").sort("team", "season", "week").with_columns(gno=pl.int_range(pl.len()).over("team", "season"))
tg = tg.with_columns(newcoach=((c("coach") != c("prev_coach")) & (c("gno") < 4)).cast(pl.Float64).fill_null(0.0))
qb = hist("qbv").filter(c("quantity") == "value_points_game").select("game_id", "team", backup=c("backup").cast(pl.Float64)).unique(["game_id", "team"])
tg = tg.join(qb, on=["game_id", "team"], how="left").with_columns(c("backup").fill_null(0.0))
ro = lazy(src.part("player_game", "roster")).filter(c("season").is_between(2015, 2024)).select("gsis_id", "game_id", "team", "position")
sn = lazy(src.part("player_game", "snaps")).filter(c("season").is_between(2015, 2024)).select("gsis_id", "game_id", "offense_snaps", "defense_snaps")
ps = ro.join(sn, on=["gsis_id", "game_id"], how="inner")
order = pl.concat([allg.select("game_id", "season", "week", team=c("home_team")), allg.select("game_id", "season", "week", team=c("away_team"))]).sort("team", "season", "week").with_columns(k=pl.int_range(pl.len()).over("team"))
ps = ps.join(order.select("game_id", "team", "k"), on=["game_id", "team"])
inj = lazy(src.part("player_game", "injury")).filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id").unique().with_columns(out=pl.lit(1.0))


def starters_out(pos: list[str], snapcol: str, top: int, name: str) -> pl.DataFrame:
    p = ps.filter(c("position").is_in(pos))
    w = pl.concat([p.with_columns(k=c("k") + kk) for kk in range(1, 4)]).group_by("team", "k", "gsis_id").agg(s=c(snapcol).sum())
    w = w.sort(["team", "k", "s", "gsis_id"], descending=[False, False, True, False]).group_by("team", "k", maintain_order=True).head(top)
    w = w.join(order.select("game_id", "team", "k"), on=["team", "k"]).join(inj, on=["gsis_id", "game_id"], how="left")
    return w.group_by("game_id", "team").agg(c("out").fill_null(0.0).sum().alias(name))


ol = starters_out(["T", "G", "C", "OL", "OT", "OG"], "offense_snaps", 5, "ol_out")
db = starters_out(["CB", "S", "FS", "SS", "DB"], "defense_snaps", 4, "db_out")
dep = lazy(src.part("player_game", "depth")).filter(c("season").is_between(2015, 2024) & (c("position_label") == "LT1")).select("gsis_id", "game_id")
lt = dep.join(ps.select("gsis_id", "game_id", "team", "k"), on=["gsis_id", "game_id"]).group_by("team", "k").agg(c("gsis_id").sort().first()).with_columns(k=c("k") + 1).select("team", "k", "gsis_id")
lt = lt.join(order.select("game_id", "team", "k"), on=["team", "k"]).join(inj, on=["gsis_id", "game_id"], how="left").select("game_id", "team", lt_out=c("out").fill_null(0.0))
tg = tg.join(ol, on=["game_id", "team"], how="left").join(db, on=["game_id", "team"], how="left").join(lt, on=["game_id", "team"], how="left").with_columns(c("ol_out", "db_out", "lt_out").fill_null(0.0))
FLAGS = ["backup", "newcoach", "ol_out", "lt_out", "db_out"]

# ---------------------------------------------------------------- H191
print("== H191: the VOE value missing this week, beside Elo and the change flags (holds if it clearly adds)")
vs = job_sums(prefix="v_")
MISS = [f"v_miss_{j}" for j in SHIP]
per = tg.select("game_id", "team", *FLAGS).join(vs.select("game_id", "team", *MISS), on=["game_id", "team"], how="left").with_columns(c(MISS).fill_null(0.0))
per = per.with_columns(v_miss_all=pl.sum_horizontal(MISS))
elo = hist("elo").filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
d, ff = to_game(g.join(elo, on="game_id"), per, FLAGS + MISS + ["v_miss_all"])
d = d.filter(c("season") >= 2017).sort("game_id")
fl = [f"{s}_{k}" for s in "ha" for k in FLAGS]
ms = [f"{s}_{k}" for s in "ha" for k in MISS]
te = d["season"].is_in(TESTS).to_numpy()
y, sw = d["margin"].to_numpy(), d["sw"].to_numpy()[te]
print(f"  games 2019-2024: {te.sum():,}; a team-game missing any shipped VOE value: {(per['v_miss_all'].abs() > 0).mean():.1%}")
base = (y - wf(d, ["elo", *fl], first_train=2017))[te] ** 2
withm = (y - wf(d, ["elo", *fl, *ms], first_train=2017))[te] ** 2
withm1 = (y - wf(d, ["elo", *fl, "h_v_miss_all", "a_v_miss_all"], first_train=2017))[te] ** 2
elo_only = (y - wf(d, ["elo"], first_train=2017))[te] ** 2
print("  the flags beside Elo (reported): " + fmt(gain(elo_only, base, sw)))
print("  the missing value by job, beside Elo and the flags: " + fmt(gain(base, withm, sw)))
print("  the missing value summed over jobs (reported): " + fmt(gain(base, withm1, sw)))
print("  the missing value beside Elo alone (reported): " + fmt(gain(elo_only, (y - wf(d, ["elo", *ms], first_train=2017))[te] ** 2, sw)))
big = (np.abs(d["h_v_miss_all"].to_numpy()) + np.abs(d["a_v_miss_all"].to_numpy()))[te]
q = big > np.quantile(big, 0.8)
print(f"  on the 20% of games with the most value missing ({q.sum()} games): " + fmt(gain(base[q], withm[q], sw[q])))

# ---------------------------------------------------------------- H192
print("\n== H192: VOE binned by the CEO's charters, in place of the plain sums, beside bottom-up (holds if it clearly beats them)")
p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
on = pl.read_parquet(D.cache_dir() / "on_field.parquet")
BINS = {
    "down": {"d1": c("down") == 1, "d2": c("down") == 2, "d34": c("down") >= 3},
    "play type": {"pass": c("pass") == 1, "run": c("pass") == 0},
    "win chance": {"wlo": c("wp") < 0.25, "wmid": c("wp").is_between(0.25, 0.75), "whi": c("wp") > 0.75},
}


def vals_of(sub: pl.DataFrame) -> pl.DataFrame:
    v = L.ship_vals(L.Inputs(sub, on))
    return pl.concat([v[j].select("gsis_id", job=pl.lit(j), value=c("v"), use_in=c("season") + 1) for j in SHIP])


path = CACHE / "voe_binned_vals.parquet"
if path.exists():
    bv = pl.read_parquet(path)
else:
    bv = pl.concat([vals_of(p).with_columns(bin=pl.lit("all"))] + [vals_of(p.filter(f)).with_columns(bin=pl.lit(b)) for ch in BINS.values() for b, f in ch.items()])
    bv.write_parquet(path)
print("  plays in each bin, 2016-2024: " + ", ".join(f"{b} {p.filter(f).height:,}" for ch in BINS.values() for b, f in ch.items()))
# the team's share of its plays in each bin, last season (offense: its plays; defense: plays it faced)
share = []
for ch in BINS.values():
    for b, f in ch.items():
        for side, team in (("off", "posteam"), ("def", "defteam")):
            share.append(p.group_by(team=c(team), season=c("season")).agg(s=f.mean()).with_columns(bin=pl.lit(b), side=pl.lit(side), season=c("season") + 1))
share = pl.concat(share)
plain = job_sums(bv.filter(c("bin") == "all").drop("bin"), prefix="p_").select("game_id", "team", *[f"p_{j}" for j in SHIP])
binned = {}
for chn, ch in BINS.items():
    parts = []
    for b in ch:
        sb = job_sums(bv.filter(c("bin") == b).drop("bin"))
        sb = sb.with_columns([pl.lit(0.0).alias(j) for j in SHIP if j not in sb.columns]).select("game_id", "team", *SHIP)  # a pass has no back or run_d value, a run no qb, receiver or rush
        sb = sb.join(g.select("game_id", "season"), on="game_id").with_columns(tkey=c("team").replace(MOVE))
        so = share.filter((c("bin") == b) & (c("side") == "off")).select(tkey="team", season="season", so="s")
        sd = share.filter((c("bin") == b) & (c("side") == "def")).select(tkey="team", season="season", sd="s")
        sb = sb.join(so, on=["tkey", "season"], how="left").join(sd, on=["tkey", "season"], how="left")
        parts.append(sb.select("game_id", "team", *[(c(j) * pl.when(pl.lit(j in OFFJ)).then(c("so")).otherwise(c("sd"))).alias(f"{j}") for j in SHIP]))
    binned[chn] = pl.concat(parts).group_by("game_id", "team").agg([c(j).sum().alias(f"b_{j}") for j in SHIP])
    print(f"  {chn}: team-games with a bin share: {binned[chn].height:,}")

bu, buf = bottom_up_features(g)
bu = bu.filter(c("season") >= 2018).with_columns([c(f).fill_null(c(f).mean()) for f in buf]).sort("game_id")
bu, pf = to_game(bu, plain, [f"p_{j}" for j in SHIP])
te2 = bu["season"].is_in(TESTS).to_numpy()
y2, sw2 = bu["margin"].to_numpy(), bu["sw"].to_numpy()[te2]
se_bu = (y2 - wf(bu, buf, first_train=2018))[te2] ** 2
se_plain = (y2 - wf(bu, buf + pf, first_train=2018))[te2] ** 2
print("  the plain sums beside bottom-up (this look's own code; the seventh look's I459 row is the same test): " + fmt(gain(se_bu, se_plain, sw2)))
allb = []
for chn in BINS:
    x, bf = to_game(bu, binned[chn], [f"b_{j}" for j in SHIP])
    se_b = (y2 - wf(x, buf + bf, first_train=2018))[te2] ** 2
    print(f"  {chn:10} bins in place of the plain sums: " + fmt(gain(se_plain, se_b, sw2)))
    ss2 = bu["season"].to_numpy()[te2]
    print("     by season: " + ", ".join(f"{s} {100 * (1 - se_b[ss2 == s].sum() / se_plain[ss2 == s].sum()):+.2f}%" for s in TESTS))
    se_pb = (y2 - wf(x, buf + pf + bf, first_train=2018))[te2] ** 2
    print(f"  {chn:10} bins beside the plain sums (reported): " + fmt(gain(se_plain, se_pb, sw2)))
    allb.append(binned[chn].rename({f"b_{j}": f"b_{chn[:3]}_{j}" for j in SHIP}))
ab = allb[0].join(allb[1], on=["game_id", "team"], how="full", coalesce=True).join(allb[2], on=["game_id", "team"], how="full", coalesce=True)
acol = [k for k in ab.columns if k.startswith("b_")]
x, bf = to_game(bu, ab, acol)
print("  all three charters together, in place of the plain sums (reported): " + fmt(gain(se_plain, (y2 - wf(x, buf + bf, first_train=2018))[te2] ** 2, sw2)))
