# ruff: noqa: E501
"""H372 to H375 by TEST_PLAN.md's rules. PCF_DATA_DIR=... python projects/shifts/first_look.py > projects/shifts/first_look.txt"""
import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"]
Y = range(2016, 2025)
one = lambda pat: glob.glob(f"{D}/raw/**/{pat}", recursive=True)  # noqa: E731
CR = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
PC = ["season", "game_id", "play_id", "posteam", "defteam", "down", "ydstogo", "score_differential", "game_seconds_remaining", "yardline_100", "play_type", "qb_dropback", "qb_scramble", "no_huddle", "run_location", "run_gap", "yards_gained", "xpass", "qb_kneel", "qb_spike", *CR]
i64 = pl.col("season", "play_id").cast(pl.Int64)
pbp = pl.concat([pl.read_parquet(f, columns=PC).with_columns(i64) for y in range(2015, 2025) for f in one(f"pbp/season={y}/*.parquet")[:1]], how="vertical_relaxed")
par = pl.concat([pl.read_parquet(f, columns=["nflverse_game_id", "play_id", "offense_personnel", "defense_players", "number_of_pass_rushers", "time_to_throw", "was_pressure"]).with_columns(pl.col("play_id").cast(pl.Int64)) for y in Y for f in one(f"participation/season={y}/*.parquet")[:1]], how="vertical_relaxed").rename({"nflverse_game_id": "game_id"})
ros = pl.concat([pl.read_parquet(f, columns=["season", "gsis_id", "depth_chart_position", "weight"]).with_columns(pl.col("season").cast(pl.Int64), pl.col("weight").cast(pl.Float64, strict=False)) for f in one("*roster*/season=*/*.parquet") if any(f"season={y}" in f for y in Y)], how="vertical_relaxed").drop_nulls("gsis_id").sort("season", "gsis_id").unique(["season", "gsis_id"], keep="first", maintain_order=True)
g = pl.when(pl.col("depth_chart_position").is_in(["DT", "NT"])).then(pl.lit("interior")).when(pl.col("depth_chart_position").is_in(["DE", "OLB", "EDGE"])).then(pl.lit("edge"))
prod = pl.concat([pbp.select("season", pl.col(c).alias("p")) for c in CR]).drop_nulls("p").group_by("season", "p").agg(pl.len().alias("n")).with_columns(pl.col("season") + 1)
base = pbp.filter(pl.col("season").is_in(list(Y)) & pl.col("play_type").is_in(["run", "pass"]) & (pl.col("qb_kneel") == 0) & (pl.col("qb_spike") == 0) & pl.col("down").is_not_null() & pl.col("xpass").is_not_null()).join(par, on=["game_id", "play_id"]).filter(pl.col("defense_players").str.len_chars() > 0)
long = base.select("season", "game_id", "play_id", "defteam", pl.col("defense_players").str.split(";").alias("p")).explode("p")
busy = long.group_by("season", "p").len("snaps").with_columns(pl.col("season") + 1)
men = ros.rename({"gsis_id": "p"}).with_columns(g.alias("g")).drop_nulls("g").join(prod, on=["season", "p"], how="left").join(busy, on=["season", "p"], how="left").with_columns(pl.col("n", "snaps").fill_null(0))
men = men.with_columns(star=pl.col("n").rank("ordinal", descending=True).over("season", "g") <= 40, r=pl.col("snaps").rank("ordinal", descending=True).over("season", "g")).with_columns(anchor=(pl.col("g") == "interior") & (pl.col("r") <= 64) & (pl.col("snaps") > 0) & (pl.col("weight") >= 315)).select("season", "p", "g", "star", "anchor")
on = long.join(men, on=["season", "p"])
span = on.group_by("season", "game_id", "defteam", "p", "g", "star", "anchor").agg(pl.col("play_id").min().alias("a"), pl.col("play_id").max().alias("b"))
inside = ((pl.col("run_location") == "middle") | (pl.col("run_gap") == "guard")).fill_null(False).cast(float)
pers = pl.col("offense_personnel").fill_null("")
F = base.select("game_id", "play_id", "defteam", "down", pl.col("qb_dropback").alias("db"), ((pl.col("play_type") == "run") & (pl.col("qb_scramble") == 0)).cast(float).alias("run"), inside.alias("inside"), pl.col("no_huddle").cast(float).alias("nohud"), pl.col("was_pressure").cast(float).alias("press"), pl.col("time_to_throw").cast(float).clip(0, 8).alias("ttt"), (pl.col("number_of_pass_rushers") >= 5).cast(float).alias("blitz"), pl.col("yards_gained").cast(float).clip(-5, 20).alias("yds"),
                pl.col("xpass").cast(float).alias("c1"), (pl.col("xpass") ** 2).cast(float).alias("c2"), (pl.col("down") == 2).cast(float).alias("c3"), (pl.col("down") == 3).cast(float).alias("c4"), (pl.col("down") == 4).cast(float).alias("c5"), pl.col("ydstogo").cast(float).clip(0, 20).alias("c6"), ((pl.col("down") == 3) & (pl.col("ydstogo") >= 6)).cast(float).alias("c7"), (pl.col("score_differential").fill_null(0).cast(float) / 10).alias("c8"), (pl.col("game_seconds_remaining").fill_null(0).cast(float) / 900).alias("c9"), (pl.col("yardline_100").cast(float) / 50).alias("c10"),
                pers.str.contains("1 RB, 1 TE").cast(float).alias("c11"), pers.str.contains("1 RB, 2 TE").cast(float).alias("c12"), pers.str.contains("2 RB").cast(float).alias("c13"), pers.str.contains("1 RB, 0 TE").cast(float).alias("c14"))
d = span.join(F, on=["game_id", "defteam"]).filter(pl.col("play_id").is_between(pl.col("a"), pl.col("b"))).join(on.select("game_id", "play_id", "p", pl.lit(0.0).alias("t")), on=["game_id", "play_id", "p"], how="left").with_columns(t=pl.col("t").fill_null(1.0), k=pl.concat_str("p", "game_id")).sort("k", "play_id")
d = d.filter(pl.col("t").mean().over("k").is_between(0.10, 0.60)).with_columns(lag=pl.col("t").shift(1).over("k")).with_columns(first=(pl.col("t") == 1) & (pl.col("lag") == 0))
CC = [f"c{i}" for i in range(1, 15)]


def fit(x, y, lab, t="t", plant=0.0, lbl=None):
    """Own gap of labelled men, and that minus the others' gap: estimate, by-game influence."""
    x = x.drop_nulls([y, t]).with_columns(s=pl.col(lab).cast(float) if lbl is None else pl.col("p").replace_strict(lbl, default=0.0, return_dtype=pl.Float64))
    x = x.with_columns(ts=pl.col(t) * pl.col("s"), to=pl.col(t) * (1 - pl.col("s"))).with_columns(yy=pl.col(y) + plant * pl.col("ts"))
    v = ["ts", "to", "yy", *CC]
    M = x.select([pl.col(c) - pl.col(c).mean().over("k") for c in v]).to_numpy()
    X, Yv = np.delete(M, 2, 1), M[:, 2]
    A = np.linalg.pinv(X.T @ X)
    b = A @ (X.T @ Yv)
    inf = (X * (Yv - X @ b)[:, None]) @ A[:, :2]
    gid = x["game_id"].to_numpy()
    u, ix = np.unique(gid, return_inverse=True)
    G = np.column_stack([np.bincount(ix, inf[:, j]) for j in (0, 1)])
    return {"own": b[0], "other": b[1], "extra": b[0] - b[1], "io": dict(zip(u, G[:, 0], strict=True)), "ie": dict(zip(u, G[:, 0] - G[:, 1], strict=True)), "iot": G[:, 1], "sd": x[y].std(), "n": len(x), "lev": x[y].mean()}


se = lambda q: float(np.sqrt((np.array(list(q.values() if isinstance(q, dict) else q)) ** 2).sum()))  # noqa: E731
ci = lambda e, q: f"{e:+.4f} ({e - 1.645 * se(q):+.4f} to {e + 1.645 * se(q):+.4f})"  # noqa: E731
P, R, L8 = pl.col("db") == 1, pl.col("run") == 1, ~pl.col("first")
ed, it = pl.col("g") == "edge", pl.col("g") == "interior"
rng = np.random.default_rng(7)


def seasons(x, y, lab, t="t"):
    return [fit(x.filter(pl.col("season") == s), y, lab, t)["extra"] for s in Y]


def shuf(x, y, lab, t="t"):
    m = x.select("p", lab).unique("p").sort("p")
    out = []
    for _ in range(19):
        out.append(fit(x, y, lab, t, lbl=dict(zip(m["p"].to_list(), rng.permutation(m[lab].cast(float).to_numpy()).tolist(), strict=True)))["extra"])
    return out


if __name__ == "__main__":
    print(f"{d['k'].n_unique():,} man-games; star man-games {d.filter('star')['k'].n_unique():,}; anchor man-games {d.filter('anchor')['k'].n_unique():,}; off share stars {d.filter('star')['t'].mean():.2f}, others {d.filter(~pl.col('star'))['t'].mean():.2f}\n")
    T = [("run called", "run", L8, 1), ("inside, of runs", "inside", R & L8, 1), ("no-huddle", "nohud", L8, 1), ("pressure", "press", P, -1), ("seconds to throw", "ttt", P, 1), ("five or more rushers", "blitz", P, 1), ("yards a run", "yds", R, 1)]
    plant = {"run": 0.03, "inside": 0.03, "nohud": 0.02, "press": -0.03, "ttt": 0.05, "blitz": 0.03, "yds": 0.2}
    keep = {}
    print("| Men | Change | Level | Star's own gap | Ordinary man's gap | Star minus ordinary | Seasons right | Beats shuffled | Planted, found |\n|---|---|---|---|---|---|---|---|---|")
    for lab, who in (("all stars", pl.lit(True)), ("edge", ed), ("interior", it)):
        for name, y, f, sg in T:
            x = d.filter(who & f)
            q = fit(x, y, "star")
            keep[lab, y] = q
            sh = shuf(x, y, "star") if lab == "all stars" else []
            pt = fit(x, y, "star", plant=plant[y])["extra"] - q["extra"]
            print(f"| {lab} | {name} | {q['lev']:.3f} | {ci(q['own'], q['io'])} | {ci(q['other'], q['iot'])} | {ci(q['extra'], q['ie'])} | {sum(sg * v > 0 for v in seasons(x, y, 'star'))} of 9 | {f'{sum(sg * q['extra'] > sg * v for v in sh)} of 19' if sh else ''} | {pt:+.3f} |")
    print("\nCalls, sorted by the play before (the gate), star minus ordinary, all stars:")
    for name, y, f in (("run called", "run", pl.lit(True)), ("inside, of runs", "inside", R), ("no-huddle", "nohud", pl.lit(True))):
        q = fit(d.filter(f), y, "star", t="lag")
        print(f"- {name}: {ci(q['extra'], q['ie'])}")
    print("\nH372, changes in units of their own spread (star minus ordinary, signed the way the hunch says):")
    z = {n: (sg * keep['all stars', y]["extra"] / keep['all stars', y]["sd"], {k: sg * v / keep['all stars', y]["sd"] for k, v in keep['all stars', y]["ie"].items()}) for n, y, sg in (("calls", "run", 1), ("rush", "press", -1), ("run", "yds", 1))}
    for n in z:
        print(f"- {n}: {ci(*z[n])}")
    for a, b in (("calls", "rush"), ("rush", "run")):
        print(f"- {a} minus {b}: {ci(z[a][0] - z[b][0], {k: z[a][1].get(k, 0) - z[b][1].get(k, 0) for k in set(z[a][1]) | set(z[b][1])})}")
    x = d.filter(it & R)
    q = fit(x, "yds", "anchor")
    print(f"\nH375 anchors, yards a run: own {ci(q['own'], q['io'])}; other interior men {ci(q['other'], q['iot'])}; anchor minus other {ci(q['extra'], q['ie'])}; seasons right {sum(v > 0 for v in seasons(x, 'yds', 'anchor'))} of 9; beats {sum(q['extra'] > v for v in shuf(x, 'yds', 'anchor'))} of 19")
    q = fit(x.with_columns(all=pl.lit(True)), "yds", "all")
    print(f"I1268 any interior man off, yards a run: {ci(q['own'], q['io'])}")
