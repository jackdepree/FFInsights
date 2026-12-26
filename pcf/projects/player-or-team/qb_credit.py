# ruff: noqa: E501
"""I1244, H364 to H366 (rules: QB_CREDIT_RULES.md). Parts: run | split | legs | man."""

import glob
import sys

import numpy as np
import polars as pl

c = pl.col
D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
FL = ["epa", "wpa", "pass", "rush", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt", "aborted_play", "air_yards", "cpoe", "down", "ydstogo", "yardline_100", "play_id"]
STR = ["season_type", "game_id", "posteam", "defteam", "passer_player_id", "rusher_player_id", "receiver_player_id"]
z = lambda k: c(k).fill_null(0) == 1  # noqa: E731


def load(a, b=2024):
    p = pl.concat([pl.read_parquet(glob.glob(f"{D}pbp/season={s}/*.parquet")[0], columns=["season", *FL, *STR]).with_columns(c("season").cast(pl.Int32), *[c(k).cast(pl.Float64) for k in FL]) for s in range(a, b + 1)])
    p = p.filter((c("season_type") == "REG") & c("epa").is_not_null() & c("down").is_not_null() & (z("pass") | z("rush")) & ~z("qb_kneel") & ~z("qb_spike") & ~z("two_point_attempt"))
    db = z("qb_dropback")
    p = p.with_columns(kind=pl.when(db & z("qb_scramble")).then(pl.lit("s")).when(db).then(pl.lit("d")).when(c("rusher_player_id").is_not_null()).then(pl.lit("r")))
    return p.filter(c("kind").is_not_null()).with_columns(q=pl.when(c("kind") == "d").then(c("passer_player_id")).otherwise(c("rusher_player_id")), ts=pl.concat_str(["posteam", "season"]), ds=pl.concat_str(["defteam", "season"]), cell=pl.concat_str([c("down"), c("ydstogo").clip(1, 12) // 2, c("yardline_100") // 20], separator="_"))


def positions():
    r = [pl.read_parquet(f, columns=["season", "gsis_id", "position"]) for s in range(2006, 2025) for f in glob.glob(f"{D}rosters/season={s}/*.parquet")]
    return pl.concat([x.select(c("season").cast(pl.Int32), rusher_player_id=c("gsis_id").cast(pl.String), pos=c("position").cast(pl.String)) for x in r]).drop_nulls().unique(["season", "rusher_player_id"], keep="first")


def fe(d, y, x, keys, clus, extra=()):
    """Coefficient on x, the keys taken out by repeated demeaning; (estimate, 5%, 95%, rows with x on)."""
    d = d.drop_nulls([y, x, *keys, *extra])
    ix = [np.unique(d[k].to_numpy(), return_inverse=True)[1] for k in keys]
    ct = [np.bincount(i) for i in ix]
    v = np.column_stack([d[k].cast(pl.Float64).to_numpy() for k in (y, x, *extra)])
    for _ in range(60):
        for i, n in zip(ix, ct, strict=True):
            v = v - np.column_stack([np.bincount(i, v[:, q]) / n for q in range(v.shape[1])])[i]
    X = v[:, 1:]
    A = np.linalg.inv(X.T @ X)
    b = A @ X.T @ v[:, 0]
    s = X * (v[:, 0] - X @ b)[:, None]
    g = np.unique(d[clus].to_numpy(), return_inverse=True)[1]
    G = np.column_stack([np.bincount(g, s[:, k]) for k in range(s.shape[1])])
    se = np.sqrt((A @ G.T @ G @ A)[0, 0])
    return b[0], b[0] - 1.645 * se, b[0] + 1.645 * se, int((d[x].cast(pl.Float64) > 0).sum())


def run():
    p = load(2016).join(positions(), on=["season", "rusher_player_id"], how="left")
    r = p.filter(c("kind") == "r").with_columns(sneak=c("ydstogo") == 1)
    r = r.filter(c("pos").is_in(["QB", "RB", "FB", "HB"])).with_columns(x=(c("pos") == "QB").cast(pl.Float64), wp=100 * c("wpa"), ok=(c("epa") > 0).cast(pl.Float64))
    K = ["ts", "cell"]
    f = "%+.3f (%+.3f to %+.3f), %d quarterback runs"
    m = r.filter(~c("sneak"))
    print("raw points a run (2+ to go):", m.group_by("pos").agg(pl.len(), c("epa").mean().round(3), c("ok").mean().round(3)).sort("len").rows())
    print("DECIDES designed run less a back's, points:", f % fe(m, "epa", "x", K, "ts"))
    print("   fumbled snaps out:", f % fe(m.filter(~z("aborted_play")), "epa", "x", K, "ts"))
    print("   win chance, points of percent:", f % fe(m, "wp", "x", K, "ts"))
    print("   share that gain points:", f % fe(m, "ok", "x", K, "ts"))
    for a, b in ((2016, 2019), (2020, 2024)):
        print("  ", a, b, f % fe(m.filter(c("season").is_between(a, b)), "epa", "x", K, "ts"))
    print("1 yard to go, quarterback less back:", f % fe(r.filter(c("sneak")), "epa", "x", K, "ts"))
    b = pl.concat([p.filter(c("kind") == "s").with_columns(x=pl.lit(1.0)), p.filter((c("kind") == "r") & c("pos").is_in(["RB", "FB", "HB"])).with_columns(x=pl.lit(0.0))])
    print("scramble less a back's run:", f % fe(b, "epa", "x", K, "ts"))
    b = p.filter(c("kind").is_in(["s", "d"])).with_columns(x=(c("kind") == "s").cast(pl.Float64))
    print("scramble less his other dropbacks:", f % fe(b, "epa", "x", K, "ts"))
    print("raw a play: ", p.with_columns(k=pl.when((c("kind") == "r") & (c("pos") == "QB")).then(pl.lit("QB designed")).when(c("kind") == "r").then(pl.lit("other run")).otherwise(c("kind"))).group_by("k").agg(pl.len(), c("epa").mean().round(3), (100 * c("wpa").mean()).round(3).alias("wpa")).rows())
    # how much of a season's points comes back
    p = load(2006)
    st = p.filter(c("kind") == "d").group_by("season", "game_id", "posteam", "q").len().sort("len", "q", descending=True).unique(["game_id", "posteam"], keep="first")
    off = p.group_by("game_id", "posteam").agg(e=c("epa").sum(), n=pl.len()).join(st, on=["game_id", "posteam"]).group_by("season", "q").agg(off=c("e").sum() / c("n").sum(), no=c("n").sum())
    qb = p.filter(c("kind") == "d").group_by("season", "q").len().filter(c("len") >= 100)
    t = p.join(qb, on=["season", "q"], how="semi").group_by("season", "q").agg(n=pl.len(), pas=c("epa").filter(c("kind") == "d").sum(), rn=c("epa").filter(c("kind") != "d").sum()).filter(c("n") >= 200).join(off, on=["season", "q"])
    t = t.with_columns(pas=c("pas") / c("n"), rn=c("rn") / c("n")).with_columns([c(k) - c(k).mean().over("season") for k in ("pas", "rn", "off")])
    d = t.join(t.select("q", season=c("season") - 1, y="off", w="no"), on=["q", "season"])
    X, Y, w = np.column_stack([np.ones(d.height), d["pas"], d["rn"]]), d["y"].to_numpy(), d["w"].to_numpy().astype(float)
    u, i = np.unique(d["q"].to_numpy(), return_inverse=True)

    def co(v):
        return np.linalg.solve((X * v[:, None]).T @ X, (X * v[:, None]).T @ Y)[1:]

    B = np.array([co(w * k[i]) for k in np.random.default_rng(1).multinomial(len(u), np.ones(len(u)) / len(u), 2000)])
    print("of each point a play, how much is in his offense next season (%d pairs):" % d.height, [(n, "%.2f (%.2f to %.2f)" % (co(w)[k], *np.quantile(B[:, k], [0.05, 0.95]))) for k, n in enumerate(("passing", "running"))], "running less passing %.2f (%.2f to %.2f)" % (np.diff(co(w))[0], *np.quantile(np.diff(B, axis=1), [0.05, 0.95])))


TAB = (0.15, 0.45, 0.50, 0.65)


def split():
    p = load(2009).filter(c("kind") == "d").with_columns(b=pl.when(c("receiver_player_id").is_null()).then(5).when(c("air_yards").is_null()).then(4).when(c("air_yards") < 2).then(0).when(c("air_yards") < 10).then(1).when(c("air_yards") < 20).then(2).otherwise(3))
    epa, b = p["epa"].to_numpy(), p["b"].to_numpy()
    s = p["season"].to_numpy()
    ids = {"q": p["passer_player_id"].fill_null("x").to_numpy(), "r": p["receiver_player_id"].fill_null("x").to_numpy()}
    main = p.group_by("season", "receiver_player_id", "passer_player_id").len().sort("len", "passer_player_id", descending=True).unique(["season", "receiver_player_id"], keep="first").select("season", r="receiver_player_id", qb="passer_player_id")
    G = {}
    for k, least in (("q", 200), ("r", 50)):
        key, inv = np.unique(np.char.add(s.astype(str), ids[k].astype(str)), return_inverse=True)
        cnt = np.bincount(inv)
        ks, kid = np.array([int(v[:4]) for v in key]), np.array([v[4:] for v in key])
        ok = (cnt >= least) & (kid != "x")
        at = {(a, d): n for n, (a, d) in enumerate(zip(ks, kid, strict=True)) if ok[n]}
        pr = np.array([(n, at[(a + 1, d)]) for (a, d), n in at.items() if (a + 1, d) in at])
        G[k] = (inv, cnt, ks, kid, pr, ok)
    qb_of = {(a, r): q for a, r, q in main.iter_rows()}

    def errs(e, tab, k):
        inv, cnt, ks, kid, pr, ok = G[k]
        w = np.array([*tab, 0.5, 1.0])
        w = w[b] if k == "q" else 1 - w[b]
        v, y = np.bincount(inv, w * e) / cnt, np.bincount(inv, e) / cnt
        for a in range(2009, 2025):
            m = ks == a
            v[m] -= v[m & ok].mean()
            y[m] -= y[m & ok].mean()
        x, t, n, se = v[pr[:, 0]], y[pr[:, 1]], cnt[pr[:, 1]].astype(float), ks[pr[:, 1]]
        out = np.full(len(pr), np.nan)
        for a in range(2013, 2025):
            f, g = se < a, se == a
            h = np.polyfit(x[f], t[f], 1, w=np.sqrt(n[f]))
            out[g] = np.polyval(h, x[g])
        return n * (t - out) ** 2

    def gains(e, tab, draws=2000, who=None):
        res, bt = [], []
        for j, k in enumerate(("q", "r")):
            a, d = errs(e, (0.5,) * 4, k), errs(e, tab, k)
            kid, pr, ks = G[k][3], G[k][4], G[k][2]
            m = ~np.isnan(a)
            if who == "moved" and k == "r":
                m &= np.array([qb_of.get((ks[f], kid[f])) != qb_of.get((ks[g], kid[g])) for f, g in pr])
            u, i = np.unique(kid[pr[:, 0]][m], return_inverse=True)
            M = np.column_stack([np.bincount(i, (a - d)[m]), np.bincount(i, a[m])])
            res.append(100 * M[:, 0].sum() / M[:, 1].sum())
            W = np.random.default_rng(j).multinomial(len(u), np.ones(len(u)) / len(u), draws) @ M
            bt.append(100 * W[:, 0] / W[:, 1])
        bt.append((bt[0] + bt[1]) / 2)
        res.append((res[0] + res[1]) / 2)
        return [(r, *np.quantile(q, [0.05, 0.95])) for r, q in zip(res, bt, strict=True)]

    f = "%+.2f%% (%+.2f to %+.2f)"
    g = gains(epa, TAB)
    print("H364 DECIDES, average:", f % g[2], "| quarterbacks", f % g[0], "| receivers", f % g[1], "| pairs", [int((~np.isnan(errs(epa, TAB, k))).sum()) for k in ("q", "r")])
    print("   receivers with a new main quarterback:", f % gains(epa, TAB, who="moved")[1])
    print("   the reverse of the table:", f % gains(epa, tuple(1 - v for v in TAB))[2])
    rg = np.random.default_rng(5)
    cp = [gains(epa, tuple(rg.uniform(0.15, 0.85, 4)), 10)[2][0] for _ in range(19)]
    print("   19 random tables: best %+.2f, mean %+.2f, beats %d" % (max(cp), np.mean(cp), sum(g[2][0] > v for v in cp)))
    for on in (True, False):
        k = []
        for _ in range(8):
            sh = np.empty(len(epa))
            grp = s * 10 + b
            for v in np.unique(grp):
                m = np.flatnonzero(grp == v)
                sh[m] = epa[rg.permutation(m)]
            w = np.array([*(TAB if on else (0.5,) * 4), 0.5, 1.0])[b]
            uq, iq = np.unique(ids["q"].astype(str), return_inverse=True)
            ur, ir = np.unique(ids["r"].astype(str), return_inverse=True)
            sh += 2 * (w * rg.normal(0, 0.12, len(uq))[iq] + (1 - w) * rg.normal(0, 0.12, len(ur))[ir])
            q = gains(sh, TAB, 300)[2]
            k.append((q[0], "held" if q[1] > 0 else "failed" if q[2] < 0.5 else "unclear"))
        print("   made-up, the", "table" if on else "50/50", "is true: %+.2f" % np.mean([v[0] for v in k]), [v[1] for v in k])


def scores(p):
    """Per starter-game: his runner score and accuracy from other games, this season and last."""
    qb = p.filter(c("kind") == "d").group_by("season", "q").len().filter(c("len") >= 30).select("season", "q")
    g = p.join(qb, on=["season", "q"], how="semi").group_by("season", "q", "game_id", "posteam").agg(n=pl.len(), r=(c("kind") != "d").sum(), cs=c("cpoe").sum(), cn=c("cpoe").count(), db=(c("kind") == "d").sum())
    t = g.group_by("season", "q").agg([c(k).sum().alias(k + "_") for k in ("n", "r", "cs", "cn")])
    t = pl.concat([t, t.with_columns(c("season") + 1)]).group_by("season", "q").agg(pl.all().sum())
    g = g.sort("db", "q", descending=True).unique(["game_id", "posteam"], keep="first").join(t, on=["season", "q"])
    return g.with_columns(m=c("n_") - c("n"), run=(c("r_") - c("r")) / (c("n_") - c("n")), acc=(c("cs_") - c("cs")) / (c("cn_") - c("cn"))).filter(c("m") >= 100).select("season", "q", "game_id", "posteam", "run", "acc")


def legs():
    p = load(2006)
    p = p.with_columns(e=c("epa") - c("epa").mean().over("season", "cell"))
    s = scores(p)
    x = p.join(s.select("game_id", "posteam", st="q"), on=["game_id", "posteam"])
    own = (c("kind") != "d") & (c("q") == c("st"))
    t = x.group_by("season", "game_id", "posteam", "ts").agg(own=c("e").filter(own.fill_null(False)).sum(), backs=c("e").filter((c("kind") == "r") & ~own.fill_null(False)).sum(), pas=c("e").filter(c("kind") == "d").sum()).join(s, on=["season", "game_id", "posteam"])
    t = t.with_columns(tot=c("own") + c("backs") + c("pas"), win=pl.concat_str(["posteam", (c("season") - 2006) // 2]), yr=c("season").cast(pl.String))
    print("runner score, spread between starters (sd %.3f)" % t["run"].std(), t["run"].quantile(0.1), t["run"].quantile(0.9), t.height, "games")
    gap = t["run"].quantile(0.9) - t["run"].quantile(0.1)
    for lab, keys, cl in (("DECIDES same team and season", ["ts"], "ts"), ("neighboring seasons", ["win", "yr"], "win")):
        for ex in (("acc",), ()):
            d = t.with_columns(run=c("run") / gap).drop_nulls(["run", "acc"])
            print(lab, "| accuracy held" if ex else "| not held", "| a runner (90th) less a pocket passer (10th), points a game")
            for k in ("own", "backs", "pas", "tot"):
                print("     %-6s %+.2f (%+.2f to %+.2f)" % (k, *fe(d, k, "run", keys, cl, ex)[:3]))
            # the share, by resampling clusters
            v = d.select("own", "backs", "pas", "run", *ex).to_numpy()
            for _ in range(40):
                for k in keys:
                    i = np.unique(d[k].to_numpy(), return_inverse=True)[1]
                    v = v - (np.column_stack([np.bincount(i, v[:, q]) for q in range(v.shape[1])]) / np.bincount(i)[:, None])[i]
            i = np.unique(d[cl].to_numpy(), return_inverse=True)[1]
            X = v[:, 3:]
            m = i.max() + 1
            XX = np.zeros((m, X.shape[1], X.shape[1]))
            XY = np.zeros((m, X.shape[1], 3))
            np.add.at(XX, i, X[:, :, None] * X[:, None, :])
            np.add.at(XY, i, X[:, :, None] * v[:, None, :3])
            W = np.random.default_rng(3).multinomial(m, np.ones(m) / m, 4000)
            B = np.linalg.solve(np.einsum("bi,ijk->bjk", W, XX), np.einsum("bi,ijk->bjk", W, XY))[:, 0]
            b = np.linalg.solve(XX.sum(0), XY.sum(0))[0]
            sh = (B[:, 1] + B[:, 2]) / B.sum(1)
            print("     indirect share %.0f%% (%.0f to %.0f); indirect more than his own runs in %.0f%% of draws; total above zero in %.0f%%" % (100 * b[1:].sum() / b.sum(), *np.quantile(100 * sh, [0.05, 0.95]), 100 * (B[:, 1:].sum(1) > B[:, 0]).mean(), 100 * (B.sum(1) > 0).mean()))


def man():
    p = load(2017)
    s = scores(p)
    q = []
    for y in range(2018, 2025):
        q.append(pl.read_parquet(glob.glob(f"{D}participation/season={y}/*.parquet")[0]).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64), mz=c("defense_man_zone_type").cast(pl.String), op=c("offense_personnel").cast(pl.String)))
    x = p.filter(c("kind").is_in(["d", "s"]) & (c("season") >= 2018)).join(pl.concat(q), on=["game_id", "play_id"]).filter(c("mz").is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]))
    x = x.join(s.select("game_id", "posteam", "run", st="q"), on=["game_id", "posteam"])
    x = x.with_columns(man=100.0 * (c("mz") == "MAN_COVERAGE"), cell2=pl.concat_str(["season", "cell", c("op").str.extract(r"(\d) RB").fill_null("x"), c("op").str.extract(r"(\d) TE").fill_null("x")], separator="_"))
    k = x.group_by("season", "st").agg(n=pl.len(), run=c("run").mean())
    cut = k.filter(c("n") >= 200).group_by("season").agg(cut=c("run").quantile(0.75))
    k = k.join(cut, on="season").with_columns(x=(c("run") >= c("cut")).cast(pl.Float64)).select("season", "st", "x", "n")
    d = x.join(k.drop("n"), on=["season", "st"])
    f = "%+.2f points of man rate (%+.2f to %+.2f), %d dropbacks"
    print("man rate raw:", d.group_by("x").agg(c("man").mean().round(1), pl.len(), c("st").n_unique()).rows())
    r = fe(d, "man", "x", ["ds", "cell2"], "st")
    print("H366 DECIDES:", f % r)
    cp = []
    for sd in range(19):
        kk = k.with_columns(u=pl.Series(np.random.default_rng(sd).random(k.height)), big=c("n") >= 200).with_columns(x=c("x").gather(pl.int_range(pl.len()).sort_by("u")).over("season", "big"))
        cp.append(fe(x.join(kk.select("season", "st", "x"), on=["season", "st"]), "man", "x", ["ds", "cell2"], "st")[0])
    print("   19 shuffles: lowest %+.2f, highest %+.2f; lower than %d" % (min(cp), max(cp), sum(r[0] < v for v in cp)))
    for y in range(2018, 2025):
        print("  ", y, "%+.1f" % fe(d.filter(c("season") == y), "man", "x", ["ds", "cell2"], "st")[0], end="")
    print()
    for lab, w in (("1st and 2nd down", c("down") <= 2), ("3rd and 4th down", c("down") >= 3)):
        print("  ", lab, f % fe(d.filter(w), "man", "x", ["ds", "cell2"], "st"))
    g = d.with_columns(mm=c("man") / 100)
    print("points a dropback against man less zone, runners and the rest:", [round(fe(g.filter(c("x") == v), "epa", "mm", ["ts", "cell2"], "ts")[0], 3) for v in (1.0, 0.0)])


{"run": run, "split": split, "legs": legs, "man": man}[sys.argv[1]]()
