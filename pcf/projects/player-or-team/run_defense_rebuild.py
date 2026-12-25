# ruff: noqa: E501
"""The strategy chat's separate check of the VOE and WAR run-defense sessions (RUN_DEFENSE.md).
Own code for the yardstick, the stops, presence and the plus-minus. Parts: count | voe | war | gate."""

import sys

import numpy as np
import polars as pl

part = sys.argv[1]
sys.argv = ["x", "links", "x"]
import ideas_rebuild as B  # noqa: E402

c = pl.col
D = B.D_
P = B.P0.with_columns(c("season").cast(pl.Int32))
ON = B.ON.with_columns(c("season").cast(pl.Int32))
SE = list(range(2016, 2025))


def lineup(v, games=True):
    """team, season, s: sum of share of the defense's plays x last season's value."""
    d = ON.filter(c("side") == "defense")
    tot = d.select("team", "season", *(["game_id"] if games else []), "play_id").unique().group_by("team", "season").len("N")
    u = d.group_by("team", "season", "gsis_id").len("k").join(tot, on=["team", "season"])
    u = u.join(v.select("gsis_id", season=c("season").cast(pl.Int32) + 1, v="v"), on=["gsis_id", "season"])
    return u.group_by("team", "season").agg(s=(c("k") * c("v") / c("N")).sum())


def rates(q, y):
    return q.group_by(team="defteam", season="season").agg(r=-c(y).mean())


def errs(rate, sums, test, others=False):
    d = rate.join(rate.select("team", season=c("season") + 1, last="r"), on=["team", "season"])
    for i, s in enumerate(sums):
        d = d.join(s.rename({"s": f"s{i}"}), on=["team", "season"], how="left")
    d = d.fill_null(0).sort("season", "team")
    f = lambda t, cols: np.column_stack([np.ones(t.height), t.select(cols).to_numpy()])  # noqa: E731
    out = []
    for t in test:
        a = d.filter(c("season") != t) if others else d.filter(c("season") < t)
        b = d.filter(c("season") == t)
        e = {}
        for k, cols in (("e0", ["last"]), ("e1", ["last", *[f"s{i}" for i in range(len(sums))]])):
            w = np.linalg.lstsq(f(a, cols), a["r"].to_numpy(), rcond=None)[0]
            e[k] = (b["r"].to_numpy() - f(b, cols) @ w) ** 2
        out.append(b.select("team", "season").with_columns(e0=pl.Series(e["e0"]), e1=pl.Series(e["e1"])))
    return pl.concat(out)


def line(lab, a, b=None):
    x = a if b is None else a.join(b.select("team", "season", o="e1"), on=["team", "season"])
    ref = "e0" if b is None else "o"
    g = x.group_by("team").agg(n=(c(ref) - c("e1")).sum(), d=c("e0").sum())
    n, d = g["n"].to_numpy(), g["d"].to_numpy()
    w = np.random.default_rng(3).multinomial(len(n), np.ones(len(n)) / len(n), 4000)
    q = np.quantile((w @ n) / (w @ d), [0.05, 0.95]) * 100
    print(f"{lab:46s} {100 * n.sum() / d.sum():+.2f} ({q[0]:+.2f} to {q[1]:+.2f})", flush=True)


T, E = range(2019, 2025), (2017, 2018)
raw0, raw1 = B.tables(B.P0), B.tables(B.P1)
v0, v1 = B.values(raw0), B.values(raw1)

if part == "count":
    from pcf.experts.voe import ladder as L
    from pcf.experts.voe import rct

    d = ON.filter(c("side") == "defense")
    a = d.group_by("team", "season").agg(bad=c("play_id").n_unique(), good=pl.struct("game_id", "play_id").n_unique())
    print("snaps counted, median", a["bad"].median(), "real", a["good"].median(), "ratio range", (a["bad"] / a["good"]).min(), (a["bad"] / a["good"]).max())
    y = rates(P, "resid")
    for lab, g in (("as shipped", False), ("counted right", True)):
        for nm, v in (("published", v0), ("runs only", v1)):
            line(f"defense test, {lab}, {nm}", errs(y, [lineup(v["rush"], g), lineup(v["run_d"], g)], T))
    inp = L.Inputs(B.P0, pl.read_parquet(D + "interim/voe/on_field.parquet"))
    vals = inp.vals(*L.OFF_CFG[:3])
    side = inp.on.group_by("team", "season", "side", "gsis_id", "group").agg(n_on=pl.len().cast(pl.Float64))
    tot = inp.on.group_by("team", "season", "side").agg(n_team=pl.struct("game_id", "play_id").n_unique().cast(pl.Float64))
    w = side.join(tot, on=["team", "season", "side"])
    for lab, ww in (("as shipped", None), ("counted right", w)):
        s = rct.sums_of(inp.on, {k: vals[k] for k in L.OFF}, weights=ww)
        g = rct.gain(inp.tr, s, "offense", list(L.OFF))
        print(f"offense test, {lab}: {100 * g.gain:+.2f} ({100 * g.lo:+.2f} to {100 * g.hi:+.2f})")
    raise SystemExit

if part == "gate":
    from pcf.core.seal import seal
    from pcf.experts.war import data as WD
    from pcf.experts.war import gate as G
    from pcf.experts.war import project as PR
    from pcf.experts.war import ratings as R

    seal()
    f = WD.frames()
    on = R.on_field(f)
    m = R.meta(on)
    g = R.centre(R.gate_raw(f.plays, on, m, WD.SEASONS), "rate").select(*R.KEYS, g="rate")
    x = pl.read_parquet(D + "interim/war_run_value/values_succ.parquet").filter(c("side") == "d")
    print("readers", x["reader"].unique().to_list())
    units = PR.unit_games(f.plays)
    wt = PR.weigh(PR.lineup(f, units), PR.played_from_snaps(f), units)
    a = PR.add(PR.add(units, PR.project(wt, R.voe(f.voe, m), "v", "Pv")), PR.project(wt, g, "g", "Pg"))
    for rd in sorted(x["reader"].unique().to_list()):
        r = x.filter(c("reader") == rd).select("pid", c("season").cast(g.schema["season"]), "side", r="value").unique(["pid", "season", "side"])
        k = PR.add(a, PR.project(wt, r.select(*R.KEYS, "r"), "r", "Pr")).filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null())
        base, w = ["uv0", "std", "Pv", "Pg"], tuple(range(2018, 2025))
        k = k.with_columns(Pr=pl.when(c("side") == "d").then(c("Pr")).otherwise(0.0).fill_null(0.0))
        e = G.error_gain(G.walk_forward(k, base, w), G.walk_forward(k, [*base, "Pr"], w))
        print(rd, "weekly squared error removed %+.3f%% (%+.3f to %+.3f)" % tuple(100 * q for q in e[:3]), "| partial r %+.3f (%+.3f to %+.3f)" % tuple(G.partial(k, base, "Pr")[:3]))
    raise SystemExit

# runs, success, expected success from earlier seasons' cells (2010 on)
A = pl.read_parquet(D + "interim/voe/plays.parquet").filter((c("season") <= 2024) & (c("play_type") == "run")).with_columns(c("season").cast(pl.Int32))
cell = [c("down").alias("d_"), c("ydstogo").cut([1, 3, 6, 9, 10]).cast(pl.String).alias("y_"), (c("yardline_100") // 20).alias("f_")]
need = pl.when(c("down") == 1).then(0.4).when(c("down") == 2).then(0.5).otherwise(1.0) * c("ydstogo")
A = A.with_columns(suc=(c("yards_gained") >= need).cast(pl.Float64)).with_columns(cell)
xs = pl.concat([A.filter(c("season") < s).group_by("d_", "y_", "f_").agg(x=c("suc").mean()).with_columns(season=pl.lit(s, pl.Int32)) for s in SE])
Q = A.filter(c("season") >= 2016).join(xs, on=["d_", "y_", "f_", "season"], how="left").with_columns(so=c("suc") - c("x").fill_null(c("suc").mean()))
Y = rates(Q, "so")
print("runs", Q.height)

if part == "voe":
    ids = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id"]
    tf = B.VD.RUND_IDS

    def cr(q, cols):
        return pl.concat([q.select("game_id", "play_id", "season", gsis_id=k) for k in cols]).drop_nulls().unique()

    t, st = cr(Q, tf), cr(Q.filter(c("suc") == 0), ids).join(cr(Q, tf), on=["game_id", "play_id", "gsis_id"], how="anti")
    pr = []
    for s in SE:
        q = A.filter((c("season") < s) & (c("season") >= s - 6)).with_columns(a=pl.any_horizontal([c(k).is_not_null() for k in tf]).cast(pl.Float64))
        q = q.with_columns(b=((c("suc") == 0) & (c("a") == 0) & pl.any_horizontal([c(k).is_not_null() for k in ids])).cast(pl.Float64), fail=1 - c("suc")).drop_nulls("epa")
        b = np.linalg.lstsq(np.column_stack([np.ones(q.height), q["a"], q["b"]]), q["epa"].to_numpy(), rcond=None)[0]
        pr.append({"season": s, "pa": -b[1], "pb": -b[2], "pf": -np.polyfit(q["fail"].to_numpy(), q["epa"].to_numpy(), 1)[0]})
    pr = pl.DataFrame(pr).with_columns(c("season").cast(pl.Int32))
    od = ON.filter((c("side") == "defense") & (c("play_type") == "run"))
    n = od.group_by("gsis_id", "season").len("n").join(B.INFO.select("gsis_id", c("season").cast(pl.Int32), "group"), on=["gsis_id", "season"])
    z = n.join(t.group_by("gsis_id", "season").len("t"), on=["gsis_id", "season"], how="left").join(st.group_by("gsis_id", "season").len("st"), on=["gsis_id", "season"], how="left").fill_null(0).join(pr, on="season")
    z = z.with_columns(k=c("t") * c("pa") + c("st") * c("pb"))
    z = z.with_columns(v2=(c("k") - c("n") * (c("k").sum() / c("n").sum()).over("season", "group")) / (c("n") + 300))
    # presence: his team's runs without him less with him
    g = od.join(Q.select("game_id", "play_id", "so"), on=["game_id", "play_id"]).group_by("gsis_id", "season", "team").agg(k=pl.len(), a=c("so").sum())
    tt = Q.group_by(team="defteam", season="season").agg(N=pl.len(), S=c("so").sum())
    g = g.join(tt, on=["team", "season"]).with_columns(off=c("N") - c("k")).filter(c("off") > 0).with_columns(diff=(c("S") - c("a")) / c("off") - c("a") / c("k"), ne=c("k") * c("off") / c("N"))
    g = g.group_by("gsis_id", "season").agg(diff=(c("diff") * c("k")).sum() / c("k").sum(), ne=c("ne").sum(), k=c("k").sum(), off=c("off").sum())
    s2 = float(Q["so"].var())
    ks = {2016: 300.0}
    for s in SE[1:]:
        h = g.filter((c("season") < s) & (c("k") >= 100) & (c("off") >= 100))
        tau = float(h["diff"].var() - (s2 / h["ne"]).mean())
        ks[s] = s2 / tau if tau > 0 else np.inf
    print("presence shrinkage k by season", {k: round(v) if np.isfinite(v) else v for k, v in ks.items()})
    g = g.with_columns(K=c("season").replace_strict(ks, return_dtype=pl.Float64)).with_columns(pres=c("diff") * c("ne") / (c("ne") + c("K")))
    z = z.join(g.select("gsis_id", "season", "pres"), on=["gsis_id", "season"], how="left").with_columns(v4=c("v2") + c("pres").fill_null(0) * c("pf"))
    th = pl.read_parquet(D + "interim/voe_run_defense/values.parquet")
    print("versions saved", th["version"].unique().sort().to_list())
    for a, b in (("v2", "V2"), ("v4", "V4")):
        j = z.filter(c("n") >= 200).join(th.filter(c("version") == b).select("gsis_id", "season", o="v"), on=["gsis_id", "season"])
        print(b, "mine against the session's, r", round(j.select(pl.corr(a, "o")).item(), 3), j.height)
    S = {"V0": lineup(v0["run_d"], False), "V1": lineup(v1["run_d"], False), "V2": lineup(z.select("gsis_id", "season", v="v2"), False), "V4": lineup(z.select("gsis_id", "season", v="v4"), False), "V3 (theirs)": lineup(th.filter(c("version") == "V3"), False)}
    for w, tst, o in (("2019-24", T, False), ("2017-18", E, True)):
        e = {k: errs(Y, [s], tst, o) for k, s in S.items()}
        for k in e:
            line(f"{w} run yardstick {k}", e[k])
        for k in ("V2", "V4", "V3 (theirs)"):
            line(f"{w}   {k} over V1", e[k], e["V1"])
    R_ = rates(P, "resid")
    e3, e0 = (errs(R_, [lineup(v0["rush"], False), S[k]], T) for k in ("V3 (theirs)", "V0"))
    line("published test V3 over V0", e3, e0)

if part == "war":
    from scipy.sparse import csr_matrix, identity
    from scipy.sparse.linalg import cg

    th = pl.read_parquet(D + "interim/war_run_value/values_succ.parquet").filter(c("side") == "d")
    print(th.group_by("reader", "season").agg(c("h").first(), c("lam").first()).sort("reader", "season").filter(c("season").is_in([2016, 2018, 2024])).to_dicts())
    of = ON.filter(c("play_type") == "run").select("game_id", "play_id", "season", "gsis_id", "side", "group")
    got = []
    for s in SE:
        yrs = list(range(max(2016, s - 2), s + 1)) if s >= 2018 else [s]
        lam = 1000 if s >= 2018 else 2000
        q = Q.filter(c("season").is_in(yrs)).with_row_index("row")
        o = of.join(q.select("game_id", "play_id", "row", "so"), on=["game_id", "play_id"]).with_columns(key=c("side") + c("gsis_id"))
        keys = o["key"].unique().sort()
        o = o.join(pl.DataFrame({"key": keys}).with_row_index("col"), on="key")
        X = csr_matrix((np.ones(o.height), (o["row"].to_numpy(), o["col"].to_numpy())), shape=(q.height, len(keys)))
        y = q["so"].to_numpy() - q["so"].mean()
        b, _ = cg(X.T @ X + lam * identity(len(keys)), X.T @ y, rtol=1e-6)
        r = pl.DataFrame({"key": keys, "b": -b}).filter(c("key").str.starts_with("defense")).with_columns(gsis_id=c("key").str.replace("^defense", ""), season=pl.lit(s, pl.Int32))
        now = B.INFO.filter(c("season") == s).select("gsis_id", "group")
        got.append(r.join(now, on="gsis_id").with_columns(v=c("b") - c("b").mean().over("group")).select("gsis_id", "season", "group", "v"))
    M = pl.concat(got)
    n = ON.filter((c("side") == "defense") & (c("play_type") == "run")).group_by("gsis_id", "season").len("n")
    ch = "chosen" if "chosen" in th["reader"].unique().to_list() else th["reader"][0]
    j = M.join(th.filter(c("reader") == ch).select(gsis_id="pid", season="season", o="value"), on=["gsis_id", "season"]).join(n, on=["gsis_id", "season"]).filter(c("n") >= 200)
    print("mine against the session's", ch, "r", round(j.select(pl.corr("v", "o")).item(), 3), j.height)
    S1, S2, S3 = lineup(M, False), lineup(v1["run_d"], False), lineup(th.filter(c("reader") == ch).select(gsis_id="pid", season="season", v="value"), False)
    for w, tst, o in (("2019-24", T, False), ("2020-24", range(2020, 2025), False), ("2017-18", E, True)):
        a, b, d_ = (errs(Y, [x], tst, o) for x in (S1, S2, S3))
        line(f"{w} run value, mine", a)
        line(f"{w} run value, theirs", d_)
        line(f"{w} mine over tackles for loss", a, b)
    pc = j.with_columns(p=(c("v").rank() / pl.len() * 100).over("season", "group").round(0))
    for i, nm in (("00-0032424", "Reader"), ("00-0036621", "Bolton"), ("00-0035718", "Williams"), ("00-0032762", "Chris Jones")):
        print(nm, dict(pc.filter(c("gsis_id") == i).sort("season").select("season", "p").iter_rows()))
