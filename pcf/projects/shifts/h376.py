"""H376 by H376_RULES.md: does a lineman's pass rush travel better than his run stopping?
PCF_DATA_DIR=... python projects/shifts/h376.py > projects/shifts/h376.txt"""

import glob
import os

import numpy as np
import polars as pl

D, c = os.environ["PCF_DATA_DIR"], pl.col
SACK = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id"]
SACK += ["qb_hit_1_player_id", "qb_hit_2_player_id"]
TKL = [
    "solo_tackle_1_player_id",
    "solo_tackle_2_player_id",
    "tackle_with_assist_1_player_id",
    "tackle_with_assist_2_player_id",
    "assist_tackle_1_player_id",
    "assist_tackle_2_player_id",
    "tackle_for_loss_1_player_id",
    "tackle_for_loss_2_player_id",
]
PC = ["season", "game_id", "play_id", "defteam", "play_type", "qb_dropback", "qb_scramble"]
PC += ["yards_gained", "qb_kneel", *SACK, *TKL]


def one(pat):
    return glob.glob(f"{D}/raw/**/{pat}", recursive=True)[0]


def load(y):
    b = pl.read_parquet(one(f"pbp/season={y}/*.parquet"), columns=PC).with_columns(
        c("season", "play_id").cast(pl.Int64)
    )
    a = pl.read_parquet(
        one(f"participation/season={y}/*.parquet"),
        columns=["nflverse_game_id", "play_id", "defense_players"],
    ).with_columns(c("play_id").cast(pl.Int64))
    b = b.join(a.rename({"nflverse_game_id": "game_id"}), on=["game_id", "play_id"])
    b = b.with_columns(
        db=c("qb_dropback") == 1,
        run=(c("play_type") == "run") & (c("qb_scramble") == 0) & (c("qb_kneel") == 0),
    ).filter(c("db") | c("run"))
    b = b.with_columns(
        who=pl.when(c("db"))
        .then(pl.concat_list(SACK))
        .when(c("yards_gained") <= 2)
        .then(pl.concat_list(TKL))
    )
    x = b.select("season", "defteam", "db", "who", c("defense_players").str.split(";").alias("p"))
    x = x.explode("p").with_columns(hit=c("who").list.contains(c("p")).fill_null(False))
    g = x.group_by("season", "p", "defteam").agg(
        ps=c("db").sum(),
        rs=(~c("db")).sum(),
        ph=(c("hit") & c("db")).sum(),
        rh=(c("hit") & ~c("db")).sum(),
    )
    r = pl.read_parquet(
        one(f"rosters/season={y}/*.parquet")
        if glob.glob(f"{D}/raw/nflverse/rosters/season={y}/*")
        else one(f"*roster*/season={y}/*.parquet"),
        columns=["gsis_id", "depth_chart_position"],
    )
    d = c("depth_chart_position")
    r = r.with_columns(
        g=pl.when(d.is_in(["DT", "NT"]))
        .then(pl.lit("interior"))
        .when(d.is_in(["DE", "OLB", "EDGE"]))
        .then(pl.lit("edge"))
    )
    r = r.drop_nulls().sort("gsis_id", "g").unique("gsis_id", keep="first", maintain_order=True)
    g = g.with_columns(n=c("ps") + c("rs")).sort("n", descending=True)
    t = g.group_by("season", "p", maintain_order=True).agg(
        c("defteam").first(), c("ps", "rs", "ph", "rh").sum()
    )
    return t.join(r.select(c("gsis_id").alias("p"), "g"), on="p")


m = pl.concat([load(y) for y in range(2016, 2025)])
m = m.filter((c("ps") >= 100) & (c("rs") >= 100)).with_columns(
    P=c("ph") / c("ps"), R=c("rh") / c("rs")
)
m = m.with_columns(c(k) - c(k).mean().over("season", "g") for k in ("P", "R"))


def pairs(m, cols):
    n = m.select(
        c("season") - 1, "p", c("defteam").alias("t2"), *[c(k).alias(k + "2") for k in cols]
    )
    return (
        m.join(n, on=["season", "p"]).with_columns(mv=c("defteam") != c("t2")).sort("p", "season")
    )


def slope(x, y, w):
    mx, my = (w * x).sum() / w.sum(), (w * y).sum() / w.sum()
    return (w * (x - mx) * (y - my)).sum() / (w * (x - mx) ** 2).sum()


def kept(j, w, mv, y=None):
    out = []
    for k in ("P", "R"):
        x, z = j[k].to_numpy(), (j[k + "2"].to_numpy() if y is None else y[k])
        out.append(slope(x[mv], z[mv], w[mv]) / slope(x[~mv], z[~mv], w[~mv]))
    return out


def boot(j, mv, B, seed, y=None):
    ids = np.unique(j["p"].to_numpy(), return_inverse=True)[1]
    rng, n = np.random.default_rng(seed), ids.max() + 1
    dr = [
        np.subtract(
            *kept(j, np.bincount(rng.integers(0, n, n), minlength=n)[ids].astype(float), mv, y)
        )
        for _ in range(B)
    ]
    return np.quantile(dr, [0.05, 0.95])


def power(j, mv, plants=60):
    """Made-up next seasons: movers keep 95% of pass rush and 60% of run stopping."""
    rng, one_ = np.random.default_rng(11), np.ones(len(j))
    found = 0
    for i in range(plants):
        y = {}
        for k, share in (("P", 0.95), ("R", 0.60)):
            x, z = j[k].to_numpy(), j[k + "2"].to_numpy()
            b = slope(x[~mv], z[~mv], one_[~mv])
            e = z - b * x
            y[k] = np.where(mv, share, 1.0) * b * x + rng.choice(e[~mv] - e[~mv].mean(), len(j))
        found += boot(j, mv, 200, 100 + i, y)[0] > 0
    return found / plants


def show(name, j, seed):
    mv, w = j["mv"].to_numpy(), np.ones(len(j))
    a, b = kept(j, w, mv)
    lo, hi = boot(j, mv, 2000, seed)
    r = {
        (k, s): np.corrcoef(j[k].to_numpy()[q], j[k + "2"].to_numpy()[q])[0, 1]
        for k in ("P", "R")
        for s, q in (("moved", mv), ("stayed", ~mv))
    }
    print(f"{name}: {mv.sum()} moves, {(~mv).sum()} stays")
    print(
        f"  kept share: pass rush {a:.2f}, run stopping {b:.2f}, difference {a - b:+.2f} ({lo:+.2f} to {hi:+.2f})"
    )
    print("  correlation:", {f"{k} {s}": round(float(v), 2) for (k, s), v in r.items()})


if __name__ == "__main__":
    j = pairs(m, ["P", "R"])
    mv = j["mv"].to_numpy()
    print("Planted check, the expected size (95% against 60% kept) found:", power(j, mv))
    show("DECIDES, sacks and hits against short-run tackles", j, 1)
    for g in ("edge", "interior"):
        show(g, j.filter(c("g") == g), 2)
    v = pl.read_parquet(glob.glob(f"{D}/outputs/voe/dbad2fdd*/history.parquet")[0])
    v = v.filter(c("job").is_in(["rush", "run_d"])).select(
        "season", c("gsis_id").alias("p"), "job", "value"
    )
    v = v.with_columns(c("season").cast(pl.Int64)).unique(["season", "p", "job"], keep="first")
    v = v.pivot(on="job", index=["season", "p"], values="value").drop_nulls()
    o = m.drop("P", "R").join(v, on=["season", "p"]).rename({"rush": "P", "run_d": "R"})
    o = o.with_columns(c(k) - c(k).mean().over("season", "g") for k in ("P", "R"))
    show("VOE job values", pairs(o, ["P", "R"]), 3)
