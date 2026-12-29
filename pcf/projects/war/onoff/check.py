# ruff: noqa: E501
"""I1547's deciding numbers again, in separate code (imports neither build.py nor judge.py): the
players on the field from the raw participation strings, gaps with group-bys, man-game fixed
effects with polars, errors clustered by man. `python projects/war/onoff/check.py > .../check.txt`."""

from __future__ import annotations

import os

import numpy as np
import polars as pl

c = pl.col
D = os.environ["PCF_DATA_DIR"]
KEY = ["pid", "game_id"]
FRONT = ["DE", "DT", "NT", "OLB", "EDGE"]
LBS = ["ILB", "MLB", "LB"]
SPEC = {  # job: side, the man, his pool, voe's job
    "rush": ("defense", FRONT, FRONT + LBS, "rush"),
    "receiver": ("offense", ["WR", "TE"], ["WR", "TE"], "receiver"),
    "back": ("offense", ["RB", "HB"], ["RB", "HB", "FB"], "back"),
    "rund": ("defense", FRONT + LBS, FRONT + LBS, "run_d"),
}


def season_tables(y):
    pbp = pl.read_parquet(f"{D}/raw/nflverse/pbp/season={y}/*.parquet").with_columns(c("play_id").cast(pl.Int64))
    pbp = pbp.filter((c("season_type") == "REG") & c("play_type").is_in(["run", "pass"]) & c("down").is_not_null() & (c("qb_kneel") == 0) & (c("qb_spike") == 0) & (c("two_point_attempt").fill_null(0) == 0))
    par = pl.read_parquet(f"{D}/raw/nflverse/participation/season={y}/*.parquet", columns=["nflverse_game_id", "play_id", "offense_players", "defense_players", "offense_personnel", "defense_personnel", "was_pressure"]).with_columns(c("play_id").cast(pl.Int64)).rename({"nflverse_game_id": "game_id"})
    x = pbp.join(par, on=["game_id", "play_id"], how="inner")
    pos = pl.read_parquet(f"{D}/tables/player_play/on_field/season={y}/data.parquet", columns=["game_id", "gsis_id", "position"]).unique(["game_id", "gsis_id"], keep="first", maintain_order=True)
    on = pl.concat([
        x.select("game_id", "play_id", team=c(f"{'pos' if s == 'offense' else 'def'}team"), gsis=c(f"{s}_players").str.split(";"), side=pl.lit(s)).explode("gsis")
        for s in ("offense", "defense")
    ]).filter(c("gsis").str.len_chars() > 0).rename({"gsis": "pid"}).unique(["game_id", "play_id", "pid"])
    on = on.join(pos.rename({"gsis_id": "pid"}), on=["game_id", "pid"], how="left")
    return x, on


def constants(prior):
    db = prior.filter(c("qb_dropback") == 1).with_columns(p=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64))).drop_nulls("p")
    credit = sum(w * db[k].is_not_null().sum() for k, w in [("sack_player_id", 1), ("half_sack_1_player_id", .5), ("half_sack_2_player_id", .5), ("qb_hit_1_player_id", 1), ("qb_hit_2_player_id", 1)])
    run = prior.filter((c("play_type") == "run") & (c("qb_scramble") == 0) & c("epa").is_not_null())
    yds = run["yards_gained"].cast(pl.Float64).clip(-5, 20).to_numpy()
    att = prior.filter((c("pass_attempt") == 1) & (c("sack") == 0)).height
    t = (run["tackle_for_loss_1_player_id"].is_not_null() | run["tackle_for_loss_2_player_id"].is_not_null()).to_numpy()
    return {"ppc": db["p"].sum() / credit, "epp": db.filter(c("p") == 1)["epa"].mean() - db.filter(c("p") == 0)["epa"].mean(),
            "epy": np.polyfit(yds, run["epa"].to_numpy(), 1)[0], "tfl": yds[t].mean() - yds[~t].mean(), "ppa": prior.height / att}  # fmt: skip


def ratings(job, season):
    side, _, _, vj = SPEC[job]
    w = pl.read_parquet(f"{D}/outputs/war/2793e2786d7645f1a76142f18ca3629c/history.parquet").filter((c("season") == season - 1) & (c("side") == side[0]))
    w = w.select(pid="gsis_id", war=c("forward_points") / c("plays"), wn="plays")
    v = pl.read_parquet(f"{D}/outputs/voe/dbad2fdd4a5d4363808b90ba7ce8955f/history.parquet").filter((c("season") == season - 1) & (c("job") == vj))
    v = v.select(pid="gsis_id", voe="points" if job == "receiver" else "value", vn="chances")
    floor = 30 if job == "receiver" else 50
    repl = v.filter(c("vn") >= floor)["voe"].quantile(0.25)
    all_ = w.join(v, on="pid", how="full", coalesce=True)
    good = all_.filter((c("wn") >= 200) & (c("vn") >= floor)).select("pid")
    return all_, good, repl


def build(job, season, x, on, prior_x, prior_on, k):
    side, who, pool, _ = SPEC[job]
    rat, good, repl = ratings(job, season)
    mine = on.filter(c("side") == side)
    men = mine.filter(c("position").is_in(who)).join(good, on="pid", how="semi")
    span = men.group_by("pid", "game_id", "team").agg(a=c("play_id").min(), b=c("play_id").max())
    unit = x.select("game_id", "play_id", team=c("posteam" if side == "offense" else "defteam"))
    g = span.join(unit, on=["game_id", "team"]).filter(c("play_id").is_between(c("a"), c("b")))
    g = g.join(men.select("pid", "game_id", "play_id", was=pl.lit(1)), on=["pid", "game_id", "play_id"], how="left").with_columns(off=c("was").is_null().cast(pl.Float64))
    g = g.filter((c("off").mean().over(KEY) <= 0.5) & (c("off").sum().over(KEY) >= 2))
    mates = g.join(mine.filter(c("position").is_in(pool)).select("game_id", "play_id", m="pid"), on=["game_id", "play_id"]).filter(c("m") != c("pid"))
    n = g.group_by(KEY).agg(n1=c("off").sum(), n0=(1 - c("off")).sum())
    w = mates.group_by(*KEY, "m").agg(a1=c("off").sum(), a0=(1 - c("off")).sum()).join(n, on=KEY)
    w = w.with_columns(w=(c("a1") / c("n1") - c("a0") / c("n0")).clip(0, None)).filter(c("w") > 0)
    w = w.join(rat.select(m="pid", mwar="war", mvoe="voe"), on="m", how="left").with_columns(c("mwar").fill_null(0), c("mvoe").fill_null(repl))
    sub = w.group_by(KEY).agg(swar=(c("w") * c("mwar")).sum() / c("w").sum(), svoe=(c("w") * c("mvoe")).sum() / c("w").sum())
    gap = sub.join(rat.select("pid", "war", "voe"), on="pid").with_columns(dv=c("voe") - c("svoe"), dw=c("war") - c("swar"))
    # his shares the season before
    off_prior = prior_on.filter(c("side") == "offense").select("game_id", "play_id", "pid")
    att = prior_x.filter((c("pass_attempt") == 1) & (c("sack") == 0)).select("game_id", "play_id", r="receiver_player_id")
    run = prior_x.filter((c("play_type") == "run") & (c("qb_scramble") == 0)).select("game_id", "play_id", r="rusher_player_id")
    tg = off_prior.join(att, on=["game_id", "play_id"]).group_by("pid").agg(tg=(c("r") == c("pid")).fill_null(False).mean())
    cr = off_prior.join(run, on=["game_id", "play_id"]).group_by("pid").agg(car=(c("r") == c("pid")).fill_null(False).mean(), ron=pl.len())
    al = off_prior.group_by("pid").agg(al=pl.len())
    gap = gap.join(tg, on="pid", how="left").join(cr, on="pid", how="left").join(al, on="pid", how="left").with_columns(ppr=c("al") / c("ron"))
    gap = gap.with_columns(c("tg", "car", "ppr").fill_null(strategy="mean") if False else [c(z).fill_null(c(z).median()) for z in ("tg", "car", "ppr")])
    if job == "rush":
        gap = gap.with_columns(xv=-c("dv") * k["ppc"], xw=-c("dw") / abs(k["epp"]))
    elif job == "rund":
        gap = gap.with_columns(xv=c("dv") * abs(k["tfl"]), xw=c("dw") / k["epy"])
    elif job == "receiver":
        gap = gap.with_columns(xv=-c("dv") * c("tg"), xw=-c("dw") * k["ppa"])
    else:
        gap = gap.with_columns(xv=-c("dv") * c("car"), xw=-c("dw") * c("ppr") / k["epy"])
    cols = x.with_columns(p=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)))
    if job == "rush":
        cols = cols.filter(c("qb_dropback") == 1).with_columns(y=c("p"))
    elif job == "receiver":
        cols = cols.filter((c("pass_attempt") == 1) & (c("sack") == 0)).with_columns(y=c("epa"))
    else:
        cols = cols.filter((c("play_type") == "run") & (c("qb_scramble") == 0)).with_columns(y=c("yards_gained").cast(pl.Float64).clip(-5, 20))
    pk = "offense_personnel" if side == "defense" else "defense_personnel"
    tags = ["RB", "TE", "WR"] if side == "defense" else ["DL", "LB", "DB"]
    cols = cols.select("game_id", "play_id", "y", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining",
                       *[c(pk).str.extract(rf"(\d+) {t}\b").cast(pl.Float64).fill_null(0).alias(f"k{t}") for t in tags]).drop_nulls()  # fmt: skip
    cols = cols.select("game_id", "play_id", "y", d2=(c("down") == 2), d3=(c("down") == 3), d4=(c("down") == 4), dist=c("ydstogo").clip(1, 20),
                       long3=(c("down") == 3) & (c("ydstogo") >= 6), fld=c("yardline_100") / 50, sc=c("score_differential") / 10,
                       clk=c("game_seconds_remaining") / 900, k1=c(f"k{tags[0]}"), k2=c(f"k{tags[1]}"), k3=c(f"k{tags[2]}"))  # fmt: skip
    out = g.select(*KEY, "play_id", "off").join(gap.select(*KEY, "xv", "xw"), on=KEY).join(cols, on=["game_id", "play_id"])
    return out.with_columns(season=pl.lit(season), zv=c("off") * c("xv"), zw=c("off") * c("xw"))


OPEN = {"rush": ["voe", "war"], "receiver": ["voe", "war"], "back": ["war"], "rund": ["war"]}  # passed the planted check in judge.py; the rest stay closed
CTRL = ["d2", "d3", "d4", "dist", "long3", "fld", "sc", "clk", "k1", "k2", "k3"]


def fit(d, zs):
    d = d.filter((c("off").max().over(KEY) == 1) & (c("off").min().over(KEY) == 0))
    cols = [*zs, "off", *CTRL, "y"]
    d = d.with_columns([c(z).cast(pl.Float64) for z in cols]).with_columns([(c(z) - c(z).mean().over(KEY)).alias(z) for z in cols])
    X = d.select(*zs, "off", *CTRL).to_numpy()
    y = d["y"].to_numpy()
    A = np.linalg.pinv(X.T @ X)
    b = A @ X.T @ y
    U = X * (y - X @ b)[:, None]
    _, man = np.unique(d["pid"].to_numpy(), return_inverse=True)
    S = np.column_stack([np.bincount(man, U[:, j]) for j in range(X.shape[1])])
    V = A @ (S.T @ S) @ A
    return b[: len(zs)], np.sqrt(np.diag(V))[: len(zs)], d.height, d


def main():
    store = {j: [] for j in SPEC}
    prior_x, prior_on = [], []
    last = None
    for y in range(2016, 2025):
        x, on = season_tables(y)
        x = x.select("game_id", "play_id", "season_type", "play_type", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "qb_dropback", "qb_scramble", "pass_attempt", "sack", "epa", "yards_gained", "posteam", "defteam", "was_pressure", "offense_personnel", "defense_personnel", "receiver_player_id", "rusher_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id")
        if y >= 2018:
            k = constants(pl.concat(prior_x, how="vertical_relaxed"))
            for job in SPEC:
                store[job].append(build(job, y, x, on, *last, k))
        prior_x.append(x)
        prior_on.append(on.select("game_id", "play_id", "pid", "side"))
        last = (x, prior_on[-1])
        print("read", y, flush=True)
    for job, parts in store.items():
        d = pl.concat(parts)
        for m, z in (("voe", "zv"), ("war", "zw")):
            if m not in OPEN[job]:
                continue
            b, se, n, used = fit(d, [z])
            sd = used.group_by(KEY).agg(c(z.replace("z", "x")).first())[z.replace("z", "x")].std()
            print(f"{job} {m}: slope {b[0]:+.3f} (90% {b[0] - 1.645 * se[0]:+.3f} to {b[0] + 1.645 * se[0]:+.3f}), per spread {b[0] * sd:+.4f}, rows {n}")
        x = used.group_by(KEY).agg(c("xw").first())
        q = np.quantile(np.abs(x["xw"].to_numpy()), [0.5, 0.9, 0.99, 1.0])
        print(f"{job} WAR converted gap, size at median, 90th, 99th, max: {np.round(q, 4).tolist()}")
        if len(OPEN[job]) < 2:
            continue
        b, se, _, used = fit(d, ["zv", "zw"])
        sds = used.group_by(KEY).agg(c("xv").first(), c("xw").first())
        for i, (m, col) in enumerate((("voe", "xv"), ("war", "xw"))):
            s = sds[col].std()
            print(f"{job} both, {m}: per spread {b[i] * s:+.4f} (90% {(b[i] - 1.645 * se[i]) * s:+.4f} to {(b[i] + 1.645 * se[i]) * s:+.4f})")


if __name__ == "__main__":
    main()
