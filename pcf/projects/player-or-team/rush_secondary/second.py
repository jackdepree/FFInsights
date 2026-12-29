# ruff: noqa: E501
"""SECOND LOOK (after part1.py open; moves no verdict), the slot stand-in check, and the 3.5-second description."""
import glob
import os

import numpy as np
import polars as pl
from base import FRONT, VOE, D, OUT, load
from part1 import Z, ZONE, Rush, Sample, controls, frame


def all_play_ratings():
    """Rush rating and drive order for every scrimmage play, runs too, so the play before has one."""
    pbp, par, ros = load()
    s = pbp.filter(pl.col("down").is_not_null() & pl.col("epa").is_not_null()).sort("game_id", "play_id")
    s = s.join(par.select("game_id", "play_id", "defense_players"), on=["game_id", "play_id"]).filter(pl.col("defense_players").str.len_chars() > 0).sort("game_id", "play_id")
    long = s.select("season", "game_id", "play_id", pl.col("defense_players").str.split(";").alias("p")).explode("p").join(ros, on=["season", "p"], how="left").filter(pl.col("depth_chart_position").is_in(FRONT))
    v = pl.read_parquet(VOE, columns=["gsis_id", "season", "job", "value"]).filter(pl.col("job") == "rush").select(pl.col("gsis_id").alias("p"), (pl.col("season").cast(pl.Int64) + 1).alias("season"), "value")
    ids = ros.filter(pl.col("depth_chart_position").is_in(FRONT)).select("p").unique()
    repl = v.join(ids, on="p").group_by("season").agg(r=pl.col("value").quantile(0.25))
    r = long.join(v, on=["season", "p"], how="left").join(repl, on="season").group_by("game_id", "play_id").agg(prev_rating=pl.col("value").fill_null(pl.col("r")).mean())
    s = s.join(r, on=["game_id", "play_id"], how="left").sort("game_id", "play_id")
    return s.with_columns(p_rating=pl.col("prev_rating").shift(1).over("game_id", "drive"), p_epa=pl.col("epa").shift(1).over("game_id", "drive"), p_id=pl.col("play_id").shift(1).over("game_id", "drive")).select("game_id", "play_id", "p_rating", "p_epa")


def second():
    d = frame().join(all_play_ratings(), on=["game_id", "play_id"], how="left", maintain_order="left")
    R = Rush(d)
    rating = R.rating(R.val)
    C = controls(d)
    have = d["p_rating"].is_not_null().to_numpy() & d["p_epa"].is_not_null().to_numpy()
    prev = np.nan_to_num(d["p_rating"].to_numpy())
    pe = np.nan_to_num(d["p_epa"].to_numpy())
    U = 0.00535
    extra = {"base controls": [], "+ rush on the play before": [prev / U], "+ that, the play before's points and shotgun": [prev / U, pe, d["shotgun"].fill_null(0).to_numpy().astype(float)]}
    reads = [("points the play before (zero)", "p_epa", False), ("shotgun (zero)", "shotgun", False), ("points a throw", "epa", True), ("completion over expected", "cpoe", True), ("points a dropback", "epa", False), ("hit or sack", "hs", False)]
    rows = []
    for spec, add in extra.items():
        Cx = np.column_stack([C, *add]) if add else C
        for name, col, throws in reads:
            if (name.startswith("points the play") and spec.endswith("shotgun")) or (name.startswith("shotgun") and spec.endswith("shotgun")):
                continue
            m = have & d[col].is_not_null().to_numpy() & (d["throw"].to_numpy() if throws else True)
            S = Sample(d, Cx, m)
            x = S.resid(-rating[S.idx] / U)
            b, s1, s2 = S.fit(x, S.resid(d[col].cast(pl.Float64).to_numpy()[S.idx]))
            se = max(s1, s2)
            rows.append({"held": spec, "reading": name, "per_U": b, "lo": b - Z * se, "hi": b + Z * se, "plays": len(S.idx)})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/second_look.csv")
    with pl.Config(tbl_rows=30, float_precision=4, fmt_str_lengths=50):
        print(t)


def standin():
    """Does the named nickel corner's work sit in the short middle more than the outside corners'?"""
    dc = []
    for y in range(2021, 2025):
        t = pl.read_parquet(glob.glob(f"{D}/raw/nflverse/depth_charts/season={y}/*.parquet")[0], columns=["season", "week", "game_type", "club_code", "depth_team", "gsis_id", "depth_position"])
        dc.append(t.with_columns(pl.col("season").cast(pl.Int64), pl.col("week").cast(pl.Int64), pl.col("depth_team").cast(pl.Int64, strict=False)))
    dc = pl.concat(dc, how="vertical_relaxed").drop_nulls("gsis_id")
    nick = dc.filter(pl.col("depth_position").is_in(["NCB", "NB"]))
    named = nick.select("season", "week", "club_code").unique()
    role = pl.concat([
        nick.with_columns(role=pl.lit("nickel")),
        dc.filter((pl.col("depth_position").is_in(["LCB", "RCB"])) | ((pl.col("depth_position") == "CB") & (pl.col("depth_team") == 1))).with_columns(role=pl.lit("outside")),
        dc.filter(pl.col("depth_position").is_in(["FS", "SS", "S"]) & (pl.col("depth_team") == 1)).with_columns(role=pl.lit("safety")),
        dc.filter(pl.col("depth_position").is_in(["ILB", "MLB", "LB", "WLB", "SLB", "OLB", "SAM", "WILL", "MIKE"]) & (pl.col("depth_team") == 1)).with_columns(role=pl.lit("linebacker")),
    ]).join(named, on=["season", "week", "club_code"], how="semi")
    order = pl.when(pl.col("role") == "nickel").then(0).when(pl.col("role") == "outside").then(1).when(pl.col("role") == "safety").then(2).otherwise(3)
    role = role.with_columns(o=order).sort("o").unique(["season", "week", "club_code", "gsis_id"], keep="first").select("season", "week", "club_code", "gsis_id", "role")
    sched = pl.concat([pl.read_parquet(glob.glob(f"{D}/raw/nflverse/pbp/season={y}/*.parquet")[0], columns=["game_id", "play_id", "week"]).with_columns(pl.col("play_id", "week").cast(pl.Int64)) for y in range(2021, 2025)])
    d = frame().filter(pl.col("throw") & (pl.col("season") >= 2021) & pl.col("air_yards").is_not_null() & pl.col("pass_location").is_not_null()).join(sched, on=["game_id", "play_id"])
    d = d.with_columns(who=pl.coalesce("pass_defense_1_player_id", "interception_player_id", "solo_tackle_1_player_id", "assist_tackle_1_player_id"), zone=pl.when(ZONE["slot"]).then(pl.lit("short middle")).when(ZONE["outside"]).then(pl.lit("short outside")).when(ZONE["deep"]).then(pl.lit("deep")).otherwise(pl.lit("15-19")))
    d = d.join(named, left_on=["season", "week", "defteam"], right_on=["season", "week", "club_code"], how="semi")
    j = d.drop_nulls("who").join(role, left_on=["season", "week", "defteam", "who"], right_on=["season", "week", "club_code", "gsis_id"], how="left").with_columns(pl.col("role").fill_null("other"))
    print("team-weeks naming a nickel:", named.height, "| throws there:", d.height, "| with a credited man:", j.height)
    t = j.group_by("role", "zone").len().pivot(on="zone", index="role", values="len").fill_null(0)
    t = t.with_columns(total=pl.sum_horizontal(pl.exclude("role"))).with_columns(mid=pl.col("short middle") / pl.col("total"), out=pl.col("short outside") / pl.col("total"), deep_=pl.col("deep") / pl.col("total"))
    t.write_csv(f"{OUT}/standin.csv")
    print(t.sort("role"))
    sm = j.filter(pl.col("zone") == "short middle")
    print("share of credited short-middle throws by role:", sm["role"].value_counts(sort=True).with_columns(pl.col("count") / sm.height).to_dicts())


def long_throws():
    """Description only: throws held 3.5 seconds and more against quicker ones, 5+ DBs, by place."""
    d = frame().filter(pl.col("throw") & (pl.col("dbk") >= 5) & pl.col("time_to_throw").is_not_null() & pl.col("air_yards").is_not_null() & pl.col("pass_location").is_not_null())
    d = d.with_columns(long=(pl.col("time_to_throw") >= 3.5).cast(pl.Float64))
    rows, rng = [], np.random.default_rng(3)
    for z, e in ZONE.items():
        x = d.filter(e)
        for col in ("epa", "cpoe"):
            g = x.drop_nulls(col).group_by("game_id").agg(a=pl.col(col).filter(pl.col("long") == 1).sum(), na=pl.col("long").sum(), b=pl.col(col).filter(pl.col("long") == 0).sum(), nb=(1 - pl.col("long")).sum()).sort("game_id")
            M = g.select("a", "na", "b", "nb").to_numpy()
            gap = lambda s: s[0] / s[1] - s[2] / s[3]  # noqa: E731
            boot = [gap(M[rng.integers(0, len(M), len(M))].sum(0)) for _ in range(1000)]
            t = M.sum(0)
            rows.append({"place": z, "measure": col, "quick": t[2] / t[3], "long": t[0] / t[1], "gap": gap(t), "lo": np.quantile(boot, 0.05), "hi": np.quantile(boot, 0.95), "long_throws": int(t[1]), "quick_throws": int(t[3])})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/long_throws.csv")
    with pl.Config(tbl_cols=-1, float_precision=3):
        print(t)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    second()
    standin()
    long_throws()
