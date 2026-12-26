# ruff: noqa: E501
"""Separate rebuild of TEAM_PART_RULES' deciding numbers (polars). Parts: share | movers | without | board."""

import sys

import numpy as np
import polars as pl

D = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
c = pl.col
part = sys.argv[1]
KEEP = ["season", "week", "season_type", "game_id", "posteam", "defteam", "play_type", "epa", "two_point_attempt", "aborted_play", "passer_player_id", "rusher_player_id", "receiver_player_id"]


def load(a, b):
    p = pl.concat([pl.read_parquet(f"{D}pbp/season={s}/*.parquet", columns=KEEP).with_columns(c("epa", "two_point_attempt", "aborted_play").cast(pl.Float64), c("season", "week").cast(pl.Int32)) for s in range(a, b + 1)])
    return p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & (c("two_point_attempt").fill_null(0) == 0))


def qbs(p, half=False):
    ok = p.group_by("season", q="passer_player_id").len().drop_nulls().filter(c("len") >= 25)
    w = pl.lit(0.5 if half else 1.0)
    a = p.filter(c("passer_player_id").is_not_null()).with_columns(q=c("passer_player_id"), v=c("epa") * pl.when(c("receiver_player_id").is_null()).then(1.0).otherwise(w))
    b = p.filter(c("passer_player_id").is_null() & (c("aborted_play").fill_null(0) == 0)).with_columns(q=c("rusher_player_id"), v=c("epa") * w).join(ok, on=["season", "q"], how="semi")
    u = pl.concat([a, b])
    return u.with_columns(v=c("v") - c("v").mean().over("season"))


def wrs(p):
    r = pl.concat([pl.read_parquet(f"{D}rosters/season={s}/*.parquet", columns=["season", "gsis_id", "position"]).with_columns(c("season").cast(pl.Int32)) for s in range(2009, 2025)]).filter(c("position") == "WR").select("season", q="gsis_id").unique()
    u = p.filter(c("receiver_player_id").is_not_null()).with_columns(q=c("receiver_player_id")).join(r, on=["season", "q"], how="semi")
    return u.with_columns(v=c("epa") - c("epa").mean().over("season"))


def tops(u):
    return u.group_by("season", "posteam", "q").len().sort("len", "q").group_by("season", "posteam", maintain_order=True).last().select("season", "posteam", mq="q")


def share(u):
    """Odd weeks against even weeks, both ways round, in place of random halves."""
    u = u.join(tops(u), on=["season", "posteam"]).with_columns(m=c("q") == c("mq"), h=c("week") % 2)
    g = u.group_by("season", "posteam", "m", "h").agg(c("v").mean(), n=pl.len())
    k = ["season", "posteam"]
    rows = []
    for h in (0, 1):
        x = g.filter(c("m") & (c("h") == h)).select(*k, x="v", nx="n").join(g.filter(c("m") & (c("h") != h)).select(*k, y="v", ny="n"), on=k).join(g.filter(~c("m") & (c("h") != h)).select(*k, o="v", no="n"), on=k)
        rows.append(x)
    x = pl.concat(rows).filter((c("nx") >= 5) & (c("ny") >= 5) & (c("no") >= 5)).with_columns(w=c("ny") * c("no") / (c("ny") + c("no")))
    z = c("x") - (c("w") * c("x")).sum() / c("w").sum()
    return x.select((c("w") * z * c("o")).sum() / (c("w") * z * c("y")).sum()).item()


if part == "share":
    print("rebuild, quarterbacks 1999-2008 %.2f" % share(qbs(load(1999, 2008))))
    p = load(2009, 2024)
    print("rebuild, quarterbacks 2009-2024 %.2f, receivers %.2f" % (share(qbs(p)), share(wrs(p))))
if part == "movers":
    u = qbs(load(1999, 2024))
    g = u.group_by("season", "posteam", "q").agg(s=c("v").sum(), n=pl.len())
    main = g.sort("n").group_by("season", "q", maintain_order=True).last()
    t = main.filter(c("n") >= 150).join(main.select(season=c("season") - 1, q="q", new="posteam", y=c("s") / c("n"), ny="n"), on=["season", "q"]).filter((c("ny") >= 100) & (c("new") != c("posteam")))
    o = t.select("season", "posteam", "q").join(g.rename({"q": "z", "season": "yr"}), on="posteam").filter((c("z") != c("q")) & (c("yr") <= c("season")) & (c("yr") >= c("season") - 1)).group_by("season", "posteam", "q").agg(os=c("s").sum(), on=c("n").sum())
    t = t.join(o, on=["season", "posteam", "q"], how="left").fill_null(0).with_columns(r=c("s") / (c("n") + 200), t=c("os") / (c("on") + 200))
    y, w, s = t["y"].to_numpy(), t["ny"].to_numpy(), t["season"].to_numpy()
    e = []
    for cols in (["r"], ["r", "t"]):
        X = np.c_[np.ones(len(y)), t.select(cols).to_numpy()]
        h = np.empty(len(y))
        for k in set(s):
            a = s != k
            h[~a] = X[~a] @ np.linalg.solve((X[a].T * w[a]) @ X[a], (X[a].T * w[a]) @ y[a])
        e.append((w * (y - h) ** 2).sum())
    print("rebuild, movers: %d pairs, error removed %.2f%%" % (len(y), 100 * (1 - e[1] / e[0])))
if part == "without":
    p = load(2012, 2024)
    m = tops(wrs(p))
    ids = pl.read_parquet(f"{D}players/players.parquet", columns=["gsis_id", "pfr_id"]).drop_nulls()
    sn = pl.concat([pl.read_parquet(f"{D}snap_counts/season={s}/*.parquet", columns=["game_id", "pfr_player_id", "offense_snaps"]).with_columns(c("offense_snaps").cast(pl.Float64)) for s in range(2012, 2025)]).filter(c("offense_snaps") > 0).join(ids, left_on="pfr_player_id", right_on="pfr_id").select("game_id", mq="gsis_id", on=pl.lit(1)).unique()
    qb = p.filter(c("passer_player_id").is_not_null()).group_by("season", "posteam", "game_id", "passer_player_id").len().sort("len").group_by("season", "posteam", "game_id", maintain_order=True).last().rename({"passer_player_id": "qb"}).drop("len")
    d = ["season", "defteam"]
    o = p.group_by("season", "week", "game_id", "posteam", "defteam").agg(e=c("epa").sum()).with_columns(e=c("e") - (c("e").sum().over(d) - c("e")) / (pl.len().over(d) - 1))
    o = o.join(qb, on=["season", "posteam", "game_id"]).join(m, on=["season", "posteam"]).join(sn, on=["game_id", "mq"], how="left").with_columns(on=c("on").fill_null(0)).sort("season", "posteam", "week")
    k = ["season", "posteam"]
    o = o.with_columns(before=(c("on") == 1) & (c("on").shift(-1).over(k) == 0), last=c("week") >= c("week").max().over("season"))

    def loss(o, out, keys=k):
        g = o.with_columns(z=out).group_by(keys).agg(a=(~c("z")).sum(), b=c("z").sum(), d=c("e").filter(~c("z")).mean() - c("e").filter(c("z")).mean(), f=(c("on") == 1).sum()).filter((c("a") >= 3) & (c("b") > 0) & (c("f") >= 3)).with_columns(w=c("a") * c("b") / (c("a") + c("b")))
        w, v = g["w"].to_numpy(), g["d"].to_numpy()
        M = np.random.default_rng(1).multinomial(len(w), np.ones(len(w)) / len(w), 2000) * w
        q = np.quantile((M @ v) / M.sum(1), [0.05, 0.95])
        return "%+.2f (%+.2f to %+.2f), %d groups" % ((w * v).sum() / w.sum(), *q, len(w))

    print("top receiver out:", loss(o, c("on") == 0))
    print("   same quarterback both times:", loss(o, c("on") == 0, [*k, "qb"]))
    print("   last week of the season dropped, same quarterback:", loss(o.filter(~c("last")), c("on") == 0, [*k, "qb"]))
    print("   fake date, the game before he went out:", loss(o.filter(c("on") == 1), c("before"), [*k, "qb"]))
if part == "board":
    nm = pl.read_parquet(f"{D}players/players.parquet", columns=["gsis_id", "display_name"]).select(q="gsis_id", name="display_name")
    u = qbs(load(2023, 2024), half=True)
    g = u.group_by("season", "posteam", "q").agg(s=c("v").sum(), n=pl.len())
    x = g.filter((c("season") == 2024) & (c("n") >= 200))
    o = x.select("posteam", "q").join(g.rename({"q": "z"}).drop("season"), on="posteam").filter(c("z") != c("q")).group_by("posteam", "q").agg(os=c("s").sum(), on=c("n").sum())
    x = x.join(o, on=["posteam", "q"], how="left").fill_null(0).with_columns(t=c("os") / (c("on") + 200)).with_columns(adj=c("s") - 0.6 * c("t") * c("n")).with_columns(r0=c("s").rank("ordinal", descending=True), r1=c("adj").rank("ordinal", descending=True)).join(nm, on="q").sort("r1")
    print("a look, 2024, points over average, half credit:")
    for r in x.head(24).iter_rows(named=True):
        print("  %-18s %5.0f -> %5.0f   rank %2d -> %2d   the others: %4d plays %+.3f" % (r["name"], r["s"], r["adj"], r["r0"], r["r1"], r["on"], r["os"] / max(r["on"], 1)))
