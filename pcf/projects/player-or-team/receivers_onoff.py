# ruff: noqa: E501
"""H361 to H363 and I832 (rules: H361_H363_RULES.md). Parts: gravity | block | war."""

import glob
import sys

import numpy as np
import polars as pl

part = sys.argv[1]
PLACEBO = part == "placebo"
sys.argv = ["x", "x", "x"]
import ideas_rebuild as B  # noqa: E402

c = pl.col
D = B.D_
KP, KT = ["game_id", "play_id"], ["season", "team"]
LOOK = {"00-0034348": "Sutton", "00-0037816": "Doubs", "00-0039075": "Nacua", "00-0036259": "Jennings"}
P = B.P0.with_columns(c("season").cast(pl.Int32), team="posteam")
O = B.ON.filter(c("side") == "offense").select(*KP, "gsis_id", "group", "pass", c("season").cast(pl.Int32), "team")
per, scr = [], []
for s in range(2016, 2025):
    per.append(pl.read_parquet(glob.glob(D + f"raw/nflverse/participation/season={s}/*.parquet")[0]).select(game_id="nflverse_game_id", play_id=c("play_id").cast(P.schema["play_id"]), op=c("offense_personnel").cast(pl.String)))
    scr.append(pl.read_parquet(glob.glob(D + f"raw/nflverse/pbp/season={s}/*.parquet")[0], columns=[*KP, "qb_scramble"]).select("game_id", c("play_id").cast(P.schema["play_id"]), c("qb_scramble").cast(pl.Float64)))
num = lambda k: c("op").str.extract(r"(\d+) " + k).cast(pl.Int32).fill_null(0)  # noqa: E731
P = P.join(pl.concat(per).unique(KP), on=KP, how="left").join(pl.concat(scr), on=KP, how="left").with_columns(sit=pl.concat_str([c("down"), c("ydstogo").clip(1, 12) // 2, c("yardline_100") // 20], separator="_"), pers=pl.concat_str([num("RB") + num("FB"), num("TE")], separator="_"))
G = O.group_by("gsis_id", "season").agg(group=c("group").mode().sort().first())
S = O.group_by("gsis_id", *KT).agg(ps=c("pass").sum(), rs=(1 - c("pass")).sum()).join(G, on=["gsis_id", "season"]).filter(c("group").is_in(["WR", "TE"]))
TG = P.filter((c("pass") == 1) & c("receiver_player_id").is_not_null()).group_by(gsis_id="receiver_player_id", season="season").agg(yds=c("yards_gained").sum(), tg=pl.len(), ad=c("air_yards").mean())
LY = S.group_by("gsis_id", "season", "group").agg(c("ps").sum(), c("rs").sum()).join(TG, on=["gsis_id", "season"], how="left").with_columns(c("yds", "tg").fill_null(0)).filter(c("ps") >= 200)
LY = LY.with_columns(ypr=c("yds") / c("ps"), tps=c("tg") / c("ps"), tilt=c("rs") / c("ps"))
pr = lambda k: ((c(k).rank() - 1) / (c(k).count() - 1)).over("season", "group")  # noqa: E731
LY = LY.with_columns(pypr=((c("ypr").rank() - 1) / (c("ypr").count() - 1)).over("season"), pad=pr("ad"), ptps=pr("tps"), ptilt=pr("tilt")).select("gsis_id", season=c("season") + 1, ypr="ypr", pypr="pypr", pad="pad", ptps="ptps", ptilt="ptilt")
NOW = S.filter((c("ps") >= 150) & (c("season") >= 2017)).join(LY, on=["gsis_id", "season"])


def rows(plays, who):
    """Plays x listed men, on = 1 when the man is on the field."""
    w = who.select(*KT, man="gsis_id")
    on = O.select(*KP, man="gsis_id", on=pl.lit(1.0))
    return plays.join(w, on=KT).join(on, on=[*KP, "man"], how="left").with_columns(c("on").fill_null(0.0), t=pl.concat_str(KT), mk=pl.concat_str(["man", *KT]))


def fe(d, y, keys, least=30):
    """Change with him on; every key taken out by repeated demeaning; clustered by team-season."""
    d = d.filter((c("on").sum().over("mk") >= least) & ((1 - c("on")).sum().over("mk") >= least)).drop_nulls([y, *keys])
    ix = [np.unique(d[k].to_numpy(), return_inverse=True)[1] for k in keys]
    ct = [np.bincount(i) for i in ix]
    v = np.column_stack([d[y].to_numpy(), d["on"].to_numpy()]).astype(float)
    for _ in range(50):
        for i, n in zip(ix, ct, strict=True):
            v -= np.column_stack([np.bincount(i, v[:, q]) / n for q in (0, 1)])[i]
    x = v[:, 1]
    b = (x * v[:, 0]).sum() / (x * x).sum()
    s = np.bincount(np.unique(d["t"].to_numpy(), return_inverse=True)[1], x * (v[:, 0] - b * x))
    se = np.sqrt((s**2).sum()) / (x * x).sum()
    return b, b - 1.645 * se, b + 1.645 * se, d.filter(c("on") == 0)[y].mean(), d["mk"].n_unique(), int((1 - d["on"]).sum())


def show(lab, r):
    print(f"{lab:50s} {r[0]:+.3f} ({r[1]:+.3f} to {r[2]:+.3f}) | without him {r[3]:+.3f} | {r[4]} men-seasons, {r[5]} plays without", flush=True)


def planted(d, keys, lifts, bar):
    rng = np.random.default_rng(4)
    for z in lifts:
        k = []
        for _ in range(12):
            r = fe(d.with_columns(u=rng.random(d.height)).with_columns(yy=c("sresid").gather(pl.int_range(pl.len()).sort_by("u")).over("season") + z * c("on")), "yy", keys)
            k.append((r[0], "held" if r[1] > 0 else "failed" if r[2] < bar else "unclear"))
        print(f"   planted {z:+.2f}: found {np.mean([q[0] for q in k]):+.3f}", {q: [x[1] for x in k].count(q) for q in ("held", "failed", "unclear")}, flush=True)


if part == "gravity":
    T = P.filter((c("pass") == 1) & c("receiver_player_id").is_not_null() & (c("season") >= 2017)).with_columns(cell=pl.concat_str(["season", "sit", "pers"]))
    top = NOW.sort("ypr", descending=True).unique(KT, keep="first")
    nxt = NOW.join(top.select(*KT, "gsis_id"), on=[*KT, "gsis_id"], how="anti").sort("ypr", descending=True).unique(KT, keep="first")
    mk = lambda who, t=T: rows(t, who).filter(c("receiver_player_id") != c("man")).with_columns(tm=pl.concat_str(["mk", "receiver_player_id", c("passer_player_id").fill_null("x")]), mq=pl.concat_str(["mk", c("passer_player_id").fill_null("x")]))  # noqa: E731
    K = ["tm", "cell"]
    A = mk(top)
    show("H361 DECIDES: teammates' points a target", fe(A, "sresid", K))
    show("the next receiver", fe(mk(nxt), "sresid", K))
    show("top-third stars", fe(mk(top.filter(c("pypr") >= 2 / 3)), "sresid", K))
    show("top tenth", fe(mk(top.filter(c("pypr") >= 0.9)), "sresid", K))
    show("teammate not held", fe(A, "sresid", ["mq", "cell"]))
    ru = P.filter((c("pass") == 0) & (c("qb_scramble") != 1) & (c("season") >= 2017)).with_columns(cell=pl.concat_str(["season", "sit", "pers"]))
    show("points a running play", fe(rows(ru, top), "sresid", ["mk", "cell"]))
    planted(A, K, (0, 0.03, 0.06), 0.03)
    sh = T.filter(c("air_yards") < 15)
    w = NOW.filter(c("group") == "WR")
    clr = w.filter((c("pad") >= 2 / 3) & (c("ptps") < 0.5))
    C = mk(clr, sh)
    show("H362 DECIDES: teammates' throws under 15 yards", fe(C, "sresid", K))
    show("other wide receivers", fe(mk(w.join(clr, on=["gsis_id", *KT], how="anti"), sh), "sresid", K))
    show("clear-out men, all teammates' throws", fe(mk(clr), "sresid", K))
    planted(C, K, (0, 0.03, 0.06), 0.03)
    for i in ("00-0034348", "00-0037816"):
        me = NOW.filter(c("gsis_id") == i)
        print(LOOK[i], "clear-out seasons", clr.filter(c("gsis_id") == i)["season"].to_list())
        show("   " + LOOK[i] + ", teammates' points a target", fe(mk(me), "sresid", K, 1))
        show("   " + LOOK[i] + ", their throws under 15", fe(mk(me, sh), "sresid", K, 1))
elif part == "block":
    RU = P.filter((c("pass") == 0) & (c("qb_scramble") != 1) & c("run_gap").is_in(["tackle", "end"])).with_columns(cell=pl.concat_str(["season", "sit", "pers"]), y=c("yards_gained").cast(pl.Float64), big=(c("yards_gained") >= 10).cast(pl.Float64))
    RU = RU.with_columns(e=c("y") - c("y").mean().over("cell"))
    WR = S.filter(c("group") == "WR")
    X = rows(RU, WR)

    def gaps(x, y="e", least=30):
        g = x.group_by("man", *KT).agg(n1=c("on").sum(), n0=(1 - c("on")).sum(), a=(c(y) * c("on")).sum(), b=(c(y) * (1 - c("on"))).sum()).filter((c("n1") >= least) & (c("n0") >= least))
        return g.with_columns(g=c("a") / c("n1") - c("b") / c("n0"), w=c("n1") * c("n0") / (c("n1") + c("n0")))

    def rep(g, n=2000):
        d = g.join(g.select("man", season=c("season") - 1, g2="g", w2="w", team2="team"), on=["man", "season"]).with_columns(ww=2 / (1 / c("w") + 1 / c("w2")))
        u, inv = np.unique(d["man"].to_numpy(), return_inverse=True)

        def r(w, m):
            w, x, y = w[m], d["g"].to_numpy()[m], d["g2"].to_numpy()[m]
            x, y = x - (w * x).sum() / w.sum(), y - (w * y).sum() / w.sum()
            return (w * x * y).sum() / np.sqrt((w * x * x).sum() * (w * y * y).sum())

        W = np.random.default_rng(2).multinomial(len(u), np.ones(len(u)) / len(u), n)[:, inv]
        w0, mv = d["ww"].to_numpy(), (d["team"] != d["team2"]).to_numpy()
        f = lambda m: (r(w0, m), *np.quantile([r(w0 * z, m) for z in W], [0.05, 0.95]), int(m.sum()))  # noqa: E731
        return f(np.ones(len(mv), bool)), f(mv)

    g = gaps(X)
    a, m = rep(g)
    print("H363 DECIDES: the gap repeats %+.3f (%+.3f to %+.3f), %d pairs" % a)
    print("changed teams %+.3f (%+.3f to %+.3f), %d pairs" % m)
    rng = np.random.default_rng(3)
    ids = WR["gsis_id"].unique().sort()
    for sd in (0.0, 0.25, 0.5):
        k = []
        for _ in range(10):
            z = RU.with_columns(u=rng.random(RU.height)).with_columns(e=c("e").gather(pl.int_range(pl.len()).sort_by("u")).over("season"))
            z = rows(z, WR).join(pl.DataFrame({"man": ids, "sk": rng.normal(0, sd, len(ids)) if sd else np.zeros(len(ids))}), on="man").with_columns(e=c("e") + c("sk") * c("on"))
            q = rep(gaps(z), 200)[0]
            k.append((q[0], "held" if q[1] > 0 else "failed" if q[2] < 0.1 else "unclear"))
        print(f"   planted skill, spread {sd} yards: repeats {np.mean([q[0] for q in k]):+.3f}", [q[1] for q in k], flush=True)
    w = NOW.filter(c("group") == "WR")
    for lab, who in (("coaches' blockers (top third run snaps)", w.filter(c("ptilt") >= 2 / 3)), ("the other two thirds", w.filter(c("ptilt") < 2 / 3))):
        x = rows(RU.filter(c("season") >= 2017), who)
        show(lab + ", yards", fe(x, "y", ["mk", "cell"]))
        show(lab + ", 10+", fe(x, "big", ["mk", "cell"]))
    for i in ("00-0039075", "00-0036259"):
        print(LOOK[i], "last season's run-snap rank", w.filter(c("gsis_id") == i).select("season", c("ptilt").round(2)).to_dicts())
        show("   yards on outside runs", fe(X.filter(c("man") == i), "y", ["mk", "cell"], 1))
        z = X.filter(c("man") == i).group_by("on").agg(pl.len(), c("y").mean().round(2), big=(100 * c("big").mean()).round(1)).sort("on")
        print("   raw", z.to_dicts())
else:  # war, placebo
    from pcf.core.seal import seal
    from pcf.experts.war import data as WD
    from pcf.experts.war import gate as K_
    from pcf.experts.war import project as PR
    from pcf.experts.war import ratings as R

    seal()
    fr = WD.frames()
    on = R.on_field(fr)
    m = R.meta(on)
    raw = R.gate_raw(fr.plays, on, m, WD.SEASONS)
    w0 = R.with_field(fr.plays, on)
    db, ps = c("qb_dropback").fill_null(0) == 1, c("passer_player_id")
    qb = m.filter((c("side") == "o") & (c("grp") == "QB"))
    alone = qb.select(rusher_player_id="pid", season="season", isqb=pl.lit(True))
    v1 = w0.with_columns(passer_player_id=pl.when(db).then(pl.coalesce("passer_player_id", "rusher_player_id")).otherwise(ps))
    w1 = w0.join(alone, on=["rusher_player_id", "season"], how="left")
    v2 = v1.with_columns(k_=(~db & w1["isqb"].fill_null(False))).with_columns(passer_player_id=pl.when(c("k_")).then(c("rusher_player_id")).otherwise(ps), qb_dropback=pl.when(c("k_")).then(1).otherwise(c("qb_dropback")))
    units = PR.unit_games(fr.plays)
    wt = PR.weigh(PR.lineup(fr, units), PR.played_from_snaps(fr), units)
    a = PR.add(units, PR.project(wt, R.voe(fr.voe, m), "v", "Pv"))
    rate = lambda x: R.centre(x, "rate").select(*R.KEYS, g="rate")  # noqa: E731
    a = PR.add(a, PR.project(wt, rate(raw), "g", "Pg"))
    chk = R.touch(w0, m).join(qb.select(R.KEYS), on=R.KEYS, how="semi").join(raw.select(*R.KEYS, o="rate"), on=R.KEYS)
    print("shipped QB rate rebuilt, largest gap", (chk["rate"] - chk["o"]).abs().max(), chk.height)
    for nm, v in (("scrambles", v1), ("scrambles and designed runs", v2)):
        t = R.touch(v, m).join(qb.select(R.KEYS), on=R.KEYS, how="semi").select(*R.KEYS, nr="rate")
        x = raw.join(t, on=R.KEYS, how="left").with_columns(rate=c("nr").fill_null(c("rate")))
        k = PR.add(a, PR.project(wt, rate(x), "g", "Pn")).with_columns(dif=c("Pn") - c("Pg")).filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null())
        o = k.filter(c("side") == "o")
        base, w = ["uv0", "std", "Pv"], tuple(range(2018, 2025))
        print(nm, "| beside shipped, partial r %+.4f (%+.4f to %+.4f)" % tuple(K_.partial(o, [*base, "Pg"], "dif")[:3]), "| offense link %+.4f, shipped %+.4f" % (K_.partial(o, base, "Pn")[0], K_.partial(o, base, "Pg")[0]))
        print("   weekly error removed, swapped in, offense %+.3f%% (%+.3f to %+.3f)" % tuple(100 * z for z in K_.error_gain(K_.walk_forward(o, [*base, "Pg"], w), K_.walk_forward(o, [*base, "Pn"], w))[:3]))
        if PLACEBO:
            real = K_.partial(o, [*base, "Pg"], "dif")[0]
            q = raw.join(t, on=R.KEYS).with_columns(gap=c("nr") - c("rate"), sz=(c("n") >= 200))
            cp = []
            for sd in range(19):
                y = q.with_columns(u=pl.Series(np.random.default_rng(sd).random(q.height))).with_columns(g2=c("gap").gather(pl.int_range(pl.len()).sort_by("u")).over("season", "sz")).select(*R.KEYS, "g2")
                xx = raw.join(y, on=R.KEYS, how="left").with_columns(rate=c("rate") + c("g2").fill_null(0))
                kk = PR.add(a, PR.project(wt, rate(xx), "g", "Pn")).with_columns(dif=c("Pn") - c("Pg")).filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null() & (c("side") == "o"))
                cp.append(K_.partial(kk, [*base, "Pg"], "dif")[0])
            print("   real %+.4f | 19 copies: best %+.4f, mean %+.4f, beaten %d" % (real, max(cp), np.mean(cp), sum(real > v for v in cp)), flush=True)
            for yy in range(2017, 2025):
                print("  ", yy, "%+.3f" % K_.partial(o.filter(c("season") == yy), [*base, "Pg"], "dif")[0], end="")
            print()
            continue
        z = raw.join(t, on=R.KEYS).filter(c("n") >= 400).with_columns(up=(c("nr") - c("nr").mean().over("season")) - (c("rate") - c("rate").mean().over("season")))
        z = z.join(z.select("pid", season=c("season") - 1, r2="rate", n2="nr"), on=["pid", "season"], how="left")
        print("   QB rate repeats: shipped %.3f, new %.3f" % (z.drop_nulls().select(pl.corr("rate", "r2")).item(), z.drop_nulls().select(pl.corr("nr", "n2")).item()), z.drop_nulls().height)
        print("   most helped", z.sort("up", descending=True).head(6).select("pid", "season", c("up").round(3)).rows())
