# ruff: noqa: E501
"""I1116 (rules: RECEIVERS.md): receivers' values with interceptions scored as plain incompletions.
Parts: player | copies | planted | team | war."""

import sys

import numpy as np
import polars as pl

part, argv = sys.argv[1], sys.argv[:]
sys.argv = ["x", "x", "x"]
import ideas_rebuild as B  # noqa: E402

c = pl.col
P = B.P0.with_columns(c("season").cast(pl.Int32))
G = B.INFO.with_columns(c("season").cast(pl.Int32)).filter(c("group").is_in(["WR", "TE", "RB"])).select("gsis_id", "season", "group")
SN = B.ON.filter((c("side") == "offense") & (c("pass") == 1)).with_columns(c("season").cast(pl.Int32)).group_by("gsis_id", "season").agg(sn=pl.len(), team=c("team").mode().sort().first())
T = P.filter((c("pass") == 1) & c("receiver_player_id").is_not_null()).with_columns(it=c("interception").fill_null(0) == 1, inc=(c("complete_pass") == 0) & (c("interception").fill_null(0) == 0))


def clean(t, y="sresid", flag="it"):
    """Interceptions at the season's mean for a plain incompletion on that down."""
    m = t.filter(c("inc")).group_by("season", "down").agg(m_=c(y).mean())
    return t.join(m, on=["season", "down"], how="left").with_columns(pl.when(c(flag)).then(c("m_").fill_null(c(y).filter(c("inc")).mean())).otherwise(c(y)).alias("new")).drop("m_")


def val(t, y):
    x = t.group_by(gsis_id="receiver_player_id", season="season").agg(x=c(y).sum(), n=pl.len().cast(pl.Float64))
    return B.V.value(x.with_columns(c("season").cast(pl.Int64)), 60.0, True).select("gsis_id", c("season").cast(pl.Int32), "v")


def pairs(t, old, new, target):
    nx = t.group_by(gsis_id="receiver_player_id", season="season").agg(k=pl.len(), s=c(target).sum()).filter(c("k") >= 50).join(SN, on=["gsis_id", "season"], how="left")
    prev = SN.select("gsis_id", season=c("season") + 1, pteam="team")
    d = nx.join(old.with_columns(c("season") + 1).rename({"v": "a"}), on=["gsis_id", "season"]).join(new.with_columns(c("season") + 1).rename({"v": "b"}), on=["gsis_id", "season"])
    return d.join(G, on=["gsis_id", "season"]).join(prev, on=["gsis_id", "season"], how="left").with_columns(y=c("s") / c("k"), ysn=c("s") / c("sn")).drop_nulls(["y", "ysn"]).sort("season", "gsis_id")


def errs(d, y="y"):
    """Walk-forward: group means and one slope, fit on earlier seasons; weights are the chances."""
    out = []
    for s in range(2018, 2025):
        a, b = d.filter(c("season") < s), d.filter(c("season") == s)
        w = "k" if y == "y" else "sn"
        X = lambda q, v: np.column_stack([*[(q["group"] == g).cast(pl.Float64).to_numpy() for g in ("WR", "TE", "RB")], q[v].to_numpy()])  # noqa: E731
        r = b.select("gsis_id", "season", w=w, moved=(c("team") != c("pteam")).fill_null(False))
        for v in ("a", "b"):
            q = np.sqrt(a[w].to_numpy())
            h = np.linalg.lstsq(X(a, v) * q[:, None], a[y].to_numpy() * q, rcond=None)[0]
            r = r.with_columns(pl.Series("e" + v, b[w].to_numpy() * (b[y].to_numpy() - X(b, v) @ h) ** 2))
        out.append(r)
    return pl.concat(out)


def gain(e, n=3000, seed=6):
    g = e.group_by("gsis_id").agg(d=(c("ea") - c("eb")).sum(), t=c("ea").sum())
    M = g.select("d", "t").to_numpy()
    s = M.sum(0)
    if not n:
        return 100 * s[0] / s[1]
    W = np.random.default_rng(seed).multinomial(len(M), np.ones(len(M)) / len(M), n) @ M
    return 100 * s[0] / s[1], *(100 * np.quantile(W[:, 0] / W[:, 1], [0.05, 0.95]))


f = lambda r: "%+.2f%% (%+.2f to %+.2f)" % tuple(r)  # noqa: E731
T = clean(T).with_columns(cap=c("sresid").clip(-2, 3.5))
old = val(T, "sresid")

if part == "player":
    pub = B.PUB.filter(c("job") == "receiver").select("gsis_id", c("season").cast(pl.Int32), "value")
    j = old.join(pub, on=["gsis_id", "season"])
    print("shipped value rebuilt, largest gap", (j["v"] - j["value"]).abs().max(), j.height)
    for nm in ("new", "cap"):
        v = val(T, nm)
        d = pairs(T, old, v, "sresid")
        e = errs(d)
        print(("DECIDES " if nm == "new" else "capped  ") + "points a target", f(gain(e)), "pairs", e.height)
        print("   changed teams", f(gain(e.filter(c("moved")))), e.filter(c("moved")).height)
        print("   points a snap", f(gain(errs(d, "ysn"))))
        d2 = pairs(T, old, v, nm)
        print("   next season scored the new way", f(gain(errs(d2))))
        w = d.filter(c("season") >= 2018)
        print("   correlation with next season: old %.3f new %.3f | movers old %.3f new %.3f" % tuple(q.select(pl.corr(x, "y")).item() for q in (w, w.filter(c("team") != c("pteam"))) for x in ("a", "b")))
elif part == "copies":
    rng, r = np.random.default_rng(1), []
    for _ in range(19):
        z = T.with_columns(u=pl.Series(rng.random(T.height))).with_columns(fk=c("u").rank("ordinal").over("season", c("it")) <= c("it").sum().over("season")).with_columns(fk=c("fk") & ~c("it"))
        up = (z.filter(c("it"))["new"] - z.filter(c("it"))["sresid"]).mean()
        r.append(gain(errs(pairs(T, old, val(z.with_columns(new=c("sresid") + up * c("fk")), "new"), "sresid")), 0))
    print("copies: best %+.2f%%, mean %+.2f%%" % (max(r), np.mean(r)))
elif part == "planted":
    rng = np.random.default_rng(int(argv[2]))
    ids = T["receiver_player_id"].unique().sort()
    base = clean(T).with_columns(q=c("passer_player_id").fill_null("x"))
    cost = (T.filter(c("it"))["sresid"] - T.filter(c("it"))["new"]).mean()
    for nm, sd in (("random within a QB's season", 0.0), ("a lasting receiver trait, sd 0.4", 0.4)):
        k = []
        for _ in range(8):
            tr = pl.DataFrame({"receiver_player_id": ids, "tr": np.exp(rng.normal(0, sd, len(ids)))}) if sd else pl.DataFrame({"receiver_player_id": ids, "tr": np.ones(len(ids))})
            z = base.join(tr, on="receiver_player_id").with_columns(u=pl.Series(rng.exponential(1, base.height)) / c("tr"))
            z = z.with_columns(fk=c("u").rank("ordinal").over("season", "q") <= c("it").sum().over("season", "q")).with_columns(s2=c("new") + cost * c("fk"))
            r = gain(errs(pairs(z, val(z, "s2"), val(z, "new"), "s2")), 400)
            k.append((r[0], "held" if r[1] > 0 else "old better" if r[2] < 0 else "failed" if r[2] < 0.3 else "unclear"))
        print("planted, interceptions", nm, "%+.2f%%" % np.mean([x[0] for x in k]), [x[1] for x in k], flush=True)
elif part == "team":
    tb = B.tables(B.P0)
    v = B.values(tb)
    tr = B.rct.team_rates(B.P0)
    vs = {"shipped": v["receiver"], "new": val(T, "new").with_columns(c("season").cast(v["receiver"].schema["season"])), "capped": val(T, "cap").with_columns(c("season").cast(v["receiver"].schema["season"]))}
    for yrs, kw in (("2019-2024", {}), ("2017-2018", {"seasons": B.rct.EARLIER, "others": True})):
        g = {k: B.rct.gain(tr, B.rct.sums_of(B.ON, {"qb": v["qb"], "back": v["back"], "receiver": x}).with_columns(c(pl.Float64).fill_null(0.0)), "offense", ["qb", "back", "receiver"], **kw) for k, x in vs.items()}
        for k, x in g.items():
            print(yrs, k, f"{100 * x.gain:+.2f} ({100 * x.lo:+.2f} to {100 * x.hi:+.2f})", "" if k == "shipped" else "| over shipped %+.2f (%+.2f to %+.2f)" % tuple(100 * q for q in B.rct.versus(x, g["shipped"])))
else:
    from pcf.core.seal import seal
    from pcf.experts.war import data as WD
    from pcf.experts.war import gate as K
    from pcf.experts.war import project as PR
    from pcf.experts.war import ratings as R

    seal()
    fr = WD.frames()
    on = R.on_field(fr)
    m = R.meta(on)
    raw = R.gate_raw(fr.plays, on, m, WD.SEASONS)
    q = B.P0.filter(c("pass") == 1).select("game_id", "play_id", "interception", "complete_pass", "down")
    pl2 = R.with_field(fr.plays, on).join(q.with_columns(c("play_id").cast(fr.plays.schema["play_id"])), on=["game_id", "play_id"], how="left")
    inc = (c("complete_pass") == 0) & (c("interception").fill_null(0) == 0) & c("receiver_player_id").is_not_null()
    ep = pl2.with_columns(m_=c("epa").filter(inc).mean().over("season", "down"))
    vers = {"new": ep.with_columns(epa=pl.when(c("interception") == 1).then(c("m_")).otherwise(c("epa"))), "capped": ep.with_columns(epa=c("epa").clip(-2, 3.5))}
    units = PR.unit_games(fr.plays)
    wt = PR.weigh(PR.lineup(fr, units), PR.played_from_snaps(fr), units)
    a = PR.add(units, PR.project(wt, R.voe(fr.voe, m), "v", "Pv"))
    wrte = m.filter((c("side") == "o") & c("grp").is_in(["WR", "TE"])).select(R.KEYS)
    w = tuple(range(2018, 2025))
    E = {}
    for nm in ("shipped", "new", "capped"):
        x = raw
        if nm != "shipped":
            t = R.touch(vers[nm], m).join(wrte, on=R.KEYS, how="semi").select(*R.KEYS, nr="rate")
            x = raw.join(t.with_columns(c("season").cast(raw.schema["season"])), on=R.KEYS, how="left").with_columns(rate=c("nr").fill_null(c("rate")))
        g = R.centre(x, "rate").select(*R.KEYS, g="rate")
        k = PR.add(a, PR.project(wt, g, "g", "Pg")).filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null())
        o = k.filter(c("side") == "o")
        E[nm] = K.walk_forward(k, ["uv0", "std", "Pv", "Pg"], w)
        print(nm, "partial r, all %+.4f" % K.partial(k, ["uv0", "std", "Pv"], "Pg")[0], "| offense %+.4f" % K.partial(o, ["uv0", "std", "Pv"], "Pg")[0], flush=True)
    for nm in ("new", "capped"):
        print(nm, "weekly error removed %+.4f%% (%+.4f to %+.4f)" % tuple(100 * z for z in K.error_gain(E["shipped"], E[nm])[:3]))
