# ruff: noqa: E501
"""N29: H326 (throwing deep is the quarterback's own choice) and I1147 (deep into a blitz is a habit, and it costs).
Rules: N29_bets.md. Writes n29_deep.txt and _seasons.csv."""

from __future__ import annotations

import numpy as np
from n29_common import (  # fmt: skip
    COPIES,
    LAST,
    SEED,
    Out,
    boot,
    c,
    coaches,
    corr,
    gain,
    keep,
    pbp,
    pl,
    r_txt,
    seas,
    seasons_table,
    txt,
)

from pcf.validation.crossed import pair_variance

out = Out("n29_deep")
rng = np.random.default_rng(SEED)
MIN, TEST = 60, list(range(2017, LAST + 1))

part = seasons_table(
    "play", "participation", range(2016, LAST + 1), ["game_id", "play_id", "number_of_pass_rushers"]
)
part = part.with_columns(c("play_id").cast(pl.Int64)).drop_nulls()
d = (
    pbp(2016)
    .join(part, on=["game_id", "play_id"], how="inner")
    .filter(c("number_of_pass_rushers") > 0)
)
d = d.with_columns(blitz=(c("number_of_pass_rushers") >= 5).cast(pl.Float64)).join(
    coaches().select("season", "caller", "hc", posteam="team"), on=["season", "posteam"], how="left"
)
drop = d.filter((c("qb_dropback") == 1) & c("passer").is_not_null() & c("epa").is_not_null())
t = (
    d.filter(
        (c("pass_attempt") == 1)
        & (c("sack").fill_null(0) == 0)
        & (c("qb_spike").fill_null(0) == 0)
        & c("passer").is_not_null()
    )
    .drop_nulls(
        [
            "air_yards",
            "down",
            "ydstogo",
            "yardline_100",
            "score_differential",
            "half_seconds_remaining",
            "caller",
        ]
    )
    .sort("season", "game_id", "play_id")
)
t = t.with_columns(deep=(c("air_yards") >= 15).cast(pl.Float64))


def design(x: pl.DataFrame) -> np.ndarray:
    f = x.select(
        one=pl.lit(1.0), d2=(c("down") == 2).cast(pl.Float64), d3=(c("down") == 3).cast(pl.Float64), d4=(c("down") == 4).cast(pl.Float64),
        togo=c("ydstogo") / 10, field=c("yardline_100") / 100, score=c("score_differential") / 10,
        half=c("half_seconds_remaining") / 1800, gun=c("shotgun").fill_null(0), hurry=c("no_huddle").fill_null(0), blitz="blitz")  # fmt: skip
    return f.to_numpy().astype(float)


def logistic(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    b = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ b))
        step = np.linalg.solve(
            (X * (p * (1 - p))[:, None]).T @ X + 1e-8 * np.eye(len(b)), X.T @ (y - p)
        )
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return b


parts = []
for s in TEST:
    past, now = t.filter(c("season") < s), t.filter(c("season") == s)
    p = 1 / (1 + np.exp(-design(now) @ logistic(design(past), past["deep"].to_numpy())))
    parts.append(now.with_columns(exp=pl.Series(p), oe=pl.Series(now["deep"].to_numpy() - p)))
t = pl.concat(parts)
out(
    f"throws 2017-{LAST} with rushers charted: {t.height:,}; blitz share {t['blitz'].mean():.1%}; deep share {t['deep'].mean():.1%} "
    f"(vs blitz {t.filter(c('blitz') == 1)['deep'].mean():.1%}, expected {t.filter(c('blitz') == 1)['exp'].mean():.1%})"
)


def tables(x: pl.DataFrame, value: str = "oe", who: str = "caller"):
    """QB-season habits (with his main caller) and caller-season habits (with its main QB)."""
    q = x.group_by("season", "passer", who).agg(
        n=pl.len(), s=c(value).sum(), team=c("posteam").first()
    )
    qb = (
        q.sort(["n", who], descending=[True, False])
        .group_by("season", "passer", maintain_order=True)
        .agg(
            caller=c(who).first(),
            team=c("team").first(),
            h=c("s").sum() / c("n").sum(),
            n=c("n").sum(),
        )
        .sort("passer", "season")
    )
    ca = (
        q.sort(["n", "passer"], descending=[True, False])
        .group_by("season", who, maintain_order=True)
        .agg(qb=c("passer").first(), h=c("s").sum() / c("n").sum(), n=c("n").sum())
        .rename({who: "caller"})
        .sort("caller", "season")
    )
    return qb.filter(c("n") >= MIN), ca.filter(c("n") >= MIN)


def adjacent(x: pl.DataFrame, key: str) -> pl.DataFrame:
    other = "caller" if key == "passer" else "qb"
    return x.join(
        x.select(
            key, season=c("season") - 1, h2="h", o2=other, t2="team" if key == "passer" else "h"
        ),
        on=[key, "season"],
    ).sort(key, "season")


def split(x: pl.DataFrame, value: str = "oe", who: str = "caller"):
    qb, ca = tables(x, value, who)
    return adjacent(qb, "passer").filter(c("caller") != c("o2")), adjacent(ca, "caller").filter(
        c("qb") != c("o2")
    )


def gap_of(x: pl.DataFrame, value: str = "oe", who: str = "caller") -> float:
    q, k = split(x, value, who)
    return corr(q["h"], q["h2"]) - corr(k["h"], k["h2"])


def gap_ci(x: pl.DataFrame, value: str = "oe", who: str = "caller", draws: int = 2000):
    """r_qb - r_caller with its 90% interval (QBs and callers resampled apart)."""
    q, k = split(x, value, who)
    out_ = []
    for f, key in ((q, "passer"), (k, "caller")):
        a, b = f["h"].to_numpy(), f["h2"].to_numpy()
        u, inv = np.unique(f[key].to_numpy(), return_inverse=True)
        rows = [np.flatnonzero(inv == i) for i in range(len(u))]
        g = np.random.default_rng(SEED + (key == "caller"))
        rs = []
        for _ in range(draws):
            i = np.concatenate([rows[j] for j in g.integers(0, len(u), len(u))])
            rs.append(corr(a[i], b[i]))
        out_.append((corr(a, b), np.array(rs), len(a)))
    lo, hi = np.nanquantile(out_[0][1] - out_[1][1], [0.05, 0.95])
    return {
        "rq": out_[0][0],
        "nq": out_[0][2],
        "rk": out_[1][0],
        "nk": out_[1][2],
        "gap": out_[0][0] - out_[1][0],
        "lo": float(lo),
        "hi": float(hi),
    }


def gap_line(g: dict) -> str:
    return (f"QB repeats {g['rq']:+.3f} with a new caller (n={g['nq']}), caller repeats {g['rk']:+.3f} with a new QB (n={g['nk']}); "
            f"gap {g['gap']:+.3f} (90% {g['lo']:+.3f} to {g['hi']:+.3f})")  # fmt: skip


teams = t.select("season", "posteam", "caller").unique().sort("season", "posteam")


def relabel(x: pl.DataFrame, g: np.random.Generator) -> pl.DataFrame:
    """Caller names shuffled among the teams of each season."""
    new = pl.concat(
        [
            f.with_columns(caller=pl.Series(g.permutation(f["caller"].to_numpy()).tolist()))
            for (_,), f in teams.group_by("season", maintain_order=True)
        ]
    )
    return x.drop("caller").join(new, on=["season", "posteam"], how="left")


blitz = t.filter(c("blitz") == 1)

# ---- planted checks: deep flags relabelled inside (season, blitz) so nothing real is left, then a fixed extra
out(
    "\n== planted checks (deep flags shuffled within season, then a fixed extra chance of a deep throw added, sd 4 points)"
)
base_y = blitz["deep"].to_numpy()
exp = blitz["exp"].to_numpy()
season = blitz["season"].to_numpy()
pbar = base_y.mean()


def fake(idx, g: np.random.Generator) -> pl.DataFrame:
    y = base_y.copy()
    for s in np.unique(season):
        i = np.flatnonzero(season == s)
        y[i] = y[g.permutation(i)]
    if idx is not None:
        delta = g.normal(0, 0.04, idx.max() + 1)[idx]
        u = g.random(len(y))
        y = np.where((delta > 0) & (y == 0) & (u < delta / (1 - pbar)), 1.0, y)
        y = np.where((delta < 0) & (y == 1) & (u < -delta / pbar), 0.0, y)
    return blitz.with_columns(oe=pl.Series(y - exp))


_, by_qb = np.unique(blitz["passer"].to_numpy(), return_inverse=True)
_, by_caller = np.unique(blitz["caller"].to_numpy(), return_inverse=True)
for label, idx in (("nothing", None), ("by QB", by_qb), ("by caller", by_caller)):
    g = np.random.default_rng(SEED + 7)
    res = [gap_ci(fake(idx, g), draws=300) for _ in range(100)]
    out(
        f"  planted {label}: mean gap {np.mean([r['gap'] for r in res]):+.3f} (QB r {np.mean([r['rq'] for r in res]):+.3f}, caller r {np.mean([r['rk'] for r in res]):+.3f}); "
        f"interval above zero {sum(r['lo'] > 0 for r in res)} of 100, below zero {sum(r['hi'] < 0 for r in res)} of 100"
    )

out("\n== H326: deep share over expected against the blitz")
g = gap_ci(blitz)
copies = [gap_of(relabel(blitz, rng)) for _ in range(COPIES)]
out(f"  {gap_line(g)}")
out(
    f"  copies (caller names shuffled within season): max gap {max(copies):+.3f}, mean {np.mean(copies):+.3f}; real beats {sum(g['gap'] > x for x in copies)} of {COPIES}"
)
out(f"  head coach as the caller throughout: {gap_line(gap_ci(blitz, who='hc'))}")
out(f"  all throws, not only against the blitz (a reading): {gap_line(gap_ci(t))}")
qb, ca = tables(blitz)
a = adjacent(qb, "passer")
moved = a.filter(c("team") != c("t2"))
out(
    f"  QBs who changed team: {r_txt(moved['h'].to_numpy(), moved['h2'].to_numpy(), moved['passer'].to_numpy())}"
)
stay = a.filter(c("caller") == c("o2"))
out(
    f"  QBs with the same caller: {r_txt(stay['h'].to_numpy(), stay['h2'].to_numpy(), stay['passer'].to_numpy())}"
)

# crossed spreads: QB-caller-season habits
pairs = (
    blitz.group_by("season", "passer", "caller")
    .agg(h=c("oe").mean(), n=pl.len())
    .filter(c("n") >= MIN)
    .with_columns(h=c("h") - c("h").mean().over("season"))
    .sort("season", "passer")
)
pv = pair_variance(pairs, "passer", "caller", "season", "h", draws=2000, seed=SEED)
sd = lambda v: np.sign(v) * np.sqrt(abs(v))  # noqa: E731
out(
    f"  crossed reading: sd that follows the QB to a new caller {sd(pv['cov_a_only']):+.3f} (n={pv['n_a_only']}), the caller with a new QB {sd(pv['cov_b_only']):+.3f} "
    f"(n={pv['n_b_only']}), same pair {sd(pv['cov_pair']):+.3f} (n={pv['n_pair']}); share of throws, signed root of the covariance"
)

# ---- I1147
out("\n== I1147: habit, cost, and whether it forecasts")
out(
    f"  habit repeats, all QBs: {r_txt(a['h'].to_numpy(), a['h2'].to_numpy(), a['passer'].to_numpy())}; spread of a season's habit {qb['h'].std():.3f}"
)
season_db = drop.group_by("season", "passer").agg(
    k=pl.len(), e=c("epa").sum(), bk=c("blitz").sum(), be=(c("epa") * c("blitz")).sum()
)
rows = []
for s in TEST:
    past = (
        season_db.filter(c("season") < s).group_by("passer").agg(pk=c("k").sum(), pe=c("e").sum())
    )
    lg = season_db.filter(c("season") < s)
    mu = lg["e"].sum() / lg["k"].sum()
    now = (
        season_db.filter(c("season") == s)
        .join(past, on="passer", how="left")
        .with_columns(c("pk").fill_null(0), c("pe").fill_null(0.0))
    )
    rows.append(
        now.with_columns(
            prior=(c("pe") + 200 * mu) / (c("pk") + 200),
            x=(c("e") + 200 * mu) / (c("k") + 200),
            y_blitz=c("be") / c("bk"),
            epa=c("e") / c("k"),
        )
    )
q = (
    pl.concat(rows)
    .join(qb.select("season", "passer", "h"), on=["season", "passer"])
    .sort("season", "passer")
)


def slope(i: np.ndarray, f=q) -> float:
    X = np.column_stack([np.ones(len(i)), f["h"].to_numpy()[i], f["prior"].to_numpy()[i]])
    return float(np.linalg.lstsq(X, f["y_blitz"].to_numpy()[i], rcond=None)[0][1])


everyone = np.arange(q.height)
lo, hi = boot(slope, q["passer"].to_numpy())
out(
    f"  cost: EPA a blitz dropback per +10 points of habit, QB's earlier EPA held: {slope(everyone) / 10:+.3f} (90% {lo / 10:+.3f} to {hi / 10:+.3f}), n={q.height}"
)
# the same with 15+ yard sacks-inclusive cost set beside: EPA on all dropbacks
X = np.column_stack([np.ones(q.height), q["h"].to_numpy(), q["prior"].to_numpy()])
out(
    f"  beside: EPA on all dropbacks per +10 points {np.linalg.lstsq(X, q['epa'].to_numpy(), rcond=None)[0][1] / 10:+.3f}"
)
q = q.with_columns(y_c=c("y_blitz") - c("y_blitz").mean())
# planted cost: -0.05 EPA a blitz dropback per +10 points, on habits shuffled among QB-seasons
h = q["h"].to_numpy()
g = np.random.default_rng(SEED + 3)
for size in (0.0, -0.5):
    found, est = 0, []
    for _ in range(100):
        fh = g.permutation(h)
        f = q.with_columns(h=pl.Series(fh), y_blitz=pl.Series(q["y_blitz"].to_numpy() + size * fh))
        loc, hic = boot(lambda i, f=f: slope(i, f), f["passer"].to_numpy(), draws=300)
        found += hic < 0
        est.append(slope(everyone, f))
    out(
        f"  planted cost {size / 10:+.3f} per 10 points: mean estimate {np.mean(est) / 10:+.3f}, found {found} of 100"
    )

# pays: next season's EPA a dropback
pay = (
    q.join(
        season_db.select("passer", season=c("season") - 1, k2="k", y=c("e") / c("k")),
        on=["passer", "season"],
    )
    .filter(c("k2") >= 100)
    .sort("season", "passer")
)


def forecast(f: pl.DataFrame, feats: list, s: int) -> np.ndarray:
    tr, te = (
        f.filter(c("season") < s - 1),
        f.filter(c("season") == s - 1),
    )  # outcomes known before season s
    X = lambda z: np.column_stack([np.ones(z.height), z.select(feats).to_numpy()])  # noqa: E731
    return X(te) @ np.linalg.lstsq(X(tr), tr["y"].to_numpy(), rcond=None)[0]


def score(f: pl.DataFrame):
    ea, eb, cl, se = [], [], [], []
    for s in range(2019, LAST + 1):
        te = f.filter(c("season") == s - 1)
        y = te["y"].to_numpy()
        ea.append((forecast(f, ["x", "h"], s) - y) ** 2)
        eb.append((forecast(f, ["x"], s) - y) ** 2)
        cl.append(te["passer"].to_numpy())
        se.append(np.full(te.height, s))
    return gain(np.concatenate(ea), np.concatenate(eb), np.concatenate(cl), np.concatenate(se))


real = score(pay)
cp = []
for _ in range(COPIES):
    sh = pl.concat(
        [
            f.with_columns(h=pl.Series(rng.permutation(f["h"].to_numpy())))
            for (_,), f in pay.group_by("season", maintain_order=True)
        ]
    )
    cp.append(score(sh)[0])
out(
    f"  pays: next season EPA a dropback, habit added, 2019-{LAST}: {txt(real)}; by season {seas(real[3])}"
)
out(f"  copies max {100 * max(cp):+.2f}%; real beats {sum(real[0] > x for x in cp)} of {COPIES}")
keep(out, "I1147 next-season EPA a dropback", real)
out.save()
