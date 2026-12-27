# ruff: noqa: E501
"""The separate rebuild: own code from the raw files, nothing imported from h382.py or h383.py.
H383 by regression (change dummy, before rate, season-week-position effects); H382 by cell means.
PCF_DATA_DIR=... python projects/war/causal/neighbors/rebuild.py > .../rebuild.txt"""

import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
c = pl.col


def read(kind, years, cols):
    out = []
    for y in years:
        f = glob.glob(f"{D}/{kind}/season={y}/*.parquet")[0]
        out.append(pl.read_parquet(f, columns=cols).with_columns(yr=pl.lit(y)))
    return pl.concat(out, how="vertical_relaxed")


players = pl.read_parquet(glob.glob(f"{D}/players/*.parquet")[0], columns=["gsis_id", "pfr_id", "rookie_season"]).drop_nulls("pfr_id").unique("pfr_id")


def h383(unit):
    sec = unit == "secondary"
    years = range(2018, 2025) if sec else range(2016, 2025)
    side = "defense" if sec else "offense"
    pos = {"CB": "CB", "FS": "S", "SS": "S", "S": "S", "DB": "S"} if sec else {"T": "T", "G": "G", "C": "C"}
    s = read("snap_counts", years, ["game_id", "week", "team", "pfr_player_id", "position", f"{side}_pct", f"{side}_snaps"])
    s = s.filter(c("position").is_in(list(pos))).drop_nulls("pfr_player_id").rename({"pfr_player_id": "p", f"{side}_pct": "sh", f"{side}_snaps": "sn"})
    s = s.with_columns(pos=c("position").replace_strict(pos)).unique(["game_id", "team", "p"], keep="first", maintain_order=True)
    games = s.select("yr", "team", "game_id", "week").unique().sort("yr", "team", "week").with_columns(gn=c("week").cum_count().over("yr", "team").cast(pl.Int64))
    grid = s.select("yr", "team", "p").unique().join(games, on=["yr", "team"])
    grid = grid.join(s.select("team", "game_id", "p", "pos", "sh", "sn"), on=["team", "game_id", "p"], how="left").sort("yr", "team", "p", "gn")
    grid = grid.with_columns(c("sh", "sn").fill_null(0.0), c("pos").forward_fill().backward_fill().over("yr", "team", "p"))
    full = (c("sh") >= 0.7).cast(pl.Int32)
    grid = grid.with_columns(n4=sum(full.shift(i).over("yr", "team", "p").fill_null(0) for i in range(1, 5)), prev=c("sh").shift(1).over("yr", "team", "p"))
    grid = grid.with_columns(reg=(c("n4") >= 3) & (c("gn") >= 4))
    if sec:
        m = read("pfr_week_def", years, ["game_id", "pfr_player_id", "def_targets", "def_yards_allowed"]).select("game_id", p="pfr_player_id", num=c("def_yards_allowed").fill_null(0).cast(pl.Float64), tg=c("def_targets").fill_null(0).cast(pl.Float64))
        grid = grid.join(m.unique(["game_id", "p"]), on=["game_id", "p"], how="left").with_columns(c("num").fill_null(0.0), vol=c("tg").fill_null(0.0))
    else:
        m = read("pbp", years, ["game_id", "penalty", "penalty_player_id", "penalty_team", "posteam"]).filter((c("penalty") == 1) & (c("penalty_team") == c("posteam")))
        m = m.group_by("game_id", gsis_id="penalty_player_id").len().join(players.select("gsis_id", p="pfr_id"), on="gsis_id")
        grid = grid.join(m.select("game_id", "p", num=c("len") * 100.0).unique(["game_id", "p"]), on=["game_id", "p"], how="left").with_columns(c("num").fill_null(0.0), vol=c("sn"))
    out = grid.filter(c("reg") & (c("sh") < 0.3) & (c("prev") >= 0.3))
    new = grid.filter(~c("reg") & (c("gn") >= 4) & (c("sh") >= 0.7))
    key = ["yr", "team", "gn"]
    change = out.join(new.select(*key, n="p"), on=key).select(*key, r="p", n="n")
    change = change.join(players.select(r="pfr_id", rr="rookie_season"), on="r", how="left").join(players.select(n="pfr_id", nr="rookie_season"), on="n", how="left")
    flags = change.group_by(key).agg(rfv=(c("nr") == c("yr")).any() & (c("rr") != c("yr")).any())
    treat = grid.join(flags, on=key).filter(c("reg") & (c("sh") >= 0.5)).select(*key, "p", "pos", "rfv", T=pl.lit(1.0))
    whole = grid.filter(c("reg")).group_by(key).agg(ok=((c("sh") >= 0.7) & (c("prev") >= 0.7)).all()).filter("ok")
    ctrl = grid.join(whole.select(key), on=key).filter(c("reg") & (c("sh") >= 0.5)).select(*key, "p", "pos", rfv=pl.lit(False), T=pl.lit(0.0))
    men = pl.concat([treat, ctrl])
    played = grid.filter(c("sh") > 0).select("yr", "team", "p", "gn", "num", "vol").rename({"gn": "h"})
    x = men.join(played, on=["yr", "team", "p"])
    before = x.filter(c("h") < c("gn")).sort("h").group_by(*key, "p").agg(bn=c("num").tail(4).sum(), bv=c("vol").tail(4).sum(), games=c("h").tail(4).len())
    newg = change.select("yr", "team", "gn", "n").join(grid.filter(c("sh") >= 0.5).select("yr", "team", h="gn", n="p"), on=["yr", "team", "n"]).filter(c("h").is_between(c("gn"), c("gn") + 5)).select(*key, "h").unique()
    after = x.filter(c("h").is_between(c("gn"), c("gn") + 5))
    after = pl.concat([after.filter(c("T") == 0), after.filter(c("T") == 1).join(newg, on=[*key, "h"], how="semi")])
    early = c("h") <= c("gn") + 2
    after = after.group_by(*key, "p").agg(en=c("num").filter(early).sum(), ev=c("vol").filter(early).sum(), ln=c("num").filter(~early).sum(), lv=c("vol").filter(~early).sum())
    z = men.join(before, on=[*key, "p"]).join(after, on=[*key, "p"]).filter((c("games") >= 2) & (c("bv") >= (8 if sec else 1)))
    z = z.with_columns(b=c("bn") / c("bv"))
    print(f"\n## {unit}: {int(z['T'].sum())} changed-unit neighbor records, {int((1 - z['T']).sum())} unchanged")
    for name, sub in (("all new men", z), ("rookie for veteran", z.filter((c("T") == 0) | c("rfv")))):
        for label, data, y, w in (
            ("drop", sub.filter(c("ev") > 0), c("en") / c("ev") - c("b"), c("ev")),
            ("fade", sub.filter((c("ev") > 0) & (c("lv") > 0)), c("en") / c("ev") - c("ln") / c("lv"), c("ev") * c("lv") / (c("ev") + c("lv"))),
        ):
            q = data.with_columns(y=y.cast(pl.Float64), w=w.cast(pl.Float64), b2=c("b") ** 2, fe=pl.struct("yr", "pos", "gn").rank("dense"), cl=pl.concat_str(c("yr").cast(pl.Utf8), "team").rank("dense"))
            vs = ["T", "b", "b2", "y"]
            q = q.with_columns([(c(v) - (c(v) * c("w")).sum().over("fe") / c("w").sum().over("fe")).alias("d" + v) for v in vs])
            W = np.sqrt(q["w"].to_numpy())
            X = q.select("dT", "db", "db2").to_numpy() * W[:, None]
            yy = q["dy"].to_numpy() * W
            A = np.linalg.pinv(X.T @ X)
            beta = A @ (X.T @ yy)
            inf = np.bincount(q["cl"].to_numpy() - 1, (yy - X @ beta) * (X @ A[:, 0]))
            se = np.sqrt((inf**2).sum())
            print(f"{name}, {label}: {beta[0]:+.3f} ({beta[0] - 1.645 * se:+.3f} to {beta[0] + 1.645 * se:+.3f}), {int(q['T'].sum())} changed")


def h382():
    pb = read("pbp", range(2016, 2025), ["game_id", "play_id", "posteam", "play_type", "qb_scramble", "qb_kneel", "down", "ydstogo", "yards_gained", "complete_pass", "air_yards", "receiver_player_id", "xpass"]).with_columns(c("play_id").cast(pl.Int64))
    pa = read("participation", range(2016, 2025), ["nflverse_game_id", "play_id", "offense_formation", "offense_personnel", "offense_players", "defenders_in_box"]).drop("yr").rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Int64))
    wr = read("rosters", range(2016, 2025), ["gsis_id", "position"]).filter(c("position") == "WR").select("yr", p="gsis_id").drop_nulls().unique()
    j = pb.join(pa, on=["game_id", "play_id"]).filter(c("offense_players").str.len_chars() > 0)
    j = j.with_columns(who=c("offense_players").str.split(";"))
    snaps = j.select("yr", p=c("who")).explode("p").group_by("yr", "p").len()
    yd = pb.filter((c("air_yards") >= 20) & (c("complete_pass") == 1)).group_by("yr", p=c("receiver_player_id")).agg(y=c("yards_gained").sum())
    t = wr.join(snaps, on=["yr", "p"], how="left").join(yd, on=["yr", "p"], how="left").with_columns(c("len", "y").fill_null(0)).sort("yr", "p")
    t = t.with_columns(r=c("y").rank("ordinal", descending=True).over("yr"))
    lab = t.filter((c("r") <= 32) | ((c("r") > 48) & (c("len") >= 300))).select((c("yr") + 1).alias("yr"), "p", deep=c("r") <= 32)
    lab = lab.join(wr, on=["yr", "p"]).filter(c("yr") >= 2017)
    jj = j.join(lab.group_by("yr").agg(pool=c("p")), on="yr")
    on = jj.select("yr", "game_id", "play_id", "posteam", p=c("who").list.set_intersection("pool")).explode("p").drop_nulls("p")
    span = on.group_by("yr", "game_id", "posteam", "p").agg(a=c("play_id").min(), z=c("play_id").max()).join(lab, on=["yr", "p"])
    run = j.filter((c("play_type") == "run") & (c("qb_scramble") == 0) & (c("qb_kneel") == 0) & c("down").is_not_null() & c("defenders_in_box").is_not_null())
    pers = c("offense_personnel").fill_null("")
    run = run.with_columns([pers.str.extract(rf"(\d+) {w}\b").fill_null("0").alias(w) for w in ("RB", "FB", "TE", "WR")])
    run = run.with_columns(dist=c("ydstogo").clip(1, 12), box=c("defenders_in_box").cast(pl.Float64), yds=c("yards_gained").cast(pl.Float64).clip(-5, 20), form=c("offense_formation").fill_null("?"))
    x = span.join(run.select("game_id", "posteam", "play_id", "who", "RB", "FB", "TE", "WR", "form", "down", "dist", "xpass", "box", "yds"), on=["game_id", "posteam"]).filter(c("play_id").is_between(c("a"), c("z")))
    x = x.with_columns(on=c("who").list.contains(c("p")))
    cell = ["p", "game_id", "RB", "FB", "TE", "WR", "form"]
    rng = np.random.default_rng(9)
    print(f"\n## H382, run plays: {len(x):,} rows")
    for name, v in (
        ("box, raw cell means", c("box")),
        ("box, less its down-and-distance average", c("box") - c("box").mean().over("yr", "down", "dist")),
        ("box, less down, distance and expected pass rate", c("box") - c("box").mean().over("yr", "down", "dist", (c("xpass") * 20).floor())),
        ("yards, raw cell means", c("yds")),
    ):
        k = x.with_columns(v=v).group_by(*cell, "posteam", "yr", "deep").agg(n1=c("on").sum(), n0=(~c("on")).sum(), m1=c("v").filter(c("on")).mean(), m0=c("v").filter(~c("on")).mean()).filter((c("n1") > 0) & (c("n0") > 0))
        k = k.with_columns(w=c("n1") * c("n0") / (c("n1") + c("n0"))).with_columns(wd=c("w") * (c("m1") - c("m0")))
        g = k.group_by("yr", "posteam", "deep").agg(c("wd").sum(), c("w").sum()).sort("yr", "posteam", "deep")
        ids = g.select(pl.struct("yr", "posteam").rank("dense"))["yr"].to_numpy() - 1
        deep = g["deep"].to_numpy().astype(int)
        M = np.zeros((ids.max() + 1, 4))
        np.add.at(M, (ids, deep), g["wd"].to_numpy())
        np.add.at(M, (ids, deep + 2), g["w"].to_numpy())
        gap = lambda S: S[1] / S[3] - S[0] / S[2]  # noqa: E731
        boot = [gap(M[rng.integers(0, len(M), len(M))].sum(0)) for _ in range(2000)]
        print(f"{name}: {gap(M.sum(0)):+.3f} ({np.quantile(boot, 0.05):+.3f} to {np.quantile(boot, 0.95):+.3f})")


for u in ("secondary", "line"):
    h383(u)
if __name__ == "__main__":
    h382()
