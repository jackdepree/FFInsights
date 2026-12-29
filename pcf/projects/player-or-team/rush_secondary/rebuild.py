# ruff: noqa: E501
"""The deciding numbers again, in separate code (no import from base/part1/part3). Run from pcf/."""
import glob
import os
import re

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"]
N = f"{D}/raw/nflverse"
files = lambda kind, y: glob.glob(f"{N}/{kind}/season={y}/*.parquet")[0]  # noqa: E731
rows = []
for y in range(2017, 2025):
    part = pl.read_parquet(files("participation", y), columns=["nflverse_game_id", "play_id", "offense_personnel", "defense_personnel", "defense_players"])
    pbp = pl.read_parquet(files("pbp", y), columns=["game_id", "play_id", "defteam", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "drive", "qb_dropback", "qb_kneel", "qb_spike", "two_point_attempt", "pass_attempt", "sack", "qb_hit", "epa", "shotgun"]).sort("game_id", "play_id")
    pbp = pbp.with_columns(n_in_drive=pl.col("play_id").cum_count().over("game_id", "drive") - 1, before=pl.col("epa").shift().over("game_id", "drive"))
    ros = pl.read_parquet(files("rosters", y), columns=["gsis_id", "position", "depth_chart_position"]).drop_nulls("gsis_id").sort("gsis_id", "depth_chart_position").unique("gsis_id", keep="first", maintain_order=True)
    val = pl.read_parquet(f"{D}/outputs/voe/dbad2fdd4a5d4363808b90ba7ce8955f/history.parquet").filter((pl.col("job") == "rush") & (pl.col("season") == y - 1)).select("gsis_id", "value")
    front = ros.filter(pl.col("depth_chart_position").is_in(["DT", "NT", "DE", "OLB", "EDGE"])).select("gsis_id")
    floor = val.join(front, on="gsis_id")["value"].quantile(0.25, "nearest")
    x = pbp.filter((pl.col("qb_dropback") == 1) & (pl.col("qb_kneel") == 0) & (pl.col("qb_spike") == 0) & (pl.col("two_point_attempt") == 0) & pl.col("down").is_not_null() & pl.col("epa").is_not_null())
    x = x.join(part.rename({"nflverse_game_id": "game_id"}).with_columns(pl.col("play_id").cast(pbp.schema["play_id"])), on=["game_id", "play_id"]).filter((pl.col("defense_players") != "") & (pl.col("defense_personnel") != ""))
    on = x.select("game_id", "play_id", gsis_id=pl.col("defense_players").str.split(";")).explode("gsis_id")
    rush = on.join(front, on="gsis_id").join(val, on="gsis_id", how="left").group_by("game_id", "play_id").agg(rating=pl.col("value").fill_null(floor).mean())
    dbs = on.join(ros.filter(pl.col("position") == "DB"), on="gsis_id").sort("gsis_id").group_by("game_id", "play_id", maintain_order=True).agg(backs=pl.col("gsis_id"))
    rows.append(x.join(rush, on=["game_id", "play_id"]).join(dbs, on=["game_id", "play_id"]).with_columns(season=pl.lit(y), backs=pl.col("backs").list.join(",")))
d = pl.concat(rows, how="vertical_relaxed")


def tally(s, names):
    return float(sum(int(k) for k, p in re.findall(r"(\d+) ([A-Z]+)", s or "") if p in names))


groups = {"rb": ("RB", "FB"), "te": ("TE",), "wr": ("WR",), "dl": ("DL", "DE", "DT", "NT"), "lb": ("LB", "ILB", "OLB", "MLB"), "bk": ("DB", "CB", "FS", "SS", "S")}
for k, names in groups.items():
    col = "offense_personnel" if k in ("rb", "te", "wr") else "defense_personnel"
    d = d.with_columns(pl.col(col).map_elements(lambda s, n=names: tally(s, n), return_dtype=pl.Float64).alias(k))
d = d.with_columns(off=pl.format("{}{}{}", "rb", "te", "wr"), pkg=pl.format("{}{}{}", "dl", "lb", "bk"))
dum = []
for col, k in (("off", 8), ("pkg", 15)):
    top = d[col].value_counts(sort=True).head(k)[col].to_list()
    dum += [(pl.col(col) == v).cast(pl.Float64).alias(f"{col}{i}") for i, v in enumerate(top[1:])]
    dum.append((~pl.col(col).is_in(top)).cast(pl.Float64).alias(f"{col}_rest"))
base = [(pl.col("down") == 2).cast(pl.Float64).alias("d2"), (pl.col("down") == 3).cast(pl.Float64).alias("d3"), (pl.col("down") == 4).cast(pl.Float64).alias("d4"), pl.col("ydstogo").cast(pl.Float64).clip(0, 20).alias("tg"), ((pl.col("down") == 3) & (pl.col("ydstogo") >= 6)).cast(pl.Float64).alias("tl"), (pl.col("yardline_100") / 50).alias("yl"), ((pl.col("yardline_100") / 50) ** 2).alias("yl2"), (pl.col("score_differential").fill_null(0) / 10).alias("sc"), (pl.col("game_seconds_remaining").fill_null(0) / 900).alias("cl"), pl.col("n_in_drive").cast(pl.Float64).clip(0, 15).alias("dn")]
d = d.with_columns(*base, *dum)
C = [e.meta.output_name() for e in base + dum]


def run(sub, y, U=None, drop=()):
    s = sub.drop_nulls(y)
    key = ["game_id", "defteam", "backs"]
    s = s.with_columns(x=-pl.col("rating"))
    cols = ["x", y, *[c for c in C if c not in drop]]
    s = s.with_columns([(pl.col(c).cast(pl.Float64) - pl.col(c).cast(pl.Float64).mean().over(key)).alias(f"_{c}") for c in cols])
    X = s.select([f"_{c}" for c in cols if c != y]).to_numpy()
    Y = s[f"_{y}"].to_numpy()
    if U is None:
        Z = X[:, 1:]
        r = X[:, 0] - Z @ np.linalg.lstsq(Z, X[:, 0], rcond=1e-10)[0]
        U = 2 * r.std()
    X = X.copy()
    X[:, 0] /= U
    A = np.linalg.pinv(X.T @ X, rcond=1e-12, hermitian=True)
    b = A @ (X.T @ Y)
    e = Y - X @ b
    inf = (X @ A[:, 0]) * e
    se = []
    for k in (s["game_id"].to_numpy(), s.select(pl.format("{}{}", "season", "defteam")).to_series().to_numpy()):
        _, ix = np.unique(k, return_inverse=True)
        se.append(np.sqrt((np.bincount(ix, inf) ** 2).sum()))
    print(f"{y:12s} per U {b[0]:+.5f}  (90% cluster only {b[0] - 1.645 * max(se):+.5f} to {b[0] + 1.645 * max(se):+.5f})  plays {len(Y)}  U {U:.5f}")
    return U


d = d.with_columns(hs=((pl.col("sack") == 1) | (pl.col("qb_hit") == 1)).cast(pl.Float64))
U = run(d, "hs")
run(d.filter((pl.col("pass_attempt") == 1) & (pl.col("sack") == 0)), "epa", U)
run(d, "epa", U)
run(d, "shotgun", U)
run(d, "before", U)

# Part 3 from nflverse's weekly team stats, an independent source
w = pl.concat([pl.read_parquet(glob.glob(f"{N}/team_stats/season={y}/*.parquet")[0], columns=["season", "season_type", "opponent_team", "game_id", "attempts", "completions", "passing_yards", "passing_tds", "passing_interceptions", "sacks_suffered", "sack_yards_lost"]) for y in range(1999, 2025)], how="vertical_relaxed").filter((pl.col("season_type") == "REG") & pl.col("opponent_team").is_not_null())
t = w.group_by("season", "opponent_team").agg(g=pl.len(), att=pl.col("attempts").sum(), comp=pl.col("completions").sum(), yds=pl.col("passing_yards").sum(), td=pl.col("passing_tds").sum(), it=pl.col("passing_interceptions").sum(), sk=pl.col("sacks_suffered").sum(), sy=pl.col("sack_yards_lost").sum().abs())
t = t.with_columns(net=(pl.col("yds") - pl.col("sy")) / pl.col("g"), sr=pl.col("sk") / (pl.col("sk") + pl.col("att")), cp=pl.col("comp") / pl.col("att"), ig=pl.col("it") / pl.col("g"), tg=pl.col("td") / pl.col("g"))
m = lambda c: pl.col(c).mean().over("season")  # noqa: E731
t = t.with_columns(rn=pl.col("net") - m("net"), top=pl.col("net").rank("ordinal").over("season") <= 10, ts=pl.col("sr").rank("ordinal", descending=True).over("season") <= 10, poor=(pl.col("cp") > m("cp")).cast(pl.Int32) + (pl.col("ig") < m("ig")).cast(pl.Int32) + (pl.col("tg") > m("tg")).cast(pl.Int32),
                   thr=-(pl.col("att") / pl.col("g") - (pl.col("att") / pl.col("g")).mean().over("season")) * (pl.col("yds").sum() / pl.col("att").sum()).over("season"), sck=pl.col("sy") / pl.col("g") - (pl.col("sy") / pl.col("g")).mean().over("season"))
four = [(2021, "CHI"), (2021, "SF"), (2024, "NYG"), (2018, "ARI")]
t = t.with_columns(four=pl.struct("season", "opponent_team").map_elements(lambda s: (s["season"], s["opponent_team"]) in four, return_dtype=pl.Boolean))
tell = t.filter(pl.col("top") & pl.col("ts") & (pl.col("poor") >= 2) & ~pl.col("four"))
print(f"\ntell team-seasons {tell.height} ({tell.filter(pl.col('season') <= 2023).height} with a next season); below average {-tell['rn'].mean():.1f} yards: throws faced {tell['thr'].mean():+.1f}, sacks {tell['sck'].mean():+.1f}")
print(t.filter("four").sort("season").select("season", "opponent_team", "net", "rn", "sr", "cp", "poor", "top", "ts"))
