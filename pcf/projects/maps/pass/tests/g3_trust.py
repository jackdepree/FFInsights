# ruff: noqa: E501
"""H316: is it trust between passer and receiver?

Part 1 (the CEO's reading), 2016-2024: each receiver's targets per throw he was on the field for, less what
his position, playing time, years and last season's efficiency and separation predict (fit on earlier
seasons). Is a QB's split more uneven than chance, is that his own trait (movers against new QBs on the
same team), and does a favoured pair stay favoured?

Part 2, 2006-2024: do throws the pair has already shared go with better results, with both men held?
"""

import common as K
import numpy as np
import polars as pl
from common import c, say
from sklearn.ensemble import HistGradientBoostingRegressor

ELIGIBLE = ["WR", "TE", "RB", "FB"]
rng = np.random.default_rng(16)


def throws(seasons):
    return K.pbp(seasons).filter(c("play_type") == "pass", c("two_point_attempt").fill_null(0) == 0, c("sack") == 0,
                                 c("receiver_player_id").is_not_null(), c("passer_player_id").is_not_null(), c("epa").is_not_null()
                                 ).select("game_id", "play_id", "season", "week", c("posteam").alias("team"), c("passer_player_id").alias("qb"),
                                          c("receiver_player_id").alias("rec"), "epa", "interception", "air_yards", "yards_gained", "passer_player_name")


def rates():
    t = throws(range(2015, K.LAST + 1))
    pos = K.raw("weekly_rosters", range(2016, K.LAST + 1)).group_by("season", c("gsis_id").alias("rec")).agg(
        c("position").mode().first(), c("years_exp").max())
    part = K.participation(range(2016, K.LAST + 1)).select("game_id", "play_id", "offense_players")
    on = t.join(part, on=["game_id", "play_id"]).filter(c("offense_players").is_not_null(), c("offense_players") != "")
    on = on.with_columns(c("offense_players").str.split(";").alias("p")).explode("p").with_columns(c("p").str.strip_chars())
    on = on.join(pos, left_on=["season", "p"], right_on=["season", "rec"]).filter(c("position").is_in(ELIGIBLE))
    r = on.group_by("season", "team", "qb", c("p").alias("rec")).agg(pl.len().alias("n"), (c("p") == c("rec")).sum().alias("targets"),
                                                                       c("position").first(), c("years_exp").first())
    qb_n = t.group_by("season", "team", "qb").agg(pl.len().alias("qb_throws"), c("passer_player_name").first())
    prior = t.group_by("season", "rec").agg((c("yards_gained").sum() / pl.len()).alias("ypt"), pl.len().alias("prior_targets")
                                            ).with_columns(c("season") + 1, ((c("ypt") * c("prior_targets") + 7.0 * 30) / (c("prior_targets") + 30)).alias("ypt"))
    sep = pl.read_parquet(K.DATA / "raw" / "nflverse" / "ngs_receiving" / "ngs_receiving.parquet").filter(
        c("season") <= K.LAST, c("week") == 0, c("season_type") == "REG").select((c("season") + 1).cast(pl.Int32).alias("season"), c("player_gsis_id").alias("rec"), c("avg_separation").alias("sep"))
    r = r.join(qb_n, on=["season", "team", "qb"]).join(prior.select(c("season").cast(pl.Int32), "rec", "ypt"), on=["season", "rec"], how="left").join(sep, on=["season", "rec"], how="left")
    r = r.with_columns(c("sep").fill_null(-1.0), c("ypt").fill_null(-1.0), c("years_exp").fill_null(-1), (c("targets") / c("n")).alias("rate"), (c("n") / c("qb_throws")).alias("play"), c("position").replace_strict({"WR": 0, "TE": 1, "RB": 2, "FB": 3}).alias("pos"))
    feats = ["pos", "play", "years_exp", "ypt", "sep"]
    out = []
    for s in range(2017, K.LAST + 1):
        tr, te = r.filter(c("season") < s), r.filter(c("season") == s)
        m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.03, max_leaf_nodes=15, min_samples_leaf=80).fit(
            tr.select(feats).to_numpy().astype(float), tr["rate"].to_numpy(), sample_weight=tr["n"].to_numpy())
        e = np.clip(m.predict(te.select(feats).to_numpy().astype(float)), 0.01, 0.6)
        out.append(te.with_columns(pl.Series("exp", e)))
    return pl.concat(out).with_columns((c("rate") - c("exp")).alias("r"))


def uneven(r, col="r"):
    """Spread of a QB-season's target split around what was expected, less what chance alone would give."""
    return r.filter(c("n") >= 50, c("qb_throws") >= 200).group_by("season", "team", "qb").agg(
        (((c(col) ** 2 - c("exp") * (1 - c("exp")) / c("n")) * c("n")).sum() / c("n").sum()).alias("u"), c("passer_player_name").first(), pl.len().alias("receivers")
    ).with_columns((c("u") - c("u").mean().over("season")).alias("v")).sort("season", "team", "qb")


def link(p, col="v"):
    a, b = p[col].to_numpy(), p[col + "_n"].to_numpy()
    lo, hi = K.boot_stat(lambda i: K.corr(a[i], b[i]), p["key"])
    null = [K.corr(a, rng.permutation(b)) for _ in range(19)]
    return f"{K.corr(a, b):+.2f} [{lo:+.2f}, {hi:+.2f}] ({p.height} pairs; copies up to {max(null):+.2f})"


def part1():
    r = rates()
    u = uneven(r)
    say(f"Part 1: {r.height} passer-receiver-seasons 2017-2024; {u.height} QB-seasons with 200+ throws.")
    say(f"  Spread beyond chance, average: {np.sqrt(max(float(u['u'].mean()), 0)):.3f} targets a throw on the field (the average rate is {float(r['targets'].sum() / r['n'].sum()):.3f}).")
    nxt = u.with_columns(c("season") - 1)
    main_qb = u.sort("receivers", descending=True).unique(["season", "team"], keep="first")
    kept = u.join(nxt, on=["season", "qb"], suffix="_n").with_columns(c("qb").alias("key"))
    newqb = main_qb.join(main_qb.with_columns(c("season") - 1), on=["season", "team"], suffix="_n").filter(c("qb") != c("qb_n")).with_columns(c("team").alias("key"))
    say("  Does the unevenness repeat next season?")
    say(f"    same QB, same team: {link(kept.filter(c('team') == c('team_n')))}")
    say(f"    same QB, new team (his own trait): {link(kept.filter(c('team') != c('team_n')))}")
    say(f"    same team, new QB: {link(newqb)}")
    names = r.group_by("qb", "season").agg(c("passer_player_name").first())
    for size in (0.0, 0.03, 0.06):
        q = np.unique(r["qb"].to_numpy().astype(str), return_inverse=True)[1]
        trait = np.abs(rng.standard_normal(q.max() + 1))[q]
        planted = r.with_columns(pl.Series("x", r["r"].to_numpy() + size * trait * rng.choice([-1, 1], r.height)))
        pu = uneven(planted, "x")
        pk = pu.join(pu.with_columns(c("season") - 1), on=["season", "qb"], suffix="_n")
        say(f"    planted: a QB trait of {size:.2f} extra spread -> same-QB repeat {K.corr(pk['v'], pk['v_n']):+.2f}")
    say("  Does a favoured pair stay favoured (leftover rate, this season and next, 50+ throws on field both)?")
    q = r.filter(c("n") >= 50)
    pair = q.join(q.with_columns(c("season") - 1), on=["season", "rec"], suffix="_n").with_columns(c("rec").alias("key"), c("r").alias("v"), c("r_n").alias("v_n"))
    same, diff = pair.filter(c("qb") == c("qb_n"), c("team") == c("team_n")), pair.filter(c("qb") != c("qb_n"), c("team") == c("team_n"))
    moved = pair.filter(c("qb") == c("qb_n"), c("team") != c("team_n"))
    say(f"    same receiver, same QB: {link(same)}")
    say(f"    same receiver, same team, new QB: {link(diff)}")
    say(f"    same receiver and QB on a new team: {moved.height} pairs" + (f": {link(moved)}" if moved.height >= 15 else " (too few)"))
    a, b = same, diff
    d = K.corr(a["v"], a["v_n"]) - K.corr(b["v"], b["v_n"])
    boots = []
    keys = np.unique(pair["key"].to_numpy().astype(str))
    ga, gb = {k: [] for k in keys}, {k: [] for k in keys}
    for i, k in enumerate(a["key"].to_list()):
        ga[k].append(i)
    for i, k in enumerate(b["key"].to_list()):
        gb[k].append(i)
    for _ in range(1000):
        t = keys[rng.integers(0, len(keys), len(keys))]
        ia, ib = np.concatenate([ga[k] for k in t]).astype(int), np.concatenate([gb[k] for k in t]).astype(int)
        boots.append(K.corr(a["v"].to_numpy()[ia], a["v_n"].to_numpy()[ia]) - K.corr(b["v"].to_numpy()[ib], b["v_n"].to_numpy()[ib]))
    lo, hi = np.percentile(boots, [5, 95])
    say(f"    same QB less new QB: {d:+.2f} [{lo:+.2f}, {hi:+.2f}]")
    ranked = u.with_columns(c("v").rank(descending=True).over("season").alias("rank"), pl.len().over("season").alias("of"))
    rod = ranked.filter(c("qb") == "00-0023459").sort("season")
    say("  Rodgers, read after the measure was fixed (rank 1 = most uneven split that season): " +
        ", ".join(f"{x['season']} {int(x['rank'])} of {x['of']}" for x in rod.iter_rows(named=True)))
    del names
    pays(pair)


def pays(pair):
    """Does knowing the QB is the same improve the forecast of a receiver's leftover rate next season?"""
    a, q, season = pair["v"].to_numpy(), (pair["qb"] == pair["qb_n"]).to_numpy().astype(float), pair["season"].to_numpy()

    def score(flag):
        d0, d1, who = [], [], []
        for s in range(2019, K.LAST):
            tr, te = season < s, season == s
            m = lambda i, two: np.column_stack([np.ones(i.sum()), a[i], *([flag[i], a[i] * flag[i]] if two else [])])  # noqa: E731
            y, yt = pair["v_n"].to_numpy()[tr], pair["v_n"].to_numpy()[te]
            d0.append((yt - m(te, False) @ np.linalg.lstsq(m(tr, False), y, rcond=None)[0]) ** 2)
            d1.append((yt - m(te, True) @ np.linalg.lstsq(m(tr, True), y, rcond=None)[0]) ** 2)
            who.append(pair["rec"].to_numpy()[te])
        d0, d1 = np.concatenate(d0), np.concatenate(d1)
        return 100 * (d0 - d1).sum() / d0.sum(), d0 - d1, d0, np.concatenate(who)

    v, diff, base, who = score(q)
    lo, hi = K.boot_ratio(diff, base, K.codes(who))
    null = [score(rng.permutation(q))[0] for _ in range(19)]
    say(f"  Pays (leftover rate next season, fit on earlier seasons, scored 2019-2023): knowing the QB stays removes {v:+.2f}% of squared error [{100 * lo:+.2f}, {100 * hi:+.2f}]; copies up to {max(null):+.2f}%")


def demean(z, cells, rounds=60):
    for _ in range(rounds):
        for g, n in cells:
            for j in range(z.shape[1]):
                z[:, j] -= (np.bincount(g, z[:, j]) / n)[g]
    return z


class Within:
    def __init__(self, d, cells):
        self.cells = [(g, np.bincount(g)) for g in cells]
        self.rec = K.codes(d["rec"])

    def fit(self, y, xs, boot=False):
        z = demean(np.column_stack([y, *xs]).astype(float), self.cells)
        x, t = z[:, 1:], z[:, 0]
        b = np.linalg.lstsq(x, t, rcond=None)[0]
        if not boot:
            return b[0]
        r = self.rec
        order = np.argsort(r, kind="stable")
        rows = np.split(order, np.flatnonzero(np.diff(r[order])) + 1)
        xx = np.array([x[i].T @ x[i] for i in rows])
        xy = np.array([x[i].T @ t[i] for i in rows])
        out = []
        for _ in range(1000):
            s = rng.integers(0, len(rows), len(rows))
            out.append(np.linalg.lstsq(xx[s].sum(0), xy[s].sum(0), rcond=None)[0][0])
        return b[0], np.percentile(out, [5, 95])


def shuffle_within(x, g):
    s = x.copy()
    order = np.argsort(g, kind="stable")
    for i in np.split(order, np.flatnonzero(np.diff(g[order])) + 1):
        s[i] = s[rng.permutation(i)]
    return s


def part2():
    t = throws(range(2006, K.LAST + 1)).sort("season", "week", "game_id", "play_id")
    t = t.with_columns(pl.int_range(pl.len()).over("qb", "rec").alias("so_far"), pl.int_range(pl.len()).over("qb", "rec", "season").alias("this_season"))
    t = t.with_columns((c("so_far") - c("this_season")).alias("before"), (c("season") - c("season").min().over("rec")).alias("exp"),
                       (c("season") - c("season").min().over("qb")).alias("qexp"))
    t = t.filter(c("season") >= 2009)  # three seasons of history behind every pair count
    ft = K.ftn().select("game_id", "play_id", c("is_contested_ball").alias("contested"))
    t = t.join(ft, on=["game_id", "play_id"], how="left")
    say(f"\nPart 2: {t.height} targets 2009-2024. Effect of the pair's shared throws, per doubling-scale unit (log of 1 + throws).")

    def cell(d, *cols):
        return K.codes(["|".join(map(str, v)) for v in zip(*[d[x].to_list() for x in cols], strict=True)])

    specs = [("shared so far, receiver-season and QB-season held", ["so_far"], [("rec", "season"), ("qb", "season"), ("week",)], []),
             ("shared before this season, receiver and QB careers held, plus season and years in the league", ["before"], [("rec",), ("qb",), ("season", "week")], ["exp", "qexp"])]
    for label, (col,), held, extra in specs:
        say(f"\n  {label}:")
        outs = [("points added a target", t, "epa", 1.0), ("interceptions, points of share", t, "interception", 100.0),
                ("contested (tight-window) tries, points of share, 2022-24", t.filter(c("contested").is_not_null()), "contested", 100.0),
                ("points added on contested tries, 2022-24", t.filter(c("contested") == True), "epa", 1.0)]  # noqa: E712
        for name, d, target, k in outs:
            y = d[target].cast(pl.Float64).fill_null(0).to_numpy() * k
            x = np.log1p(d[col].to_numpy().astype(float))
            ex = [d[e].to_numpy().astype(float) for e in extra]
            w = Within(d, [cell(d, *h) for h in held])
            b, (lo, hi) = w.fit(y, [x, *ex], boot=True)
            qs = cell(d, "qb", "season")
            null = []
            for _ in range(19):
                if col == "before":  # move whole pair histories between receivers of the same QB-season
                    pairs = d.select("qb", "season", "rec", col).unique(["qb", "season", "rec"], maintain_order=True)
                    s = shuffle_within(pairs[col].to_numpy().copy(), cell(pairs, "qb", "season"))
                    xs = np.log1p(d.join(pairs.with_columns(pl.Series("s", s)).drop(col), on=["qb", "season", "rec"], how="left", maintain_order="left")["s"].to_numpy().astype(float))
                else:
                    xs = np.log1p(shuffle_within(d[col].to_numpy().copy(), qs))
                null.append(w.fit(y, [xs, *ex]))
            say(f"    {name}: {b:+.3f} [{lo:+.3f}, {hi:+.3f}]; copies {min(null):+.3f} to {max(null):+.3f}; ({d.height} targets)")
            if name == "points added a target":
                say(f"      from no shared throws to 100: {b * np.log(101):+.3f} points a target")
                for size in (0.0, 0.02):
                    say(f"      planted: {size:.2f} a unit added to the real data -> estimate moves {w.fit(y + size * x, [x, *ex]) - b:+.3f}")
                    say(f"      planted on a shuffled history: {size:.2f} -> {np.mean([w.fit(y + size * xs2, [xs2, *ex]) for xs2 in [np.log1p(shuffle_within(d[col].to_numpy().copy(), qs)) for _ in range(5)]]):+.3f}")
    new, old = t.filter((c("before") == 0) | (c("before") >= 50)), None
    y = new["epa"].to_numpy()
    x = (new["before"] >= 50).cast(pl.Float64).to_numpy()
    w = Within(new, [cell(new, "rec"), cell(new, "qb"), cell(new, "season", "week")])
    b, (lo, hi) = w.fit(y, [x, new["exp"].to_numpy().astype(float), new["qexp"].to_numpy().astype(float)], boot=True)
    say(f"\n  Established pair (50+ throws before the season) against a brand-new one, same receiver and same QB: {b:+.3f} [{lo:+.3f}, {hi:+.3f}] points a target ({int(x.sum())} established, {int((1 - x).sum())} new)")


if __name__ == "__main__":
    part1()
    part2()
