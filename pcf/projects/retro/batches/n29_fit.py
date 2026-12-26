# ruff: noqa: E501
"""N29: H297 (some quarterbacks fit a coach beyond what each brings alone). Rules: N29_bets.md.
Writes n29_fit.txt and _seasons.csv. Before 2009 an incompletion's receiver has no id (docs/DATA_SOURCES.md, targets 2003-2008), so
targets start in 2009 and QB-seasons in 2010 (the rules said 2006)."""

from __future__ import annotations

import numpy as np
from n29_common import (  # fmt: skip
    COPIES,
    LAST,
    SEED,
    Out,
    c,
    gain,
    keep,
    pbp,
    pl,
    positions,
    roster,
    seas,
    throws,
    txt,
)

from pcf.validation.crossed import pair_variance

out = Out("n29_fit")
rng = np.random.default_rng(SEED)
FIRST = 2009

d = pbp(FIRST)
t = throws(d).filter(c("receiver_player_id").is_not_null() & c("passer").is_not_null())
t = t.with_columns(y=c("receiving_yards").fill_null(0.0))
pos = positions(roster()).select(r="gsis_id", season="season", pos="pos")
cells = (
    t.group_by("season", r="receiver_player_id", q="passer")
    .agg(n=pl.len(), y=c("y").sum())
    .join(pos, on=["r", "season"], how="left")
    .with_columns(c("pos").fill_null("other"))
)

exp_rows = []
for s in range(FIRST + 1, LAST + 1):
    past = cells.filter(c("season") < s)
    mu = past.group_by("pos").agg(mu=c("y").sum() / c("n").sum())
    tot = past.group_by("r").agg(tn=c("n").sum(), ty=c("y").sum())
    with_q = past.group_by("r", "q").agg(qn=c("n").sum(), qy=c("y").sum())
    now = (
        cells.filter(c("season") == s)
        .join(mu, on="pos", how="left")
        .join(tot, on="r", how="left")
        .join(with_q, on=["r", "q"], how="left")
    )
    now = now.with_columns([c(x).fill_null(0) for x in ("tn", "ty", "qn", "qy")])
    exp_rows.append(
        now.with_columns(exp=(c("ty") - c("qy") + 60 * c("mu")) / (c("tn") - c("qn") + 60))
    )
e = pl.concat(exp_rows, how="diagonal_relaxed")

attempts = (
    t.group_by("season", q="passer", coach="coach")
    .len()
    .sort(["len", "coach"], descending=[True, False])
)
main = attempts.group_by("season", "q", maintain_order=True).agg(coach=c("coach").first())
db = (
    d.filter((c("qb_dropback") == 1) & c("passer").is_not_null())
    .group_by("season", q="passer")
    .agg(epa=c("epa").mean())
)
x = (
    e.group_by("season", "q")
    .agg(n=c("n").sum(), y=c("y").sum(), ex=(c("n") * c("exp")).sum())
    .filter(c("n") >= 150)
)
x = x.join(main, on=["season", "q"]).join(db, on=["season", "q"]).sort("season", "q")
x = x.with_columns(v=(c("y") - c("ex")) / c("n"), ypt=c("y") / c("n"))
x = x.with_columns(
    [(c(k) - c(k).mean().over("season")).alias(f"{k}_c") for k in ("v", "ypt", "epa")]
)
out(
    f"QB-seasons (150+ throws) {FIRST + 1}-{LAST}: {x.height}; QBs {x['q'].n_unique()}; coaches {x['coach'].n_unique()}; "
    f"QBs with 2+ coaches {x.group_by('q').agg(c('coach').n_unique()).filter(c('coach') > 1).height}; sd of the value {x['v_c'].std():.3f} yards a target"
)

sd = lambda v: float(np.sign(v) * np.sqrt(abs(v)))  # noqa: E731
real = pair_variance(x, "q", "coach", "season", "v_c", draws=2000, seed=SEED)

# the null: QB part + coach part + noise on the real graph, no pair part
_, qi = np.unique(x["q"].to_numpy(), return_inverse=True)
_, ki = np.unique(x["coach"].to_numpy(), return_inverse=True)
_, pi = np.unique((x["q"] + "|" + x["coach"]).to_numpy(), return_inverse=True)


def simulate(res: dict, total: float, g: np.random.Generator, pair_sd: float = 0.0) -> pl.DataFrame:
    vq, vk = max(res["cov_a_only"], 0.0), max(res["cov_b_only"], 0.0)
    y = (g.normal(0, np.sqrt(vq), qi.max() + 1)[qi] + g.normal(0, np.sqrt(vk), ki.max() + 1)[ki]
         + g.normal(0, np.sqrt(max(total - vq - vk, 0.0)), len(qi)) + g.normal(0, pair_sd, pi.max() + 1)[pi])  # fmt: skip
    f = x.select("season", "q", "coach").with_columns(v=pl.Series(y))
    return f.with_columns(v=c("v") - c("v").mean().over("season"))


def null_copies(res, total, g):
    return [
        pair_variance(simulate(res, total, g), "q", "coach", "season", "v")["pair_var"]
        for _ in range(COPIES)
    ]


total = float(x["v_c"].var())
copies = null_copies(real, total, rng)
top = max(copies)

out("\n== planted checks (simulated on the real QB-coach-season graph; a pair part added)")
for size in (0.0, 0.2, 0.35, 0.5):
    g = np.random.default_rng(SEED + 11)
    ps, held = [], 0
    for _ in range(200):
        r = pair_variance(
            simulate(real, total - size**2, g, size),
            "q",
            "coach",
            "season",
            "v",
            draws=300,
            seed=int(g.integers(1e9)),
        )
        ps.append(r["pair_var"])
        held += r["lo90"] > 0 and r["pair_var"] > top
    out(
        f"  planted pair sd {size:.2f}: mean estimate sd {sd(np.mean(ps)):+.3f}; rule holds {held} of 200"
    )

out("\n== H297: the pair's own part, yards a target above the receivers' work with other passers")
out(
    f"  same QB and coach: cov {real['cov_pair']:+.4f} (n={real['n_pair']}); same QB, new coach {real['cov_a_only']:+.4f} (n={real['n_a_only']}); "
    f"same coach, new QB {real['cov_b_only']:+.4f} (n={real['n_b_only']})"
)
out(
    f"  pair variance {real['pair_var']:+.4f} (90% {real['lo90']:+.4f} to {real['hi90']:+.4f}), as an sd {sd(real['pair_var']):+.3f} yards (90% {sd(real['lo90']):+.3f} to {sd(real['hi90']):+.3f})"
)
out(
    f"  copies with no pair part: max {top:+.4f}, mean {np.mean(copies):+.4f}; real beats {sum(real['pair_var'] > v for v in copies)} of {COPIES}"
)
e2 = pair_variance(x, "q", "coach", "season", "epa_c", draws=2000, seed=SEED)
out(
    f"  beside, EPA a dropback: pair variance {e2['pair_var']:+.5f} (90% {e2['lo90']:+.5f} to {e2['hi90']:+.5f}), sd {sd(e2['pair_var']):+.3f}; "
    f"pair {e2['cov_pair']:+.5f}, QB {e2['cov_a_only']:+.5f}, coach {e2['cov_b_only']:+.5f}"
)

# pays: next season yards a target, returning coach
rows = []
hist = x.select("q", "coach", "season", "n", "v_c")
for s, q, k, yy in x.select("season", "q", "coach", "ypt_c").iter_rows():
    h = hist.filter((c("q") == q) & (c("season") < s))
    w = h.filter(c("coach") == k)
    if w.height == 0:
        continue
    n, v, nk = h["n"].to_numpy(), h["v_c"].to_numpy(), w["n"].sum()
    pooled = float((n * v).sum() / n.sum())
    pair = float((w["n"] * w["v_c"]).sum() / nk - pooled) * nk / (nk + 300)
    rows.append((s, q, yy, pooled, pair))
p = pl.DataFrame(rows, schema=["season", "q", "y", "pooled", "pair"], orient="row").sort(
    "season", "q"
)


def score(f: pl.DataFrame):
    ea, eb, cl, se = [], [], [], []
    for s in range(2013, LAST + 1):
        tr, te = f.filter(c("season") < s), f.filter(c("season") == s)
        errs = []
        for feats in (["pooled", "pair"], ["pooled"]):
            X = np.column_stack([np.ones(tr.height), tr.select(feats).to_numpy()])
            b = np.linalg.lstsq(X, tr["y"].to_numpy(), rcond=None)[0]
            errs.append(
                (
                    np.column_stack([np.ones(te.height), te.select(feats).to_numpy()]) @ b
                    - te["y"].to_numpy()
                )
                ** 2
            )
        ea.append(errs[0])
        eb.append(errs[1])
        cl.append(te["q"].to_numpy())
        se.append(np.full(te.height, s))
    return gain(np.concatenate(ea), np.concatenate(eb), np.concatenate(cl), np.concatenate(se))


g1 = score(p)
out(
    f"\n== pays: next season's yards a target, QB with a returning coach, 2013-{LAST} (n={p.filter(c('season') >= 2013).height}): "
    f"the pair's part added: {txt(g1)}"
)
out(f"  by season {seas(g1[3])}")
keep(out, "H297 pair part, next season yards a target", g1)
out.save()
