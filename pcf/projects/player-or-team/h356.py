# ruff: noqa: E501
"""H356 (rules: H356_RULES.md): an off-ball linebacker's run stops with his team's best run-defending
tackle on the field against off it."""

import numpy as np
import polars as pl

c = pl.col
D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/"
IDS = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id"]
TFL = ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
need = pl.when(c("down") == 1).then(0.4).when(c("down") == 2).then(0.5).otherwise(1.0) * c("ydstogo")
R = pl.read_parquet(D + "voe/plays.parquet").filter(c("season").is_between(2016, 2024) & (c("play_type") == "run")).with_columns(c("season").cast(pl.Int32))
R = R.with_columns(fail=(c("yards_gained") < need).cast(pl.Float64), cell=pl.concat_str([c("down"), c("ydstogo").clip(1, 12) // 2, c("yardline_100") // 20], separator="_"))
O = pl.read_parquet(D + "voe/on_field.parquet").filter(c("side") == "defense").join(R.select("game_id", "play_id", "season", "defteam", "cell", "fail"), on=["game_id", "play_id"])
K = ["game_id", "play_id", "gsis_id"]
cr = lambda cols: pl.concat([R.select("game_id", "play_id", gsis_id=k) for k in cols]).drop_nulls().unique()  # noqa: E731
O = O.join(cr(IDS + TFL).with_columns(tk=pl.lit(1.0)), on=K, how="left").join(cr(TFL).with_columns(tfl=pl.lit(1.0)), on=K, how="left").with_columns(c("tk", "tfl").fill_null(0.0)).with_columns(stop=c("tk") * c("fail"))
SN = O.group_by("gsis_id", "season", "defteam").agg(n=pl.len(), pos=c("position").drop_nulls().mode().sort().first())
TOT = O.group_by("gsis_id", "season").agg(n=pl.len(), t=c("tfl").sum())
V = pl.read_parquet(D + "war_run_value/values_succ.parquet").filter((c("side") == "d") & (c("reader") == "chosen")).select(gsis_id="pid", season=c("season"), v="value").unique(["gsis_id", "season"])
V = V.join(TOT, on=["gsis_id", "season"]).filter(c("n") >= 200).with_columns(tr=c("t") / c("n"))
T = SN.filter(c("pos").is_in(["DT", "NT"]) & (c("n") >= 150)).rename({"n": "tn"})
T = T.join(V.select("gsis_id", season=c("season") + 1, v="v", tr="tr"), on=["gsis_id", "season"], how="left").with_columns(pct=((c("v").rank() - 1) / (c("v").count() - 1)).over("season"))
KT = ["season", "defteam"]
best = T.drop_nulls("v").sort("v", descending=True).unique(KT, keep="first")
btfl = T.drop_nulls("tr").sort("tr", descending=True).unique(KT, keep="first")
other = T.join(best.select(*KT, "gsis_id"), on=[*KT, "gsis_id"], how="anti").sort("tn", descending=True).unique(KT, keep="first")
LB = O.join(SN.filter(c("pos").is_in(["ILB", "MLB"]) & (c("n") >= 200) & (c("season") >= 2017)).select("gsis_id", *KT), on=["gsis_id", *KT], how="semi")
for y in ("stop", "tk", "tfl", "fail"):
    LB = LB.with_columns((c(y).mean().over("season", "cell")).alias("x_" + y))


def with_on(star, d=LB):
    s = star.select(*KT, star="gsis_id")
    on = O.join(s, on=KT).filter(c("gsis_id") == c("star")).select("game_id", "play_id", on=pl.lit(1.0))
    return d.join(s, on=KT).join(on, on=["game_id", "play_id"], how="left").with_columns(c("on").fill_null(0.0))


def cells(d, y, by=("gsis_id", "season", "defteam"), least=50):
    e = c(y) - c("x_" + y)
    g = d.group_by(*by).agg(n1=c("on").sum(), n0=(1 - c("on")).sum(), a=(e * c("on")).sum(), b=(e * (1 - c("on"))).sum(), r0=(c(y) * (1 - c("on"))).sum())
    return g.filter((c("n1") >= least) & (c("n0") >= least)).with_columns(d=c("a") / c("n1") - c("b") / c("n0"), w=c("n1") * c("n0") / (c("n1") + c("n0")))


def lift(g, n=3000, seed=4):
    k = g.with_columns(cl=pl.concat_str(["season", "defteam"])).group_by("cl").agg(wd=(c("w") * c("d")).sum(), w=c("w").sum(), wr=(c("w") * c("r0") / c("n0")).sum())
    M = k.select("wd", "w", "wr").to_numpy()
    W = np.random.default_rng(seed).multinomial(len(M), np.ones(len(M)) / len(M), n) @ M
    s = M.sum(0)
    q = np.quantile(W[:, 0] / W[:, 2], [0.05, 0.95])
    return 100 * s[0] / s[2], 100 * q[0], 100 * q[1], 100 * s[0] / s[1], 100 * s[2] / s[1], g.height


def show(lab, g):
    r = lift(g)
    print(f"{lab:44s} {r[0]:+.1f}% ({r[1]:+.1f} to {r[2]:+.1f}) | off rate {r[4]:.2f} per 100, change {r[3]:+.2f} | {r[5]} rows", flush=True)


if __name__ == "__main__":
    A = with_on(best)
    main = cells(A, "stop")
    print("tackles picked", best.filter(c("season") >= 2017).height, "team-seasons; linebacker-seasons", main.height, "on-snaps share", round(main["n1"].sum() / (main["n1"].sum() + main["n0"].sum()), 2))
    show("DECIDES: stops, best tackle on", main)
    show("same game only (10+ each way)", cells(A, "stop", ("gsis_id", "season", "defteam", "game_id"), 10))
    show("top-third tackles only", cells(with_on(best.filter(c("pct") >= 2 / 3)), "stop"))
    show("picked by tackles for loss", cells(with_on(btfl), "stop"))
    show("the other regular tackle", cells(with_on(other), "stop"))
    show("all tackles", cells(A, "tk"))
    show("tackles for loss", cells(A, "tfl"))
    show("the whole team's failed runs", cells(A, "fail"))
    # made-up stops on the real snaps
    rng = np.random.default_rng(8)
    x, on = A["x_stop"].to_numpy(), A["on"].to_numpy()
    for L in (0.0, 0.10, 0.20):
        res = []
        for i in range(40):
            f = A.with_columns(stop=pl.Series((rng.random(len(x)) < np.clip(x * (1 + L * on), 0, 1)).astype(float)))
            r = lift(cells(f, "stop"), 400, i)
            res.append((r[0], "held" if r[1] > 0 else "failed" if r[2] < 10 else "unclear"))
        cl = [z[1] for z in res]
        print(f"made up, lift {100 * L:.0f}%: found {np.mean([z[0] for z in res]):+.1f}% | calls", {k: cl.count(k) for k in ("held", "failed", "unclear")})
    for nm, lb, dt, yrs in (("Bolton with Chris Jones", "00-0036621", "00-0032762", range(2021, 2025)), ("Dean with Jalen Carter", "00-0037615", "00-0038386", (2024,))):
        o = O.filter((c("gsis_id") == lb) & c("season").is_in(list(yrs)))
        j = O.filter(c("gsis_id") == dt).select("game_id", "play_id", on=pl.lit(1.0))
        o = o.join(j, on=["game_id", "play_id"], how="left").with_columns(c("on").fill_null(0.0))
        print(nm, o.group_by("on").agg(runs=pl.len(), stops=c("stop").sum(), per100=(100 * c("stop").mean()).round(1), tfl=c("tfl").sum(), failed=(100 * c("fail").mean()).round(1)).sort("on").to_dicts())
