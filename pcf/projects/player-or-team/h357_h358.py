# ruff: noqa: E501
"""H357 and H358 (rules: H357_H358_RULES.md): runs with an inside tackle on the field against off it."""

import glob
import sys

import numpy as np
import polars as pl

c = pl.col
D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
TFL = ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
KT, KP = ["season", "defteam"], ["game_id", "play_id"]


def load():
    R = pl.read_parquet(D + "interim/voe/plays.parquet").filter(c("season").is_between(2016, 2024) & (c("play_type") == "run")).with_columns(c("season").cast(pl.Int32))
    raw, par = [], []
    for s in range(2016, 2025):
        raw.append(pl.read_parquet(glob.glob(D + f"raw/nflverse/pbp/season={s}/*.parquet")[0], columns=[*KP, "qb_scramble", "shotgun"]).select("game_id", c("play_id").cast(R.schema["play_id"]), c("qb_scramble").cast(pl.Float64), c("shotgun").cast(pl.Float64)))
        par.append(pl.read_parquet(glob.glob(D + f"raw/nflverse/participation/season={s}/*.parquet")[0]).select(game_id="nflverse_game_id", play_id=c("play_id").cast(R.schema["play_id"]), box=c("defenders_in_box").cast(pl.Float64, strict=False)))
    R = R.join(pl.concat(raw), on=KP, how="left").join(pl.concat(par).unique(KP), on=KP, how="left")
    O = pl.read_parquet(D + "interim/voe/on_field.parquet").filter(c("side") == "defense").join(R.select(*KP, *KT), on=KP)
    t = pl.concat([R.select(*KP, gsis_id=k) for k in TFL]).drop_nulls().unique().with_columns(tfl=pl.lit(1.0))
    O = O.join(t, on=[*KP, "gsis_id"], how="left").with_columns(c("tfl").fill_null(0.0))
    sit = [c("down"), c("ydstogo").clip(1, 12) // 2, c("yardline_100") // 20]
    R = R.filter((c("qb_scramble") != 1) & c("box").is_not_null()).with_columns(out=(c("run_gap") == "end").fill_null(False).cast(pl.Float64), mid=((c("run_location") == "middle") | (c("run_gap") == "guard")).fill_null(False).cast(pl.Float64), big=(c("yards_gained") >= 10).cast(pl.Float64), stuff=(c("yards_gained") <= 0).cast(pl.Float64), yds=c("yards_gained").cast(pl.Float64), nobox=pl.concat_str(sit, separator="_"))
    R = R.with_columns(cell=pl.concat_str([c("nobox"), c("box").clip(5, 9)], separator="_")).with_columns(gun=pl.concat_str([c("cell"), c("shotgun")], separator="_"))
    SN = O.group_by("gsis_id", *KT).agg(n=pl.len(), pos=c("position").drop_nulls().mode().sort().first())
    TOT = O.group_by("gsis_id", "season").agg(m=pl.len(), tr=c("tfl").mean()).filter(c("m") >= 200)
    V = pl.read_parquet(D + "interim/war_run_value/values_succ.parquet").filter((c("side") == "d") & (c("reader") == "chosen")).select(gsis_id="pid", season=c("season"), v="value").unique(["gsis_id", "season"]).join(TOT, on=["gsis_id", "season"])
    T = SN.filter(c("pos").is_in(["DT", "NT"]) & (c("n") >= 150) & (c("season") >= 2017)).join(V.select("gsis_id", season=c("season") + 1, v="v", tr="tr"), on=["gsis_id", "season"], how="left")
    pct = lambda k: ((c(k).rank() - 1) / (c(k).count() - 1)).over("season")  # noqa: E731
    return R, O, T.with_columns(pv=pct("v"), pt=pct("tr"))


def rows(R, O, t):
    s = t.select(*KT, star="gsis_id")
    on = O.join(s, left_on=[*KT, "gsis_id"], right_on=[*KT, "star"]).select(*KP, star="gsis_id", on=pl.lit(1.0))
    return R.filter(c("season") >= 2017).join(s, on=KT).join(on, on=[*KP, "star"], how="left").with_columns(c("on").fill_null(0.0))


def diff(d, y, cell="cell"):
    """Change with him on, points: within tackle-season, cells taken out on the runs with him off and on alike."""
    d = d.filter((c("on").sum().over("star", *KT) >= 50) & ((1 - c("on")).sum().over("star", *KT) >= 50))
    g = d.group_by("star", *KT, cell).agg(n1=c("on").sum(), n0=(1 - c("on")).sum(), s1=(c(y) * c("on")).sum(), s0=(c(y) * (1 - c("on"))).sum()).filter((c("n1") > 0) & (c("n0") > 0))
    return g.with_columns(w=c("n1") * c("n0") / (c("n1") + c("n0"))).with_columns(wd=c("w") * (c("s1") / c("n1") - c("s0") / c("n0")), w0=c("w") * c("s0") / c("n0")).group_by(*KT).agg(c("wd").sum(), c("w").sum(), c("w0").sum(), k=c("star").n_unique())


def boot(a, b=None, n=4000, seed=5):
    f = a.select(*KT, "wd", "w", "w0")
    f = f.join(b.select(*KT, xd="wd", xw="w"), on=KT, how="full", coalesce=True).fill_null(0) if b is not None else f.with_columns(xd=pl.lit(0.0), xw=pl.lit(1.0))
    M = f.select("wd", "w", "xd", "xw", "w0").to_numpy()
    W = np.random.default_rng(seed).multinomial(len(M), np.ones(len(M)) / len(M), n) @ M
    s = M.sum(0)
    h = lambda z: 100 * (z[..., 0] / z[..., 1] - z[..., 2] / z[..., 3])  # noqa: E731
    return h(s), *np.quantile(h(W), [0.05, 0.95]), 100 * s[4] / s[1]


def show(lab, a, b=None):
    r = boot(a, b)
    print(f"{lab:46s} {r[0]:+.2f} ({r[1]:+.2f} to {r[2]:+.2f})" + ("" if b is not None else f" | without him {r[3]:.1f} | {a['k'].sum()} tackle-seasons"), flush=True)


def planted(d, y, sizes, big):
    d = d.with_columns(p=c(y).mean().over("cell"))
    p, on, rng = d["p"].to_numpy(), d["on"].to_numpy(), np.random.default_rng(9)
    for z in sizes:
        rs = [boot(diff(d.with_columns(y_=pl.Series((rng.random(len(p)) < p + z / 100 * on).astype(float))), "y_"), n=400, seed=i) for i in range(30)]
        k = ["held" if r[1] > 0 else "failed" if r[2] < big else "unclear" for r in rs]
        print(f"   planted {z:+.1f}: found {np.mean([r[0] for r in rs]):+.2f}", {q: k.count(q) for q in ("held", "failed", "unclear")}, flush=True)


if __name__ == "__main__":
    R, O, T = load()
    if sys.argv[1] == "357":
        best = T.drop_nulls("v").sort("v", descending=True).unique(KT, keep="first")
        other = T.join(best.select(*KT, "gsis_id"), on=[*KT, "gsis_id"], how="anti").sort("n", descending=True).unique(KT, keep="first")
        A, B = rows(R, O, best), rows(R, O, other)
        a, b = diff(A, "out"), diff(B, "out")
        show("H357 DECIDES: runs around the end", a)
        show("the other regular tackle", b)
        show("best less other", a, b)
        show("top-third tackles", diff(rows(R, O, best.filter(c("pv") >= 2 / 3)), "out"))
        show("box not held", diff(A, "out", "nobox"))
        show("shotgun held too", diff(A, "out", "gun"))
        show("up the middle or at guard", diff(A, "mid"))
        planted(A, "out", (0, 1, 2), 1.0)
    else:
        top, rest = T.filter(c("pt") >= 2 / 3), T.filter(c("pt") < 2 / 3)
        A, B = rows(R, O, top), rows(R, O, rest)
        a, b = diff(A, "big"), diff(B, "big")
        show("H358 DECIDES: runs of 10+, gap-shooters", a)
        show("the other two thirds", b)
        show("gap-shooters less the rest", a, b)
        for y, nm in (("stuff", "no gain or a loss"), ("yds", "yards per 100 runs")):
            show(nm, diff(A, y))
            show(nm + ", the rest", diff(B, y))
        show("inside runs only, 10+", diff(A.filter(c("mid") == 1), "big"))
        planted(A, "big", (0, 0.5, 1), 0.5)
