# ruff: noqa: E501
"""H359 and H360 (rules: H359_H360_RULES.md): off-ball linebackers' run stops by how many are in the box."""

import glob
import sys

import numpy as np
import polars as pl

c = pl.col
D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
KP, KT = ["game_id", "play_id"], ["season", "defteam"]
SOLO = ["solo_tackle_1_player_id", "solo_tackle_2_player_id"]
AST = ["assist_tackle_1_player_id", "assist_tackle_2_player_id"]
TFL = ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
need = pl.when(c("down") == 1).then(0.4).when(c("down") == 2).then(0.5).otherwise(1.0) * c("ydstogo")


def load():
    R = pl.read_parquet(D + "interim/voe/plays.parquet").filter(c("season").is_between(2016, 2024) & (c("play_type") == "run")).with_columns(c("season").cast(pl.Int32))
    raw, par = [], []
    for s in range(2016, 2025):
        raw.append(pl.read_parquet(glob.glob(D + f"raw/nflverse/pbp/season={s}/*.parquet")[0], columns=[*KP, "qb_scramble"]).select("game_id", c("play_id").cast(R.schema["play_id"]), c("qb_scramble").cast(pl.Float64)))
        par.append(pl.read_parquet(glob.glob(D + f"raw/nflverse/participation/season={s}/*.parquet")[0]).select(game_id="nflverse_game_id", play_id=c("play_id").cast(R.schema["play_id"]), box=c("defenders_in_box").cast(pl.Float64, strict=False), op=c("offense_personnel").cast(pl.String)))
    R = R.join(pl.concat(raw), on=KP, how="left").join(pl.concat(par).unique(KP), on=KP, how="left").filter((c("qb_scramble") != 1) & c("box").is_not_null())
    num = lambda k: c("op").str.extract(r"(\d+) " + k).cast(pl.Int32).fill_null(0)  # noqa: E731
    R = R.with_columns(fail=(c("yards_gained") < need).cast(pl.Float64), sit=pl.concat_str([c("down"), c("ydstogo").clip(1, 12) // 2, c("yardline_100") // 20], separator="_"), pers=pl.concat_str([num("RB") + num("FB"), num("TE")], separator="_"))
    O = pl.read_parquet(D + "interim/voe/on_field.parquet").filter(c("side") == "defense").join(R.select(*KP, *KT, "sit", "pers", "box", "fail"), on=KP)
    for nm, cols in (("solo", SOLO), ("tk", SOLO + AST + TFL), ("tfl", TFL)):
        t = pl.concat([R.select(*KP, gsis_id=k) for k in cols]).drop_nulls().unique().with_columns(pl.lit(1.0).alias(nm))
        O = O.join(t, on=[*KP, "gsis_id"], how="left").with_columns(c(nm).fill_null(0.0))
    O = O.with_columns(stop=c("tk") * c("fail"), sstop=c("solo") * c("fail"))
    db = O.filter(c("group") == "DB").group_by(KP).agg(dbstop=(c("stop").sum() > 0).cast(pl.Float64))
    SN = O.group_by("gsis_id", *KT).agg(n=pl.len(), pos=c("position").drop_nulls().mode().sort().first())
    L = O.join(SN.filter(c("pos").is_in(["ILB", "MLB"]) & (c("n") >= 200)).select("gsis_id", *KT), on=["gsis_id", *KT], how="semi")
    return L.join(db, on=KP, how="left").with_columns(c("dbstop").fill_null(0.0))


# ---- H359
def seasons(L, y="sstop", z="stop"):
    cell = ["season", "sit", c("box").clip(4, 10)]
    L = L.with_columns(e=c(y) - c(y).mean().over(cell), f=c(z) - c(z).mean().over(cell), light=c("box") <= 6)
    return L, L.group_by("gsis_id", "season").agg(team=c("defteam").mode().sort().first(), n=pl.len(), nl=c("light").sum(), nh=(~c("light")).sum(), f=c("f").mean(), el=c("e").filter(c("light")).mean(), eh=c("e").filter(~c("light")).mean())


def h359(L, draws=50, n=2000, seed=3, quiet=False):
    """Links by drawing the bigger half down to the smaller one's snaps."""
    L, S = seasons(L)
    P = S.filter((c("nl") >= 75) & (c("nh") >= 75)).join(S.select("gsis_id", season=c("season") - 1, nf="f", nel="el", neh="eh", nteam="team"), on=["gsis_id", "season"]).sort("gsis_id", "season").with_row_index("r")
    q = L.join(P.select("gsis_id", "season", "r", m=pl.min_horizontal("nl", "nh")), on=["gsis_id", "season"])
    rng = np.random.default_rng(seed)
    X = np.zeros((draws, 2, P.height))
    for d in range(draws):
        g = q.with_columns(u=pl.Series(rng.random(q.height))).with_columns(k=c("u").rank("ordinal").over("r", "light")).filter(c("k") <= c("m")).group_by("r", "light").agg(c("e").mean()).sort("r")
        X[d, 0], X[d, 1] = g.filter(c("light"))["e"].to_numpy(), g.filter(~c("light"))["e"].to_numpy()
    y, ids = P["nf"].to_numpy(), P["gsis_id"].to_numpy()

    def link(w, t, sel):
        w = w * sel
        x = X * 1.0
        mx, my = (x * w).sum(-1, keepdims=True) / w.sum(), (t * w).sum() / w.sum()
        cv = (w * (x - mx) * (t - my)).sum(-1)
        return (cv / np.sqrt((w * (x - mx) ** 2).sum(-1) * (w * (t - my) ** 2).sum())).mean(0)

    u, inv = np.unique(ids, return_inverse=True)
    W = rng.multinomial(len(u), np.ones(len(u)) / len(u), n)[:, inv]
    out = {}
    al = np.ones(len(y))
    todo = [("all", al, y)] if quiet else [("all", al, y), ("changed teams", (P["team"] != P["nteam"]).to_numpy().astype(float), y)]
    for nm, sel, t in todo:
        s = link(al, t, sel)
        B = np.array([link(w, t, sel) for w in W])
        out[nm] = (s[0], s[1], s[0] - s[1], *np.quantile(B[:, 0] - B[:, 1], [0.05, 0.95]), int(sel.sum()))
    if not quiet:
        for k in ("nel", "neh"):
            t = P[k].fill_nan(None).fill_null(0).to_numpy()
            print("   next season's", "light" if k == "nel" else "heavier", "half: light %+.2f, heavier %+.2f" % tuple(link(al, t, al)))
    return out


# ---- H360
def h360(L, y, hi=8, lo=7, least=40, n=4000, seed=5):
    d = L.filter(c("box").is_in([float(hi), float(lo)])).with_columns(on=(c("box") == hi).cast(pl.Float64))
    k = ["gsis_id", *KT]
    d = d.filter((c("on").sum().over(k) >= least) & ((1 - c("on")).sum().over(k) >= least))
    g = d.group_by(*k, "sit", "pers").agg(n1=c("on").sum(), n0=(1 - c("on")).sum(), s1=(c(y) * c("on")).sum(), s0=(c(y) * (1 - c("on"))).sum()).filter((c("n1") > 0) & (c("n0") > 0)).with_columns(w=c("n1") * c("n0") / (c("n1") + c("n0")))
    t = g.group_by(KT).agg(wd=(c("w") * (c("s1") / c("n1") - c("s0") / c("n0"))).sum(), w0=(c("w") * c("s0") / c("n0")).sum(), w=c("w").sum())
    M = t.select("wd", "w0", "w").to_numpy()
    W = np.random.default_rng(seed).multinomial(len(M), np.ones(len(M)) / len(M), n) @ M
    s = M.sum(0)
    return 100 * s[0] / s[1], *(100 * np.quantile(W[:, 0] / W[:, 1], [0.05, 0.95])), 100 * s[1] / s[2], g.select(k).unique().height


if __name__ == "__main__":
    L, a = load(), sys.argv[1]
    if a == "359":
        print("share of snaps in light boxes", round((L["box"] <= 6).mean(), 2))
        for k, r in h359(L).items():
            print(f"H359 {k}: light {r[0]:+.3f}, heavier {r[1]:+.3f}, difference {r[2]:+.3f} ({r[3]:+.3f} to {r[4]:+.3f}), {r[5]} season pairs", flush=True)
    elif a == "359p":
        rng = np.random.default_rng(int(sys.argv[2]))
        ids = L["gsis_id"].unique().sort()
        base = L.with_columns(ps=c("sstop").mean().over("season", "sit", c("box").clip(4, 10)), pt=(c("stop") - c("sstop")).mean().over("season", "sit", c("box").clip(4, 10)))
        for h in (1.0, 0.0):
            k = []
            for _ in range(8):
                m = base.join(pl.DataFrame({"gsis_id": ids, "sk": np.exp(rng.normal(0, 0.25, len(ids)))}), on="gsis_id").with_columns(m=pl.when(c("box") <= 6).then(c("sk")).otherwise(1 + h * (c("sk") - 1)))
                so = (rng.random(m.height) < (m["ps"] * m["m"]).to_numpy()).astype(float)
                m = m.with_columns(sstop=pl.Series(so), stop=pl.Series(np.maximum(so, rng.random(m.height) < (m["pt"] * m["m"]).to_numpy())))
                r = h359(m.drop("m", "sk", "ps", "pt"), 10, 300, quiet=True)["all"]
                k.append((r[0], r[1], r[2], "held" if r[3] > 0 else "failed" if r[4] < 0.05 else "unclear"))
            print(f"planted, heavier boxes carry {h:.0%} of the skill: light {np.mean([q[0] for q in k]):+.2f}, heavier {np.mean([q[1] for q in k]):+.2f}, difference {np.mean([q[2] for q in k]):+.2f}", [q[3] for q in k], flush=True)
    else:
        for nm, y, hi, lo in (("DECIDES: stops, eight v seven", "stop", 8, 7), ("solo stops", "sstop", 8, 7), ("all tackles", "tk", 8, 7), ("tackles for loss", "tfl", 8, 7), ("stops, seven v six", "stop", 7, 6), ("the whole defense's failed runs", "fail", 8, 7), ("a defensive back makes the stop", "dbstop", 8, 7)):
            r = h360(L, y, hi, lo)
            print(f"H360 {nm:36s} {r[0]:+.1f}% ({r[1]:+.1f} to {r[2]:+.1f}) | base {r[3]:.2f} per 100 | {r[4]} linebacker-seasons", flush=True)
        rng = np.random.default_rng(7)
        m = L.filter(c("box").is_in([7.0, 8.0])).with_columns(p=c("stop").mean().over("sit"))
        p, on = m["p"].to_numpy(), (m["box"] == 8).to_numpy()
        for z in (0, 0.05, 0.10):
            rs = [h360(m.with_columns(stop=pl.Series((rng.random(len(p)) < p * (1 + z * on)).astype(float))), "stop", n=400, seed=i) for i in range(30)]
            k = ["held" if r[1] > 0 else "failed" if r[2] < 5 else "unclear" for r in rs]
            print(f"   planted {z:+.0%}: found {np.mean([r[0] for r in rs]):+.1f}%", {q: k.count(q) for q in ("held", "failed", "unclear")}, flush=True)
