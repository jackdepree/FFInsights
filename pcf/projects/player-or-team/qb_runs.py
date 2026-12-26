# ruff: noqa: E501
"""I1242: a quarterback's runs in WAR's rating (rules: QB_RUNS.md). Parts: skill | war."""

import glob
import os
import sys

import numpy as np
import polars as pl

os.environ["PCF_DATA_DIR"] = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
c = pl.col
PBP = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/pbp/season="


def table():
    col = ["season", "season_type", "game_id", "posteam", "epa", "pass", "rush", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt", "passer_player_id", "rusher_player_id"]
    z = lambda k: c(k).fill_null(0) == 1  # noqa: E731
    p = pl.concat([pl.read_parquet(glob.glob(f"{PBP}{s}/*.parquet")[0], columns=col).with_columns(c("season").cast(pl.Int32), *[c(k).cast(pl.Float64) for k in ("epa", "pass", "rush", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike", "two_point_attempt")]) for s in range(2006, 2025)])
    p = p.filter((c("season_type") == "REG") & c("epa").is_not_null() & (z("pass") | z("rush")) & ~z("qb_kneel") & ~z("qb_spike") & ~z("two_point_attempt"))
    db = z("qb_dropback")
    p = p.with_columns(kind=pl.when(db & z("qb_scramble")).then(pl.lit("s")).when(db & c("passer_player_id").is_not_null()).then(pl.lit("d")).when(~db & c("rusher_player_id").is_not_null()).then(pl.lit("r")))
    p = p.with_columns(q=pl.when(c("kind") == "d").then(c("passer_player_id")).otherwise(c("rusher_player_id")))
    qbs = p.filter(c("kind") == "d").group_by("season", q="passer_player_id").len().filter(c("len") >= 100).select("season", "q")
    x = p.filter(c("kind").is_not_null()).join(qbs, on=["season", "q"], how="semi")
    x = x.with_columns(av=pl.when(c("kind") == "d").then(c("epa")).otherwise(c("epa").mean().over("season", "kind")))
    st = p.filter(c("kind") == "d").group_by("season", "game_id", "posteam", "q").len().sort("len", "q", descending=True).unique(["game_id", "posteam"], keep="first")
    off = p.group_by("game_id", "posteam").agg(e=c("epa").sum(), n=pl.len()).join(st, on=["game_id", "posteam"]).group_by("season", "q").agg(off=c("e").sum() / c("n").sum(), g=pl.len())
    d = c("kind") == "d"
    t = x.group_by("season", "q").agg(n=pl.len(), nr=(~d).sum(), old=c("epa").filter(d).mean(), new=c("epa").mean(), avg=c("av").mean(), team=c("posteam").mode().sort().first()).filter(c("n") >= 200)
    t = t.join(off, on=["season", "q"], how="left")
    return t.with_columns([(c(k) - (c(k) * c("n")).sum().over("season") / c("n").sum().over("season")) for k in ("old", "new", "avg", "off")])


def fore(d, x, y, first=2010):
    out = np.full(d.height, np.nan)
    s, w = d["season"].to_numpy(), d["n2"].to_numpy().astype(float)
    X, Y = np.column_stack([np.ones(d.height), d[x].to_numpy()]), d[y].to_numpy()
    for k in range(first, 2025):
        a, b = s + 1 < k, s + 1 == k
        r = np.sqrt(w[a])
        out[b] = X[b] @ np.linalg.lstsq(X[a] * r[:, None], Y[a] * r, rcond=None)[0]
    return w * (Y - out) ** 2


def gain(d, a, b, y, who=None):
    ea, eb = fore(d, a, y), fore(d, b, y)
    ok = ~np.isnan(ea) if who is None else ~np.isnan(ea) & who
    u, i = np.unique(d["q"].to_numpy()[ok], return_inverse=True)
    M = np.column_stack([np.bincount(i, (ea - eb)[ok]), np.bincount(i, ea[ok])])
    W = np.random.default_rng(2).multinomial(len(u), np.ones(len(u)) / len(u), 4000) @ M
    lo, hi = np.quantile(W[:, 0] / W[:, 1], [0.05, 0.95])
    return 100 * M[:, 0].sum() / M[:, 1].sum(), 100 * lo, 100 * hi, int(ok.sum())


def skill():
    t = table()
    d = t.join(t.select("q", season=c("season") - 1, y="new", yoff="off", n2="n", team2="team"), on=["q", "season"]).sort("season", "q")
    f = "%+.2f%% (%+.2f to %+.2f), %d pairs"
    print("average share of plays that are his runs", round((d["nr"] / d["n"]).mean(), 3))
    s, mv = d["season"].to_numpy() + 1, (d["team"] != d["team2"]).to_numpy()
    for v in ("new", "avg"):
        r = gain(d, "old", v, "y")
        print(f"\n{'DECIDES, runs as they went' if v == 'new' else 'runs at the league average'}:", f % r)
        for lab, m in (("2010-2016", s <= 2016), ("2017-2024", s >= 2017), ("changed teams", mv)):
            print("  ", lab, f % gain(d, "old", v, "y", m))
        print("   his offense's points a play in his starts", f % gain(d, "old", v, "yoff"))
        print("   link with next season: his own %.3f, shipped %.3f | offense %.3f, shipped %.3f" % (d.select(pl.corr(v, "y")).item(), d.select(pl.corr("old", "y")).item(), d.select(pl.corr(v, "yoff")).item(), d.select(pl.corr("old", "yoff")).item()))
        cp = []
        for k in range(19):
            z = d.with_columns(u=pl.Series(np.random.default_rng(k).random(d.height)), gap=c(v) - c("old")).with_columns(cp=c("old") + c("gap").gather(pl.int_range(pl.len()).sort_by("u")).over("season"))
            cp.append(gain(z, "old", "cp", "y")[0])
        print("   19 copies: best %+.2f, mean %+.2f; beats %d" % (max(cp), np.mean(cp), sum(r[0] > q for q in cp)))
    print("\nleague average over the runs as they went:", f % gain(d, "new", "avg", "y"))
    d.write_parquet(sys.argv[2] + "/qbruns_pairs.parquet")


def war():
    from pcf.core.seal import seal
    from pcf.experts.war import board as BD
    from pcf.experts.war import data as WD
    from pcf.experts.war import gate as K
    from pcf.experts.war import project as PR
    from pcf.experts.war import ratings as R
    from pcf.experts.war import split as SP

    seal()
    fr = WD.frames()
    on = R.on_field(fr)
    m = R.meta(on)
    raw = R.gate_raw(fr.plays, on, m, WD.SEASONS)
    w0 = R.with_field(fr.plays, on)
    qb = m.filter((c("side") == "o") & (c("grp") == "QB"))
    db, ps = c("qb_dropback").fill_null(0) == 1, c("passer_player_id")
    x = w0.join(qb.select(rusher_player_id="pid", season="season", isqb=pl.lit(True)), on=["rusher_player_id", "season"], how="left")
    x = x.with_columns(k_=pl.when(db & ps.is_null() & c("rusher_player_id").is_not_null()).then(pl.lit("s")).when(~db & c("isqb").fill_null(False)).then(pl.lit("r")))
    new = x.with_columns(passer_player_id=pl.when(c("k_").is_not_null()).then(c("rusher_player_id")).otherwise(ps), qb_dropback=pl.when(c("k_").is_not_null()).then(1).otherwise(c("qb_dropback")))
    avg = new.with_columns(epa=pl.when(c("k_").is_not_null()).then(c("epa").mean().over("season", "k_")).otherwise(c("epa")))
    print("runs a season", x.filter(c("k_").is_not_null()).group_by("season", "k_").agg(pl.len(), c("epa").mean().round(3)).filter(c("season") == 2024).rows())
    units = PR.unit_games(fr.plays)
    wt = PR.weigh(PR.lineup(fr, units), PR.played_from_snaps(fr), units)
    rate = lambda t: R.centre(t, "rate").select(*R.KEYS, g="rate")  # noqa: E731
    a = PR.add(PR.add(units, PR.project(wt, R.voe(fr.voe, m), "v", "Pv")), PR.project(wt, rate(raw), "g", "Pg"))
    base, w = ["uv0", "std", "Pv"], tuple(range(2018, 2025))
    for nm, v in (("runs as they went", new), ("runs at the league average", avg)):
        t = R.touch(v, m).join(qb.select(R.KEYS), on=R.KEYS, how="semi").select(*R.KEYS, nr="rate")
        k = PR.add(a, PR.project(wt, rate(raw.join(t, on=R.KEYS, how="left").with_columns(rate=c("nr").fill_null(c("rate")))), "g", "Pn")).with_columns(dif=c("Pn") - c("Pg")).filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null())
        for lab, o in (("offense", k.filter(c("side") == "o")), ("both sides", k)):
            print(nm, lab, "| link beside shipped %+.3f (%+.3f to %+.3f)" % tuple(K.partial(o, [*base, "Pg"], "dif")[:3]), "| weekly error removed %+.3f%% (%+.3f to %+.3f)" % tuple(100 * z for z in K.error_gain(K.walk_forward(o, [*base, "Pg"], w), K.walk_forward(o, [*base, "Pn"], w))[:3]))
    ppw = BD.points_per_win(fr.games, 2024)
    nm = pl.read_csv("projects/war/build/board_2024.csv", infer_schema_length=None).filter(c("grp") == "QB").select("name", "team", "war_season")
    o = qb.filter(c("season") == 2024).select("pid", "n", "team")
    for lab, v in (("was", w0), ("now", new), ("lg", avg)):
        o = o.join(SP.split_rates(v, m, 0.5).filter((c("season") == 2024) & (c("grp") == "QB")).select("pid", (c("rate_split")).alias(lab)), on="pid").with_columns((c(lab) * c("n") / ppw).alias(lab))
    from pcf.experts.war.run import names_of

    ru = new.filter((c("season") == 2024) & c("k_").is_not_null()).group_by(pid="passer_player_id").agg(runs=pl.len(), pts=c("epa").sum())
    o = o.join(names_of(), on="pid", how="left").join(ru, on="pid", how="left").join(nm, on=["name", "team"], how="left")
    print("board rebuilt, largest gap", (o["was"] - o["war_season"]).abs().max(), "matched", o["war_season"].is_not_null().sum())
    o = o.with_columns(up=c("now") - c("was"), r0=c("was").rank(descending=True).cast(pl.Int32), r1=c("now").rank(descending=True).cast(pl.Int32))
    print("spread", o.select(c("was").std(), c("now").std(), c("lg").std()).row(0))
    f = lambda q: [print("  ", n, " ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r)) for n, *r in q.select("name", "was", "now", "lg", "r0", "r1", "runs", "pts").rows()]  # noqa: E731
    print("name was now lg rank0 rank1 runs pts")
    f(o.sort("now", descending=True).head(12))
    print("most helped")
    f(o.sort("up", descending=True).head(5))
    print("most hurt")
    f(o.sort("up").head(5))


{"skill": skill, "war": war}[sys.argv[1]]()
