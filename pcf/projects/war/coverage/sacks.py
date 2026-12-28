"""H394, I1597 and H399 (RULES.md). Each plants its size first and opens the answer only
if 60%+ is found.

Run from pcf/: python -u projects/war/coverage/sacks.py > projects/war/coverage/sacks.txt
"""

from statistics import NormalDist

import numpy as np
import polars as pl
from common import (
    boot,
    c,
    defense_on,
    dropbacks,
    gain,
    main_position,
    one,
    pfr_def,
    ranges,
    see_gain,
    verdict,
    walk,
)
from hunches import TEST, within

YEARS = range(2016, 2025)
SEEN = 0.60


def plays():
    db = dropbacks(YEARS)
    ru = pl.concat(
        [
            pl.read_parquet(one("pbp", y), columns=["game_id", "play_id", "rusher_player_id"])
            for y in YEARS
        ]
    ).with_columns(c("play_id").cast(pl.Int64))
    db = db.join(ru, on=["game_id", "play_id"], how="left")
    n = c("number_of_pass_rushers")
    return db.with_columns(
        passer=pl.coalesce("passer_player_id", "rusher_player_id"),
        sack=c("sack").fill_null(0).cast(pl.Float64),
        blitz=pl.when(n.is_null() | (n == 0))
        .then(pl.lit("x"))
        .when(n >= 5)
        .then(pl.lit("a"))
        .otherwise(pl.lit("b")),
        likely=pl.when(c("xpass").is_null())
        .then(pl.lit("x"))
        .when(c("xpass") >= 0.8)
        .then(pl.lit("a"))
        .otherwise(pl.lit("b")),
        togo=pl.when(c("ydstogo") <= 3).then(0).when(c("ydstogo") <= 7).then(1).otherwise(2),
    )


# ---- H394


def demean2(v, a, b, iters=30):
    """Residual of v after two sets of fixed effects."""
    r = v.astype(float).copy()
    na, nb = np.bincount(a), np.bincount(b)
    for _ in range(iters):
        r -= (np.bincount(a, r) / na)[a]
        r -= (np.bincount(b, r) / nb)[b]
    return r


def h394(db):
    print("== H394: sacks come easier when the offense must pass ==")
    d = db.drop_nulls(["passer", "xpass"])
    d = d.with_columns(
        q=pl.struct("season", "passer").rank("dense") - 1,
        df=pl.struct("season", "defteam").rank("dense") - 1,
        g=c("game_id").rank("dense") - 1,
    )
    q, f, g = (d[k].to_numpy().astype(np.int64) for k in ("q", "df", "g"))
    y = d["sack"].to_numpy()
    ng = g.max() + 1

    def effect(yy, x, rx, draws, seed):
        ry = demean2(yy, q, f, 12)
        sxy, sxx = np.bincount(g, rx * ry, ng), np.bincount(g, rx * rx, ng)
        rng = np.random.default_rng(seed)
        pick = rng.integers(0, ng, (draws, ng))
        b = sxy[pick].sum(1) / sxx[pick].sum(1)
        return 100 * sxy.sum() / sxx.sum(), ranges(100 * b)

    for line in (0.8, 0.86):
        x = (d["xpass"].to_numpy() >= line).astype(float)
        rx = demean2(x, q, f, 12)
        order = np.lexsort((np.random.default_rng(0).random(len(y)), q))
        hit = null = 0
        rng = np.random.default_rng(1)
        for i in range(200):
            fake = np.empty_like(y)
            fake[np.lexsort((rng.random(len(y)), q))] = y[
                order
            ]  # sacks dealt again within each quarterback-season
            add = fake.copy()
            add[(x == 1) & (fake == 0) & (rng.random(len(y)) < 0.01 / (1 - fake.mean()))] = 1
            for yy, w in ((add, 1), (fake, 0)):
                _, r = effect(yy, x, rx, 200, i)
                if r["r95"][0] > 0:
                    hit += w
                    null += 1 - w
        print(
            f"  pass chance {line:.0%}+: {x.mean():.0%} of {len(y):,} dropbacks; planted +1.0 per "
            f"100 found {hit / 200:.0%}, nothing {null / 200:.0%}"
        )
        if hit / 200 < SEEN:
            print("    CAN'T SEE IT. Not opened.")
            continue
        est, r = effect(y, x, rx, 4000, 2)
        print(
            f"    extra sacks per 100 dropbacks {est:+.2f}; 95% {r['r95'][0]:+.2f} to "
            f"{r['r95'][1]:+.2f}; 80% {r['r80'][0]:+.2f} to {r['r80'][1]:+.2f}"
            f"  (plain rates {100 * y[x == 1].mean():.2f} vs {100 * y[x == 0].mean():.2f}; "
            f"{len(set(d['passer']))} passers)"
        )
        season = d["season"].to_numpy()
        ry = demean2(y, q, f, 12)
        print(
            "    by season: "
            + "; ".join(
                f"{s} {100 * (rx * ry)[season == s].sum() / (rx * rx)[season == s].sum():+.2f}"
                for s in YEARS
            )
        )
        if line == 0.8:
            print("    verdict:", verdict(r, 1.0))


# ---- rushers


def rusher_snaps(db):
    on = defense_on(YEARS).join(
        db.select("game_id", "play_id", "down", "togo", "blitz", "likely"),
        on=["game_id", "play_id"],
    )
    man = main_position(on).filter(c("pos").is_in(["DE", "DT", "NT", "OLB"]))
    on = on.join(man.select("pid", "season"), on=["pid", "season"], how="semi")
    cred = pl.concat(
        [
            db.select("game_id", "play_id", pid=c(k), w=pl.lit(v))
            for k, v in (
                ("sack_player_id", 1.0),
                ("half_sack_1_player_id", 0.5),
                ("half_sack_2_player_id", 0.5),
            )
        ]
    ).drop_nulls("pid")
    cred = cred.group_by("game_id", "play_id", "pid").agg(c("w").sum())
    hits = (
        pl.concat(
            [
                db.select("game_id", "play_id", pid=c(k))
                for k in ("qb_hit_1_player_id", "qb_hit_2_player_id")
            ]
        )
        .drop_nulls()
        .unique()
    )
    on = on.join(cred, on=["game_id", "play_id", "pid"], how="left").join(
        hits.with_columns(h=pl.lit(1.0)), on=["game_id", "play_id", "pid"], how="left"
    )
    on = on.with_columns(c("w").fill_null(0), c("h").fill_null(0))
    cell = ["season", "down", "togo", "blitz", "likely"]
    on = on.with_columns(e=c("w").mean().over(cell)).sort("season", "pid", "game_id", "play_id")
    return on, man


def i1597(on, man):
    print("\n== I1597: a rusher's sacks counted against what the situation gives ==")
    pg = pfr_def(range(2018, 2025))
    prs = (
        on.filter(c("season") >= 2018)
        .select("pid", "season", "game_id")
        .unique()
        .join(pg.drop("season"), on=["pid", "game_id"], how="left")
    )
    prs = prs.group_by("pid", "season").agg(c("prs").sum())
    s = on.group_by("pid", "season").agg(
        n=pl.len(), sk=c("w").sum(), hit=c("h").sum(), e=c("e").sum()
    )
    s = (
        s.join(prs, on=["pid", "season"])
        .join(man.select("pid", "season", "team", "pos"), on=["pid", "season"])
        .filter(c("n") >= 200)
    )
    s = s.with_columns(
        sk=c("sk") / c("n"),
        hit=c("hit") / c("n"),
        prs=c("prs") / c("n"),
        adj=(c("sk") - c("e")) / c("n"),
    )
    s = s.with_columns(
        [(c(k) - c(k).mean().over("season", "pos")).alias(k) for k in ("sk", "hit", "prs", "adj")]
    )
    nxt = s.select("pid", season=c("season") - 1, team1="team", y="sk")
    pr = s.join(nxt, on=["pid", "season"]).sort("pid", "season")
    y, season, unit = pr["y"].to_numpy(), pr["season"].to_numpy(), pr["pid"].to_numpy()
    base = [pr["hit"].to_numpy(), pr["prs"].to_numpy()]
    a, b = (
        walk([pr["sk"].to_numpy(), *base], y, season, TEST),
        walk([pr["adj"].to_numpy(), *base], y, season, TEST),
    )
    m = ~np.isnan(a)
    seen, null = see_gain(y[m], a[m], b[m], unit[m], 0.004)
    print(
        f"  planted +0.4%: found {seen:.0%}; nothing passes {null:.0%} ({len(y)} pairs, {m.sum()} "
        f"tested, {len(set(unit))} rushers)"
    )
    if seen < SEEN:
        print("  CAN'T SEE IT. The answer is not opened.")
        return
    g, r = gain(y[m], a[m], b[m], unit[m])
    print(
        f"  gain {g:+.2%}; 95% {r['r95'][0]:+.2%} to {r['r95'][1]:+.2%}; 80% {r['r80'][0]:+.2%} to "
        f"{r['r80'][1]:+.2%}"
    )
    print(
        "  by season: "
        + "; ".join(
            f"{t} {1 - ((y - b)[season == t] ** 2).sum() / ((y - a)[season == t] ** 2).sum():+.2%} "
            f"({(season == t).sum()})"
            for t in TEST
        )
    )
    mv = m & (pr["team"] != pr["team1"]).to_numpy()
    gm, rm = gain(y[mv], a[mv], b[mv], unit[mv])
    print(f"  movers: {gm:+.2%}; 95% {rm['r95'][0]:+.2%} to {rm['r95'][1]:+.2%} ({mv.sum()})")
    print("  verdict:", verdict(r, 0.004))


def h399(on, man, split):
    name = {"blitz": "5+ rushers against 4 or fewer", "likely": "pass 80%+ likely against not"}[
        split
    ]
    print(f"\n== H399: {name} ==")
    d = on.filter(c(split) != "x")
    q = (
        d.group_by("pid", "season")
        .agg(na=(c(split) == "a").sum(), nb=(c(split) == "b").sum())
        .filter((c("na") >= 60) & (c("nb") >= 60))
        .sort("pid", "season")
    )
    q = q.with_row_index("u").join(
        man.select("pid", "season", "team"), on=["pid", "season"], how="left", maintain_order="left"
    )
    d = d.join(q.select("pid", "season", "u"), on=["pid", "season"])
    u, is_a = d["u"].to_numpy().astype(np.int64), (d[split] == "a").to_numpy()
    res = d["w"].to_numpy() - d["e"].to_numpy()
    k = q.height
    na, nb = q["na"].to_numpy().astype(float), q["nb"].to_numpy().astype(float)
    n = np.minimum(na, nb)
    nx = q.select("pid", "season", "u").join(
        q.select("pid", season=c("season") - 1, j="u"), on=["pid", "season"]
    )
    i, j, season, unit = (
        nx["u"].to_numpy(),
        nx["j"].to_numpy(),
        nx["season"].to_numpy(),
        nx["pid"].to_numpy(),
    )
    rng = np.random.default_rng(31)

    def rates(a_):
        keep = rng.random(len(u)) < np.where(a_, (n / na)[u], (n / nb)[u])
        return np.bincount(u[a_ & keep], res[a_ & keep], k) / n, np.bincount(
            u[~a_ & keep], res[~a_ & keep], k
        ) / n

    real = [rates(is_a) for _ in range(40)]
    fake = [rates(rng.random(len(u)) < (na / (na + nb))[u]) for _ in range(40)]

    def gap(sets, d_, idx):
        a_, b_ = sets[d_]
        return (
            np.corrcoef(within(a_[i], season)[idx], within(a_[j], season)[idx])[0, 1]
            - np.corrcoef(within(b_[i], season)[idx], within(b_[j], season)[idx])[0, 1]
        )

    se = float(
        np.mean(
            [
                boot(len(i), lambda idx, t=t: gap(fake, t % 40, idx), unit, 200, seed=t).std()
                for t in range(100)
            ]
        )
    )
    seen = NormalDist().cdf(0.05 / se - 2.24)
    print(
        f"  planted gap 0.05: found {seen:.0%} (standard error {se:.3f}); {len(i)} pairs, "
        f"{len(set(unit))} rushers"
    )
    if seen < SEEN:
        print("  CAN'T SEE IT. The answer is not opened.")
        return
    a_ = np.mean(
        [np.corrcoef(within(r[0][i], season), within(r[0][j], season))[0, 1] for r in real]
    )
    b_ = np.mean(
        [np.corrcoef(within(r[1][i], season), within(r[1][j], season))[0, 1] for r in real]
    )
    out = np.array(
        [
            boot(len(i), lambda idx, t=t: gap(real, t % 40, idx), unit, 1, seed=t)[0]
            for t in range(2000)
        ]
    )
    out += a_ - b_ - out.mean()
    lo, hi = np.quantile(out, [0.0125, 0.9875])
    r = ranges(out)
    print(
        f"  repeat {a_:+.3f} against {b_:+.3f}; gap {a_ - b_:+.3f}; 97.5% {lo:+.3f} to {hi:+.3f}; "
        f"80% {r['r80'][0]:+.3f} to {r['r80'][1]:+.3f}"
    )
    print("  verdict:", "held" if lo > 0 or hi < 0 else "unclear")


def main():
    db = plays()
    h394(db)
    on, man = rusher_snaps(db)
    print(
        f"\nrusher snaps {on.height:,}; dropbacks with the rusher count: "
        f"{(db['blitz'] != 'x').mean():.0%}"
    )
    i1597(on, man)
    for split in ("blitz", "likely"):
        h399(on, man, split)


if __name__ == "__main__":
    main()
