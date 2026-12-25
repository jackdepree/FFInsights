# ruff: noqa: E501
"""The strategy chat's separate rebuild of I1222 to I1236, and what VOE's run-defense credit does
with sacks taken out. Part `links`: the 15 links in separate code. Part `voe`: the roster-change test.
Part `war`: the weekly gate. Read-only on shared data. Run: PYTHONPATH=src python <this> links|voe|war"""

import os
import sys

import numpy as np
import polars as pl

D_ = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
os.environ["PCF_DATA_DIR"] = D_
from pcf.experts.voe import data as VD  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402

c = pl.col
P0 = pl.read_parquet(D_ + "interim/voe/outcomes.parquet").filter(c("season") <= 2024)
ON = V.on_with_plays(P0, pl.read_parquet(D_ + "interim/voe/on_field.parquet"))
INFO = V.player_info(ON)
PUB = pl.read_parquet(D_ + "outputs/voe/5d26b18289d74b24b9430fca2c84cdad/history.parquet")
FLOOR = {"qb": 200, "back": 100, "receiver": 50, "rush": 300, "run_d": 300}


def runs_only(p):
    """Tackles for loss count for run defense only on run plays."""
    return p.with_columns(pl.when(c("pass") == 0).then(c(k)).alias(k) for k in VD.RUND_IDS)


P1 = runs_only(P0)


def tables(p):
    t = V.job_tables(p, ON, INFO, near=False, by_group=True)
    o = V.job_tables(p, ON, INFO, near=False, by_group=False)
    return {**{k: o[k] for k in ("qb", "back", "receiver")}, "rush": t["rush"], "run_d": t["run_d"]}


def values(t):
    return {j: V.value(t[j], V.K[j], j in ("qb", "back", "receiver")).select("gsis_id", "season", "v") for j in t}


def resid(y, X):
    return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]


def pc(d, ctl):
    """Partial correlation, centred on position and season."""
    z = d.with_columns((c(k) - c(k).mean().over("group", "season")).alias(k) for k in ["A", "Y", *ctl])
    X = z.select(ctl).to_numpy()
    return float(np.corrcoef(resid(z["A"].to_numpy(), X), resid(z["Y"].to_numpy(), X))[0, 1])


def boot(d, ctl, n=300):
    parts = d.partition_by("gsis_id")
    rng = np.random.default_rng(7)
    return np.quantile([pc(pl.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))]), ctl) for _ in range(n)], [0.05, 0.95])


def pairs(raw, val, job, ing, pos):
    s = lambda x: x.with_columns(c("season").cast(pl.Int32))  # noqa: E731
    r = s(raw[job]).filter(c("n") >= FLOOR[job]).select("gsis_id", "season", R=c("x") / c("n"))
    d = r.join(s(val[job]).rename({"v": "V"}), on=["gsis_id", "season"]).join(s(ing), on=["gsis_id", "season"])
    d = d.join(r.select("gsis_id", season=c("season") - 1, Y="R"), on=["gsis_id", "season"])
    d = d.join(s(INFO.select("gsis_id", "season", "group")), on=["gsis_id", "season"]).filter(c("group").is_in(pos) & (c("season") >= 2016))
    return d.filter(pl.len().over("group") >= 60)


def links():
    sys.path.insert(0, sys.argv[2])
    import ideas as I

    w = pl.read_parquet(D_ + "interim/voe_new_ideas/players.parquet")
    r0, r1 = tables(P0), tables(P1)
    v0, v1 = values(r0), values(r1)
    m = v0["run_d"].join(PUB.filter(c("job") == "run_d").select("gsis_id", "season", "value"), on=["gsis_id", "season"])
    print("published run_d rebuilt, largest gap", (m["v"] - m["value"]).abs().max(), m.height)
    theirs = {r["idea"]: r for r in pl.read_csv(sys.argv[2] + "/results.csv").to_dicts()}
    # four ingredients rebuilt from the plays, to check the session's table
    pa, ru = P0.filter(c("pass") == 1), P0.filter(c("pass") == 0)
    own = {"first_downs": pa.drop_nulls("receiver_player_id").group_by(gsis_id="receiver_player_id", season="season").agg(q=c("first_down").mean(), k=pl.len()),
           "stuffed": ru.drop_nulls("rusher_player_id").group_by(gsis_id="rusher_player_id", season="season").agg(q=(c("yards_gained") <= 0).mean(), k=pl.len())}
    for i in I.IDEAS:
        if "line" in i.jobs:
            continue
        if i.ingredient == "rush_value":
            n = r0["rush"].filter(c("n") >= 300).select("gsis_id", "season")
            ing = v0["rush"].join(n, on=["gsis_id", "season"]).rename({"v": "A"})
        else:
            a, b, fl, y0 = I.INGREDIENTS[i.ingredient]
            ing = w.filter((c("season") >= y0) & (c("season") <= 2024) & c(a).is_not_null() & c(b).is_not_null()).group_by("gsis_id", "season").agg(x=c(a).sum(), n=c(b).sum()).filter(c("n") >= fl).select("gsis_id", "season", A=c("x") / c("n"))
        if i.ingredient in own:
            j = own[i.ingredient].filter(c("k") >= 30).with_columns(c("season").cast(pl.Int32)).join(ing.with_columns(c("season").cast(pl.Int32)), on=["gsis_id", "season"])
            print("   ingredient rebuilt from plays:", i.ingredient, "r", round(j.select(pl.corr("q", "A")).item(), 4))
        for lab, raw, val in (("published", r0, v0), ("runs only", r1, v1)):
            if lab == "runs only" and "run_d" not in i.jobs:
                continue
            ds = [pairs(raw, val, jb, ing, i.positions) for jb in i.jobs]
            pt = sum(pc(d, ["V", "R"]) * d.height for d in ds) / sum(d.height for d in ds)
            lo, hi = boot(ds[0], ["V", "R"]) if len(ds) == 1 else (np.nan, np.nan)
            by = " ".join(f"{g}{pc(ds[-1].filter(c('group') == g), ['V', 'R']):+.2f}" for g in sorted(ds[-1]["group"].unique()))
            print(f"{i.id} {lab:10s} mine {pt:+.3f} ({lo:+.2f} to {hi:+.2f}) n {sum(d.height for d in ds)} | session {theirs[i.id]['link']:+.3f} n {theirs[i.id]['pairs']} | {by}", flush=True)
    team = ON.group_by("gsis_id", "season", "team").len().sort("len", "team", descending=True).unique(["gsis_id", "season"], keep="first").select("gsis_id", "season", "team")
    for lab, raw in (("published", r0), ("runs only", r1)):
        r = raw["run_d"].filter((c("n") >= 300) & (c("season") >= 2016)).join(INFO.select("gsis_id", "season", "group"), on=["gsis_id", "season"]).join(team, on=["gsis_id", "season"]).with_columns(v=c("x") / c("n"))
        q = r.join(r.select("gsis_id", season=c("season") - 1, v2="v", t2="team"), on=["gsis_id", "season"])
        rr = r.join(raw["rush"].filter(c("n") >= 300).select("gsis_id", "season", z=c("x") / c("n")), on=["gsis_id", "season"])
        f = lambda x: round(x.select(pl.corr("v", "v2")).item(), 2)  # noqa: E731
        print(lab, "run_d repeats", f(q), "stayers", f(q.filter(c("team") == c("t2"))), "movers", f(q.filter(c("team") != c("t2"))), "n movers", q.filter(c("team") != c("t2")).height, "| with the rush rate, same season", round(rr.select(pl.corr("v", "z")).item(), 2))


def voe():
    tr = rct.team_rates(P0)
    sums = {}
    for lab, p in (("published", P0), ("runs only", P1)):
        v = values(tables(p))
        s = rct.sums_of(ON, {k: v[k] for k in ("rush", "run_d")})
        sums[lab] = s.filter(c("side") == "defense").with_columns(c("season").cast(pl.Int32)).with_columns(c(pl.Float64).fill_null(0.0))
    for yrs, kw in (("2019-2024", {}), ("2017-2018", {"seasons": rct.EARLIER, "others": True})):
        g = {k: rct.gain(tr, s, "defense", ["rush", "run_d"], **kw) for k, s in sums.items()}
        only = rct.gain(tr, sums["published"], "defense", ["rush"], **kw)
        for k, x in {**g, "rush alone": only}.items():
            print(yrs, k, f"{100 * x.gain:+.2f} ({100 * x.lo:+.2f} to {100 * x.hi:+.2f})")
        for a, b, n in ((g["runs only"], g["published"], "runs only over published"), (g["published"], only, "published over rush alone"), (g["runs only"], only, "runs only over rush alone")):
            print("  ", n, "%+.2f (%+.2f to %+.2f)" % tuple(100 * q for q in rct.versus(a, b)))


def war():
    from pcf.core.seal import seal
    from pcf.experts.war import data as D
    from pcf.experts.war import gate as T
    from pcf.experts.war import project as PR
    from pcf.experts.war import ratings as R

    seal()
    f = D.frames()
    on = R.on_field(f)
    m = R.meta(on)
    g = R.centre(R.gate_raw(f.plays, on, m, D.SEASONS), "rate").select(*R.KEYS, g="rate")
    units = PR.unit_games(f.plays)
    wt = PR.weigh(PR.lineup(f, units), PR.played_from_snaps(f), units)

    def u(v):
        x = PR.add(units, PR.project(wt, R.voe(v, m), "v", "Pv"))
        x = PR.add(x, PR.project(wt, g, "g", "Pg"))
        return x.filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null())

    s = f.voe.schema["season"]
    ppu = PUB.filter((c("job") == "run_d") & (c("value").abs() > 1e-6)).group_by("season").agg(k=(c("points") / c("value")).median()).with_columns(c("season").cast(s))
    new = values(tables(P1))["run_d"].with_columns(c("season").cast(s)).join(ppu, on="season").select("gsis_id", "season", np_=c("v") * c("k"))
    mine = f.voe.filter(c("job") == "run_d").join(new, on=["gsis_id", "season"], how="left").with_columns(points=c("np_").fill_null(0.0))
    print("rows without a rebuilt value", mine["np_"].null_count(), "of", mine.height)
    a, b = u(f.voe), u(pl.concat([f.voe.filter(c("job") != "run_d"), mine.select(f.voe.columns)]))
    cols, walk = ["uv0", "std", "Pv", "Pg"], tuple(range(2018, 2025))
    for lab, x in (("published", a), ("runs only", b)):
        print(lab, "gate WAR beyond VOE %+.3f (%+.3f to %+.3f)" % tuple(T.partial(x, ["uv0", "std", "Pv"], "Pg")[:3]), "| VOE itself %+.3f (%+.3f to %+.3f)" % tuple(T.partial(x, ["uv0", "std"], "Pv")[:3]))
    e = T.error_gain(T.walk_forward(a, cols, walk), T.walk_forward(b, cols, walk))
    print("squared error removed by the fix: %+.3f%% (%+.3f to %+.3f)" % tuple(100 * q for q in e[:3]))


if __name__ == "__main__":
    {"links": links, "voe": voe, "war": war}[sys.argv[1]]()
