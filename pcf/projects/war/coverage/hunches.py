"""H400-H404 and I1620 (RULES.md). Each plants its size first and opens the answer only
if 60%+ is found.

Run from pcf/: python -u projects/war/coverage/hunches.py > projects/war/coverage/hunches.txt
"""

from statistics import NormalDist

import numpy as np
import polars as pl
from common import (
    OUT,
    YEARS,
    D,
    boot,
    c,
    defense_on,
    dropbacks,
    fit,
    gain,
    main_position,
    one,
    pfr_def,
    ranges,
    see_gain,
    verdict,
    walk,
)

VOE = f"{D}/outputs/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet"
WAR = f"{D}/outputs/war/2793e2786d7645f1a76142f18ca3629c/history.parquet"
MIN = 200
TEST = (2020, 2021, 2022, 2023)
SEEN = 0.60
MAN, TWO_HIGH = ("COVER_0", "COVER_1"), ("COVER_2", "COVER_4", "COVER_6")


def build():
    db = dropbacks(YEARS)
    passer = (
        db.drop_nulls("passer_player_id")
        .group_by("game_id", "posteam", "passer_player_id")
        .len()
        .sort("len", "passer_player_id", descending=True)
    )
    passer = passer.unique(["game_id", "posteam"], keep="first", maintain_order=True).select(
        "game_id", "posteam", qb="passer_player_id"
    )
    db = db.join(passer, on=["game_id", "posteam"], how="left").with_columns(
        cov=c("defense_coverage_type").fill_null("NONE"),
        band=pl.when(c("time_to_throw").is_null())
        .then(pl.lit("none"))
        .when(c("time_to_throw") < 2.5)
        .then(pl.lit("quick"))
        .when(c("time_to_throw") < 3)
        .then(pl.lit("mid"))
        .otherwise(pl.lit("long")),
        zone=(c("defense_man_zone_type").fill_null("") == "ZONE_COVERAGE"),
    )
    on = defense_on(YEARS).join(
        db.select(
            "game_id", "play_id", "posteam", "defteam", "qb", "cov", "band", "zone", "epa", "week"
        ),
        on=["game_id", "play_id"],
    )
    man = main_position(on)
    on = on.join(man.select("pid", "season", "grp"), on=["pid", "season"], how="left")
    t = pl.read_parquet(OUT / "throws.parquet")
    p = pl.read_parquet(OUT / "probs.parquet").select("row", "pid", "p")
    p = p.join(
        t.select("row", "game_id", "play_id", "cp", "comp", "yards", "time_to_throw"), on="row"
    )
    return db, on, man, p


def seasons_table(db, on, man, p, group):
    """One row per man-season of the group: PFR totals, coverage snaps, expected targets,
    EPA with him on."""
    mine = on.filter(c("grp") == group) if group else on
    mine = mine.filter(c("season") >= 2018)
    pg = pfr_def(YEARS)
    games = mine.group_by("pid", "season", "game_id").agg(
        snaps=pl.len(), posteam=c("posteam").first(), qb=c("qb").first()
    )
    games = games.join(pg.drop("season"), on=["game_id", "pid"], how="left").with_columns(
        c("tgt", "cmp", "yds", "td", "prs").fill_null(0)
    )
    s = games.group_by("pid", "season").agg(
        c("snaps", "tgt", "cmp", "yds", "td", "prs").sum(), games=pl.len()
    )
    on_epa = mine.group_by("pid", "season").agg(epa=c("epa").mean())
    s = s.join(on_epa, on=["pid", "season"]).join(
        man.select("pid", "season", "team"), on=["pid", "season"]
    )
    return s, games, mine


def expected_targets(on, games, mine, p, keys, season_games):
    """Expected targets: league rate of the group per snap in each kind of play (keys), times the
    quarterback-and-offense habit at corners in OTHER games (pulled 500 snaps toward the league)."""
    throw = p.join(
        mine.select("game_id", "play_id", "pid", "season", *keys), on=["game_id", "play_id", "pid"]
    )
    mass = throw.group_by("season", *keys).agg(m=c("p").sum())
    snaps = mine.group_by("season", *keys).len()
    rate = snaps.join(mass, on=["season", *keys], how="left").with_columns(
        r=c("m").fill_null(0) / c("len")
    )
    exp = (
        mine.join(rate.select("season", *keys, "r"), on=["season", *keys], how="left")
        .group_by("pid", "season", "game_id")
        .agg(e=c("r").sum())
    )
    if season_games is None:
        return exp.group_by("pid", "season").agg(e=c("e").sum())
    g = season_games
    g = g.with_columns(
        (c("T").sum().over("season", "qb", "posteam") - c("T")).alias("oT"),
        (c("S").sum().over("season", "qb", "posteam") - c("S")).alias("oS"),
        (c("T").sum().over("season") / c("S").sum().over("season")).alias("lg"),
    )
    g = g.with_columns(f=((c("oT") + 500 * c("lg")) / (c("oS") + 500)) / c("lg"))
    exp = exp.join(games.select("pid", "game_id", "posteam", "qb"), on=["pid", "game_id"]).join(
        g.select("game_id", "posteam", "qb", "f"), on=["game_id", "posteam", "qb"], how="left"
    )
    return exp.group_by("pid", "season").agg(e=(c("e") * c("f").fill_null(1)).sum())


def demean(s, cols, by=("season",)):
    return s.with_columns([(c(x) - c(x).mean().over(*by)).alias(x) for x in cols])


def paired(s, cols, extra=()):
    """Rows for season s joined to s+1, both with MIN snaps."""
    s = s.filter(c("snaps") >= MIN)
    nxt = s.select(
        "pid", *[c(x).alias(x + "1") for x in cols], season=c("season") - 1, team1="team"
    )
    return (
        s.join(nxt, on=["pid", "season"])
        .with_columns(mover=c("team") != c("team1"))
        .sort("pid", "season")
    )


def see_nested(y, base, add, season, unit, size, plants=200):
    """Plant `size` in the real added column: outcome = baseline fit + sign-flipped
    misses + the column's own part."""
    x = np.column_stack([np.ones(len(y)), *base])
    fitted = x @ fit(x, y)
    e = y - fitted
    z = add[0] - x @ fit(x, add[0])
    beta = np.sqrt(size / (1 - size) * e.var() / z.var())
    u, inv = np.unique(unit, return_inverse=True)
    rng = np.random.default_rng(5)
    hit = null = 0
    for i in range(plants):
        miss = e * rng.choice([-1.0, 1.0], len(u))[inv]
        for b, w in ((beta, 1), (0.0, 0)):
            fake = fitted + miss + b * z
            ref, new = walk(base, fake, season, TEST), walk([*base, *add], fake, season, TEST)
            m = ~np.isnan(ref)
            _, r = gain(fake[m], ref[m], new[m], unit[m], draws=200, seed=i)
            if r["r95"][0] > 0:
                hit += w
                null += 1 - w
    return hit / plants, null / plants


def show(label, g, r, n, players, extra=""):
    print(
        f"  {label}: gain {g:+.2%}; 95% {r['r95'][0]:+.2%} to {r['r95'][1]:+.2%}; 80% "
        f"{r['r80'][0]:+.2%} to {r['r80'][1]:+.2%};"
        f" {n} pairs, {players} men{extra}"
    )


def by_season(y, ref, new, season):
    return "  by season: " + "; ".join(
        f"{s} {1 - ((y - new)[season == s] ** 2).sum() / ((y - ref)[season == s] ** 2).sum():+.2%} "
        f"({(season == s).sum()})"
        for s in TEST
    )


# ---- H400


def h400(s, pr):
    print("\n== H400: rarely thrown at means covering well ==")
    y, x, a = (pr[k].to_numpy() for k in ("ypt1", "ypt", "avoid"))
    season, unit = pr["season"].to_numpy(), pr["pid"].to_numpy()
    seen, null = see_nested(y, [x], [a], season, unit, 0.01)
    print(
        f"  planted +1%: found {seen:.0%}; a plant of nothing passes {null:.0%} (pairs {len(y)}, "
        f"test 2020-2023 {np.isin(season, TEST).sum()})"
    )
    if seen < SEEN:
        print("  CAN'T SEE IT. The answer is not opened.")
        return
    ref, new = walk([x], y, season, TEST), walk([x, a], y, season, TEST)
    m = ~np.isnan(ref)
    g, r = gain(y[m], ref[m], new[m], unit[m])
    show("next yards a target", g, r, m.sum(), len(set(unit[m])))
    print(by_season(y[m], ref[m], new[m], season[m]))
    print("  verdict:", verdict(r, 0.01))


def missed_games(s, mine_all, db, metric, label):
    """Team's dropback EPA allowed without him minus with him, against last season's number."""
    games = db.group_by("season", "game_id", "defteam").agg(epa=c("epa").mean(), n=pl.len())
    had = (
        mine_all.group_by("pid", "game_id").len().select("pid", "game_id", pl.lit(True).alias("on"))
    )
    q = s.filter(c("snaps") >= MIN).select("pid", season=c("season") + 1, x=metric, team0="team")
    q = q.join(s.select("pid", "season", "team"), on=["pid", "season"]).filter(
        c("team") == c("team0")
    )
    g = (
        q.join(games, left_on=["season", "team"], right_on=["season", "defteam"])
        .join(had, on=["pid", "game_id"], how="left")
        .with_columns(c("on").fill_null(False))
    )
    g = (
        g.group_by("pid", "season", "x")
        .agg(
            out=(c("epa") * c("n")).filter(~c("on")).sum() / c("n").filter(~c("on")).sum(),
            inn=(c("epa") * c("n")).filter(c("on")).sum() / c("n").filter(c("on")).sum(),
            no=(~c("on")).sum(),
            ni=c("on").sum(),
        )
        .filter((c("no") >= 3) & (c("ni") >= 6))
    )
    g = g.with_columns(diff=c("out") - c("inn")).drop_nulls(["diff", "x"]).sort("pid", "season")
    x, y, unit = g["x"].to_numpy(), g["diff"].to_numpy(), g["pid"].to_numpy()
    w = np.minimum(g["no"].to_numpy(), g["ni"].to_numpy()).astype(float)

    def corr(xx, yy, ww):
        xx, yy = xx - np.average(xx, weights=ww), yy - np.average(yy, weights=ww)
        return (ww * xx * yy).sum() / np.sqrt((ww * xx * xx).sum() * (ww * yy * yy).sum())

    rng = np.random.default_rng(9)
    z = (x - x.mean()) / x.std()
    hit = null = 0
    for i in range(200):
        fake = rng.permutation(y)
        for rho, wh in ((0.1, 1), (0.0, 0)):
            f = rho * z * y.std() + np.sqrt(1 - rho**2) * (fake - fake.mean())
            r = ranges(boot(len(y), lambda j, f=f: corr(x[j], f[j], w[j]), unit, 200, seed=i))
            if r["r95"][0] > 0:
                hit += wh
                null += 1 - wh
    print(
        f"  games he missed ({label}): {len(y)} man-seasons, {len(set(unit))} men; planted "
        f"correlation 0.10 found {hit / 200:.0%}, nothing {null / 200:.0%}"
    )
    if hit / 200 < SEEN:
        print("    CAN'T SEE IT. Not opened.")
        return
    r = ranges(boot(len(y), lambda j: corr(x[j], y[j], w[j]), unit))
    print(
        f"    correlation {corr(x, y, w):+.3f}; 95% {r['r95'][0]:+.3f} to {r['r95'][1]:+.3f}; 80% "
        f"{r['r80'][0]:+.3f} to {r['r80'][1]:+.3f}"
    )


# ---- repeat gaps (H401, H403)


def within(v, season):
    out = v.copy()
    for s in np.unique(season):
        m = season == s
        out[m] -= out[m].mean()
    return out


def corr_pair(va, vb, i, j, season, pick=None):
    x, y = within(va[i], season), within(vb[j], season)
    if pick is not None:
        x, y = x[pick], y[pick]
    return np.corrcoef(x, y)[0, 1]


def gap_test(name, va, vb, i, j, season, unit, size=0.05, plants=200, plant_on=None):
    """va, vb: draws x man-season rates of the two kinds; plant_on: the same with the
    labels shuffled.
        The deciding number is repeat(a) - repeat(b)."""
    draws = va.shape[0]

    def gap(a_, b_, idx, d):
        return (
            np.corrcoef(within(a_[d][i], season)[idx], within(a_[d][j], season)[idx])[0, 1]
            - np.corrcoef(within(b_[d][i], season)[idx], within(b_[d][j], season)[idx])[0, 1]
        )

    # planted: in the label-shuffled world the two kinds repeat alike but for noise; a true
    # extra of `size`
    # in the first is found when it clears 1.96 standard errors of the gap (men resampled)
    n = len(i)
    sa, sb = plant_on
    errs = []
    for k in range(plants):
        d = k % sa.shape[0]
        out = boot(n, lambda idx, d=d: gap(sa, sb, idx, d), unit, 200, seed=k)
        errs.append(out.std())
    se = float(np.mean(errs))
    seen = NormalDist().cdf(size / se - 1.96)
    print(
        f"  planted +{size}: found {seen:.0%} (standard error of the gap {se:.3f}); {n} pairs, "
        f"{len(set(unit))} men"
    )
    if seen < SEEN:
        print("  CAN'T SEE IT. The answer is not opened.")
        return
    rng = np.random.default_rng(22)
    a_ = np.mean([corr_pair(va[d], va[d], i, j, season) for d in range(draws)])
    b_ = np.mean([corr_pair(vb[d], vb[d], i, j, season) for d in range(draws)])
    u, inv = np.unique(unit, return_inverse=True)
    groups = [np.flatnonzero(inv == g) for g in range(len(u))]
    out = np.array(
        [
            gap(
                va,
                vb,
                np.concatenate([groups[g] for g in rng.integers(0, len(u), len(u))]),
                q % draws,
            )
            for q in range(2000)
        ]
    )
    est = a_ - b_
    r = ranges(out - out.mean() + est)
    print(
        f"  {name}: repeat {a_:+.3f} against {b_:+.3f}; gap {est:+.3f}; 95% {r['r95'][0]:+.3f} to "
        f"{r['r95'][1]:+.3f}; 80% {r['r80'][0]:+.3f} to {r['r80'][1]:+.3f}"
    )
    for s in np.unique(season):
        m = np.flatnonzero(season == s)
        print(f"    {s}: {np.mean([gap(va, vb, m, d) for d in range(draws)]):+.3f} ({len(m)})")
    print("  verdict:", verdict(r, size))
    return est, r


def split_setup(s, mine, p, kind):
    """Man-seasons of the pairs, their snaps in two kinds, and each targeted throw's mass
    and kind."""
    q = s.filter(c("snaps") >= MIN)
    lab = mine.with_columns(k=kind)
    n = lab.group_by("pid", "season").agg(na=(c("k") == "a").sum(), nb=(c("k") == "b").sum())
    q = q.join(n, on=["pid", "season"]).filter((c("na") >= 60) & (c("nb") >= 60))
    ids = q.select("pid", "season", "team").sort("pid", "season").with_row_index("u")
    q = q.sort("pid", "season")
    thr = p.join(
        lab.select("game_id", "play_id", "pid", "season", "k"), on=["game_id", "play_id", "pid"]
    )
    thr = thr.filter((c("p") > 0.001) & c("k").is_in(["a", "b"])).join(ids, on=["pid", "season"])
    nx = ids.join(ids.select("pid", season=c("season") - 1, j="u"), on=["pid", "season"])
    return (
        q,
        ids,
        thr,
        nx["u"].to_numpy(),
        nx["j"].to_numpy(),
        nx["season"].to_numpy(),
        nx["pid"].to_numpy(),
    )


def gap_from_throws(label, q, thr, i, j, season, unit, per_man, draws=40):
    """per_man True: equal snaps per man-season (H401); False: equal league throw counts (H403)."""
    k = q.height
    u, m, side = thr["u"].to_numpy(), thr["p"].to_numpy(), (thr["k"] == "a").to_numpy()
    na, nb = q["na"].to_numpy().astype(float), q["nb"].to_numpy().astype(float)
    rng = np.random.default_rng(31)

    def rates(is_a):
        if per_man:
            n = np.minimum(na, nb)
            keep = rng.random(len(m)) < np.where(is_a, (n / na)[u], (n / nb)[u])
            return (
                np.bincount(u[is_a & keep], m[is_a & keep], k) / n,
                np.bincount(u[~is_a & keep], m[~is_a & keep], k) / n,
            )
        tot_a, tot_b = m[is_a].sum(), m[~is_a].sum()
        pa, pb = min(1, tot_b / tot_a), min(1, tot_a / tot_b)
        keep = rng.random(len(m)) < np.where(is_a, pa, pb)
        snaps = na + nb
        return (
            np.bincount(u[is_a & keep], m[is_a & keep], k) / snaps,
            np.bincount(u[~is_a & keep], m[~is_a & keep], k) / snaps,
        )

    real = [rates(side) for _ in range(draws)]
    share = (na / (na + nb))[u] if per_man else np.full(len(m), side.mean())
    fake = [rates(rng.random(len(m)) < share) for _ in range(draws)]
    print(f"  man-seasons {k}; throws in the two kinds {side.sum():,} / {(~side).sum():,}")
    gap_test(
        label,
        np.stack([r[0] for r in real]),
        np.stack([r[1] for r in real]),
        i,
        j,
        season,
        unit,
        plant_on=(np.stack([r[0] for r in fake]), np.stack([r[1] for r in fake])),
    )


# ---- H402


def h402(db, on, man):
    print("\n== H402: a checkdown is a mark for the corners and safeties ==")
    ro = pl.concat(
        [
            pl.read_parquet(one("rosters", y), columns=["gsis_id", "position", "season"])
            for y in YEARS
        ]
    ).drop_nulls()
    ro = ro.sort("gsis_id", "season", "position").unique(
        ["gsis_id", "season"], keep="first", maintain_order=True
    )
    scr = pl.concat(
        [
            pl.read_parquet(one("ftn_charting", y)).select(
                game_id="nflverse_game_id",
                play_id=c("nflverse_play_id").cast(pl.Int64),
                screen="is_screen_pass",
            )
            for y in range(2022, 2025)
        ]
    )
    d = db.join(
        ro.select(receiver_player_id="gsis_id", season=c("season").cast(pl.Int64), rpos="position"),
        on=["receiver_player_id", "season"],
        how="left",
    )
    d = d.join(scr, on=["game_id", "play_id"], how="left")
    d = d.with_columns(
        cd=(
            c("rpos").is_in(["RB", "FB"])
            & c("air_yards").is_between(0, 5)
            & (c("sack") == 0)
            & ~c("screen").fill_null(False)
        ).fill_null(False),
        fast=((c("was_pressure").cast(pl.Int8) == 1) & (c("time_to_throw") <= 2.5)).fill_null(
            False
        ),
    )
    lg = d.group_by("season").agg(lg=c("cd").mean())
    q = d.group_by("season", "passer_player_id", "game_id").agg(k=c("cd").sum(), n=pl.len())
    q = q.with_columns(
        (c("k").sum().over("season", "passer_player_id") - c("k")).alias("ok"),
        (c("n").sum().over("season", "passer_player_id") - c("n")).alias("on"),
    )
    q = q.join(lg, on="season").with_columns(rate=(c("ok") + 100 * c("lg")) / (c("on") + 100))
    d = d.join(
        q.select("season", "passer_player_id", "game_id", "rate"),
        on=["season", "passer_player_id", "game_id"],
        how="left",
    ).join(lg, on="season")
    d = d.with_columns(rate=c("rate").fill_null(c("lg")))
    dbs = on.filter(c("grp").is_in(["CB", "S"]) & (c("season") >= 2018)).with_columns(
        ndb=pl.len().over("game_id", "play_id")
    )
    j = dbs.join(d.select("game_id", "play_id", "cd", "fast", "rate"), on=["game_id", "play_id"])
    ch = j.group_by("pid", "season").agg(
        **{
            f"cr{int(x * 10)}": (
                (c("cd").cast(pl.Float64) * (1 - x * c("fast").cast(pl.Float64)) - c("rate"))
                / c("ndb")
            ).sum()
            for x in (0.0, 0.5, 1.0)
        },
        n=pl.len(),
        grp=c("grp").first(),
    )
    pg = pfr_def(YEARS)
    yd = (
        on.filter(c("season") >= 2018)
        .select("pid", "season", "game_id")
        .unique()
        .join(pg.drop("season"), on=["pid", "game_id"], how="left")
        .group_by("pid", "season")
        .agg(c("yds").sum())
    )
    s = (
        ch.join(yd, on=["pid", "season"])
        .join(man.select("pid", "season", "team"), on=["pid", "season"])
        .with_columns(snaps=c("n"))
    )
    s = s.filter(c("snaps") >= MIN).with_columns(
        rt=-c("yds").fill_null(0) / c("snaps"),
        c0=c("cr0") / c("snaps"),
        c5=c("cr5") / c("snaps"),
        c10=c("cr10") / c("snaps"),
    )
    s = demean(s, ["rt", "c0", "c5", "c10"], ("season", "grp"))
    pr = paired(s, ["rt"])
    y, x, season, unit = (
        pr["rt1"].to_numpy(),
        pr["rt"].to_numpy(),
        pr["season"].to_numpy(),
        pr["pid"].to_numpy(),
    )
    credit = {d_: pr[f"c{d_}"].to_numpy() for d_ in (0, 5, 10)}
    grid = [(cc, dd) for cc in (0, 1, 2, 5, 10, 20, 50) for dd in (0, 5, 10) if cc or not dd]
    test = np.isin(season, TEST)

    def pooled(v, yy, m):
        return np.corrcoef(within(v[m], season[m]), within(yy[m], season[m]))[0, 1]

    def chosen(yy):
        new = x.copy()
        for s_ in TEST:
            best = max(
                grid,
                key=lambda g: np.mean(
                    [
                        np.corrcoef((x + g[0] * credit[g[1]])[season == e], yy[season == e])[0, 1]
                        for e in range(2018, s_)
                    ]
                ),
            )
            new[season == s_] = (x + best[0] * credit[best[1]])[season == s_]
        return new

    def change(new, yy, idx):
        return (
            np.corrcoef(within(new, season)[idx], within(yy, season)[idx])[0, 1]
            - np.corrcoef(within(x, season)[idx], within(yy, season)[idx])[0, 1]
        )

    idx_test = np.flatnonzero(test)

    def judge(yy, draws, seed):
        new = chosen(yy)
        out = boot(
            len(idx_test), lambda i: change(new, yy, idx_test[i]), unit[idx_test], draws, seed
        )
        return change(new, yy, idx_test), ranges(out), new

    # planted: next season built from this season's rating at its real strength plus beta x
    # this season's credit
    rho = np.cov(within(x, season), within(y, season))[0, 1] / within(x, season).var()
    sd = np.sqrt(max(within(y, season).var() - (rho**2) * within(x, season).var(), 1e-9))
    cz = credit[5]
    fixed = 0.25 * x.std() / cz.std()
    rng = np.random.default_rng(41)
    noise = rng.standard_normal((400, len(x))) * sd

    def mean_change(beta):
        return np.mean([change(x + fixed * cz, rho * x + beta * cz + e, idx_test) for e in noise])

    lo, hi = 0.0, 50 * rho * fixed
    for _ in range(25):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if mean_change(mid) < 0.01 else (lo, mid)
    hit = null = 0
    for k in range(200):
        for beta, w in ((lo, 1), (0.0, 0)):
            yy = rho * x + beta * cz + noise[k]
            _, r, _ = judge(yy, 200, k)
            if r["r95"][0] > 0:
                hit += w
                null += 1 - w
    print(
        f"  planted +0.01 on the season-to-season link: found {hit / 200:.0%}; nothing passes "
        f"{null / 200:.0%} ({test.sum()} test pairs, {len(set(unit[test]))} men)"
    )
    if hit / 200 < SEEN:
        print("  CAN'T SEE IT. The answer is not opened.")
        return
    est, r, new = judge(y, 2000, 0)
    print(
        f"  change in link {est:+.4f}; 95% {r['r95'][0]:+.4f} to {r['r95'][1]:+.4f}; 80% "
        f"{r['r80'][0]:+.4f} to {r['r80'][1]:+.4f}"
    )
    print(f"  link without credit {pooled(x, y, test):.3f}, with {pooled(new, y, test):.3f}")
    for s_ in TEST:
        m = season == s_
        print(f"    {s_}: {pooled(new, y, m) - pooled(x, y, m):+.4f} ({m.sum()})")
    mv = test & pr["mover"].to_numpy()
    print(f"  movers: {pooled(new, y, mv) - pooled(x, y, mv):+.4f} ({mv.sum()} pairs)")
    picks = [
        max(
            grid,
            key=lambda g: np.mean(
                [
                    np.corrcoef((x + g[0] * credit[g[1]])[season == e], y[season == e])[0, 1]
                    for e in range(2018, s_)
                ]
            ),
        )
        for s_ in TEST
    ]
    print(f"  size and discount chosen each season (credit per snap, discount in tenths): {picks}")
    print("  verdict:", verdict(r, 0.01))


# ---- H404 and I1620


def h404(s, pr, mine, db):
    print("\n== H404: yards a coverage snap and completion over expected ==")
    y, season, unit = pr["def1"].to_numpy(), pr["season"].to_numpy(), pr["pid"].to_numpy()
    theirs = [pr["voe"].to_numpy(), pr["war"].to_numpy()]
    ours = [pr["yps"].to_numpy(), pr["cpoe"].to_numpy()]
    a, b = walk(theirs, y, season, TEST), walk(ours, y, season, TEST)
    m = ~np.isnan(a)
    seen, null = see_gain(y[m], a[m], b[m], unit[m], 0.007)
    print(
        f"  planted +0.7%: found {seen:.0%}; nothing passes {null:.0%} ({len(y)} pairs, {m.sum()} "
        f"tested)"
    )
    if seen < SEEN:
        print("  CAN'T SEE IT. The answer is not opened.")
        return
    g, r = gain(y[m], a[m], b[m], unit[m])
    show("B (yards a snap, CPOE) over A (VOE, WAR)", g, r, m.sum(), len(set(unit[m])))
    print(by_season(y[m], a[m], b[m], season[m]))
    print("  verdict:", verdict(r, 0.007))


def i1620(pr):
    print("\n== I1620: one target rate against what coverage and time to throw give ==")
    y, season, unit = pr["rate1"].to_numpy(), pr["season"].to_numpy(), pr["pid"].to_numpy()
    plain, adj = pr["rate"].to_numpy(), pr["adj"].to_numpy()
    a, b = walk([plain], y, season, TEST), walk([adj], y, season, TEST)
    m = ~np.isnan(a)
    seen, null = see_gain(y[m], a[m], b[m], unit[m], 0.005)
    print(
        f"  planted +0.5%: found {seen:.0%}; nothing passes {null:.0%} ({len(y)} pairs, {m.sum()} "
        f"tested)"
    )
    if seen < SEEN:
        print("  CAN'T SEE IT. The answer is not opened.")
        return
    g, r = gain(y[m], a[m], b[m], unit[m])
    show("adjusted over plain", g, r, m.sum(), len(set(unit[m])))
    print(by_season(y[m], a[m], b[m], season[m]))
    mv = m & pr["mover"].to_numpy()
    gm, rm = gain(y[mv], a[mv], b[mv], unit[mv])
    show("movers", gm, rm, mv.sum(), len(set(unit[mv])))
    print("  verdict:", verdict(r, 0.005))


def main():
    db, on, man, p = build()
    s, games, mine = seasons_table(db, on, man, p, "CB")

    # corners' throws per offense-game, for the quarterback-and-offense habit
    sg = games.group_by("game_id", "posteam", "qb", "season").agg(
        T=c("tgt").sum(), S=c("snaps").sum()
    )
    e = expected_targets(on, games, mine, p, ["cov"], sg)
    s = s.join(e, on=["pid", "season"])
    s = s.with_columns(e=c("e") * (c("tgt").sum().over("season") / c("e").sum().over("season")))
    e2 = expected_targets(on, games, mine, p, ["cov", "band"], None).rename({"e": "e2"})
    s = s.join(e2, on=["pid", "season"]).with_columns(
        e2=c("e2") * (c("tgt").sum().over("season") / c("e2").sum().over("season"))
    )

    # completion chance of the throws the table charges him
    xc = p.join(
        mine.select("game_id", "play_id", "pid", "season"), on=["game_id", "play_id", "pid"]
    ).filter(c("cp").is_not_null())
    xc = xc.group_by("pid", "season").agg(xcp=(c("p") * c("cp")).sum() / c("p").sum())
    voe = (
        pl.read_parquet(VOE)
        .filter(c("job") == "cover")
        .select(pid="gsis_id", season=c("season").cast(pl.Int64), voe="value")
        .unique(["pid", "season"], keep="first")
    )
    war = (
        pl.read_parquet(WAR)
        .filter(c("side") == "d")
        .select(pid="gsis_id", season=c("season").cast(pl.Int64), war="rate")
        .unique(["pid", "season"], keep="first")
    )
    s = (
        s.join(xc, on=["pid", "season"], how="left")
        .join(voe, on=["pid", "season"], how="left")
        .join(war, on=["pid", "season"], how="left")
    )
    s = s.with_columns(
        ypt=c("yds") / pl.max_horizontal(c("tgt"), 1),
        rate=c("tgt") / c("snaps"),
        yps=c("yds") / c("snaps"),
        cpoe=pl.when(c("tgt") > 0).then(c("cmp") / c("tgt")).otherwise(None) - c("xcp"),
        avoid=(c("e") - c("tgt")) / c("snaps"),
        adj=(c("tgt") - c("e2")) / c("snaps"),
        defn=-c("epa"),
    )
    s = s.with_columns(c("voe").fill_null(0), c("war").fill_null(0), c("cpoe").fill_null(0))
    s = demean(
        s.filter(c("snaps") >= MIN),
        ["ypt", "rate", "yps", "cpoe", "avoid", "adj", "defn", "voe", "war"],
    )
    s = s.with_columns(**{"def": c("defn")})
    pr = paired(s, ["ypt", "rate", "def"])
    print(
        f"corners, 200+ coverage snaps: {s.height} man-seasons 2018-2024; {pr.height} season "
        f"pairs, {pr['pid'].n_unique()} men, {int(pr['mover'].sum())} moves"
    )
    s.write_parquet(OUT / "corners.parquet")

    h400(s, pr)
    all_cb = mine
    missed_games(s, all_cb, db, "avoid", "H400, avoidance")

    print("\n== H401: man against two-high zone ==")
    kind = (
        pl.when(c("cov").is_in(MAN))
        .then(pl.lit("a"))
        .when(c("cov").is_in(TWO_HIGH) & c("zone"))
        .then(pl.lit("b"))
        .otherwise(pl.lit("x"))
    )
    q, ids, thr, i, j, season, unit = split_setup(s, mine, p, kind)
    gap_from_throws("man against two-high zone", q, thr, i, j, season, unit, True)

    h402(db, on, man)

    print("\n== H403: a throw after a long hold ==")
    kind = (
        pl.when(c("band") == "long")
        .then(pl.lit("b"))
        .when(c("band") == "none")
        .then(pl.lit("x"))
        .otherwise(pl.lit("a"))
    )
    q, ids, thr, i, j, season, unit = split_setup(s, mine, p, kind)
    gap_from_throws("under 3 seconds against 3 or more", q, thr, i, j, season, unit, False)

    h404(s, pr, mine, db)
    missed_games(
        s.with_columns(both=-c("yps") / c("yps").std() - c("cpoe") / c("cpoe").std()),
        mine,
        db,
        "both",
        "H404, the two numbers",
    )
    i1620(pr)


if __name__ == "__main__":
    main()
