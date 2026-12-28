# ruff: noqa: E501
"""H398: do offenses differ most in designed QB runs near the goal line? Rules: RULES.md.
`python h398.py plant` runs only the planted check; `python h398.py real` the rest. Writes h398_*.txt."""

from __future__ import annotations

import sys

import numpy as np
from common import (  # fmt: skip
    COPIES,
    SEED,
    Out,
    c,
    cluster_draws,
    coaches,
    corr,
    main_qb,
    pl,
    plays,
)
from scipy.stats import beta, norm

from pcf.validation.consistency import consistency

ZONES = {"1-5": (1, 5), "6-20": (6, 20), "21+": (21, 99), "1-20": (1, 20)}
rng = np.random.default_rng(SEED + 398)


def table(d: pl.DataFrame, sneaks: bool) -> dict:
    """zone -> (team-seasons, k, n, season) in one fixed team-season order."""
    d = d if sneaks else d.filter(~c("sneak"))
    keys = d.select("posteam", "season").unique().sort("season", "posteam")
    out = {}
    for z, (lo, hi) in ZONES.items():
        x = d.filter(c("yardline_100").is_between(lo, hi))
        x = x.group_by("posteam", "season").agg(k=c("designed").sum(), n=pl.len())
        x = keys.join(x, on=["posteam", "season"], how="left")
        out[z] = (keys, x["k"].to_numpy().astype(float), x["n"].to_numpy().astype(float), keys["season"].to_numpy())  # fmt: skip
    return out


def terms(k, n, season) -> tuple[np.ndarray, float]:
    """Each team-season's squared gap from its season's mean, chance taken out; and the league mean share."""
    p = k / n
    q = np.empty_like(p)
    for s in np.unique(season):
        i = season == s
        m = i.sum()
        q[i] = (p[i] - p[i].mean()) ** 2 * m / (m - 1)
    return q - p * (1 - p) / (n - 1), float(k.sum() / n.sum())


def sd(q) -> float:
    return float(np.sqrt(max(np.mean(q), 0.0)))


def rule(q_in, q_out, draws: list, g: np.random.Generator) -> dict:
    diff = sd(q_in) - sd(q_out)
    boot = [sd(q_in[i]) - sd(q_out[i]) for i in draws]
    lo, hi = np.quantile(boot, [0.05, 0.95])
    copies = []
    for _ in range(COPIES):
        swap = g.random(len(q_in)) < 0.5
        copies.append(sd(np.where(swap, q_out, q_in)) - sd(np.where(swap, q_in, q_out)))
    beats = sum(diff > v for v in copies)
    return {"diff": diff, "lo": float(lo), "hi": float(hi), "beats": beats, "held": lo > 0 and beats == COPIES}  # fmt: skip


def draw_rates(z, mean, spread):
    s = min(spread, 0.95 * np.sqrt(mean * (1 - mean)))
    nu = mean * (1 - mean) / s**2 - 1
    return beta.ppf(norm.cdf(z), mean * nu, (1 - mean) * nu)


def plant(t: dict, out: Out, runs: int = 300) -> None:
    _, k_in, n_in, season = t["1-20"]
    _, k_out, n_out, _ = t["21+"]
    seasons = np.unique(season)
    mean_in = np.array([k_in[season == s].sum() / n_in[season == s].sum() for s in seasons])
    mean_out = np.array([k_out[season == s].sum() / n_out[season == s].sum() for s in seasons])
    si = np.searchsorted(seasons, season)
    n = len(season)
    out(
        f"team-seasons {n}; plays a team-season inside the 20: median {np.median(n_in):.0f}, elsewhere {np.median(n_out):.0f}"
    )
    out(
        f"league share, sneaks out: inside 20 {100 * k_in.sum() / n_in.sum():.2f}%, elsewhere {100 * k_out.sum() / n_out.sum():.2f}%"
    )
    out(
        "\n== planted (spread in points of share: elsewhere / inside the 20) -> how often the rule passes"
    )
    for s_out, s_in in ((1.5, 3.0), (1.0, 2.0), (2.0, 4.0), (1.5, 2.25), (1.5, 1.5)):
        g = np.random.default_rng(SEED + 398 + int(100 * s_out + s_in))
        held, est = 0, []
        for _ in range(runs):
            z1 = g.standard_normal(n)
            z2 = 0.7 * z1 + np.sqrt(1 - 0.49) * g.standard_normal(n)
            r_out, r_in = np.empty(n), np.empty(n)
            for j in range(len(seasons)):
                i = si == j
                r_out[i] = draw_rates(z1[i], mean_out[j], s_out / 100)
                r_in[i] = draw_rates(z2[i], mean_in[j], s_in / 100)
            q_in, _ = terms(g.binomial(n_in.astype(int), r_in).astype(float), n_in, season)
            q_out, _ = terms(g.binomial(n_out.astype(int), r_out).astype(float), n_out, season)
            draws = [g.integers(0, n, n) for _ in range(1000)]
            res = rule(q_in, q_out, draws, g)
            held += res["held"]
            est.append(res["diff"])
        out(
            f"  {s_out:.2f} / {s_in:.2f}: passes {100 * held / runs:.0f}% of {runs}; mean measured gap {100 * np.mean(est):+.2f} points"
        )


def real(d: pl.DataFrame, out: Out) -> None:
    for sneaks in (False, True):
        t = table(d, sneaks)
        n = len(t["1-20"][1])
        draws = [rng.integers(0, n, n) for _ in range(2000)]
        out(
            f"\n== {'with sneaks' if sneaks else 'sneaks left out (main reading)'}: offenses' spread, chance taken out"
        )
        q = {}
        for z in ZONES:
            q[z], m = terms(*t[z][1:])
            b = [sd(q[z][i]) for i in draws]
            lo, hi = np.quantile(b, [0.05, 0.95])
            out(
                f"  {z:>5}: {100 * sd(q[z]):.2f} points (90% {100 * lo:.2f} to {100 * hi:.2f}); league share {100 * m:.2f}%; "
                f"against the average {sd(q[z]) / m:.2f} (90% {lo / m:.2f} to {hi / m:.2f}); plays a team-season {np.median(t[z][2]):.0f}"
            )
        res = rule(q["1-20"], q["21+"], draws, rng)
        out(f"  inside 20 minus elsewhere: {100 * res['diff']:+.2f} points (90% {100 * res['lo']:+.2f} to {100 * res['hi']:+.2f}); beats {res['beats']} of {COPIES} copies; rule {'passes' if res['held'] else 'does not pass'}")  # fmt: skip
        for z in ("1-20", "1-5", "6-20"):
            ratio = [sd(q[z][i]) / sd(q["21+"][i]) for i in draws]
            out(
                f"  {z} over elsewhere: {sd(q[z]) / sd(q['21+']):.2f} times (90% {np.quantile(ratio, 0.05):.2f} to {np.quantile(ratio, 0.95):.2f})"
            )
        rel = []
        m_in, m_out = t["1-20"][1].sum() / t["1-20"][2].sum(), t["21+"][1].sum() / t["21+"][2].sum()
        for i in draws:
            mi, mo = (
                t["1-20"][1][i].sum() / t["1-20"][2][i].sum(),
                t["21+"][1][i].sum() / t["21+"][2][i].sum(),
            )
            rel.append(sd(q["1-20"][i]) / mi - sd(q["21+"][i]) / mo)
        out(
            f"  against each zone's own average, inside 20 minus elsewhere: {sd(q['1-20']) / m_in - sd(q['21+']) / m_out:+.2f} (90% {np.quantile(rel, 0.05):+.2f} to {np.quantile(rel, 0.95):+.2f})"
        )
    whose(d, out)
    repeats(d, out)


def repeats(d: pl.DataFrame, out: Out) -> None:
    """The charter's second test: does an offense's share repeat (odd against even weeks, and next season)?"""
    x = d.filter(~c("sneak"))
    for label, hi in (("inside the 20", 20), ("all plays", 99)):
        y = (
            x.filter(c("yardline_100") <= hi)
            .group_by(team="posteam", season="season", week="week")
            .agg(share=c("designed").mean())
        )
        y = y.with_columns(share=c("share") - c("share").mean().over("season"))
        r = consistency(y, ["share"]).row(0, named=True)
        out(
            f"  repeats, {label}: week r {r['week_r']:+.2f} (90% {r['week_lo']:+.2f} to {r['week_hi']:+.2f}), season r {r['season_r']:+.2f} (90% {r['season_lo']:+.2f} to {r['season_hi']:+.2f}), {r['verdict']}"
        )


def whose(d: pl.DataFrame, out: Out) -> None:
    qb = main_qb(d).rename({"posteam": "team"})
    cal = coaches().with_columns(c("season").cast(pl.Int32))
    x = d.filter(~c("sneak"))
    out("\n== whose is it: the offense's share (season mean out, sneaks out) in adjacent seasons")
    for label, lo, hi in (("inside the 20", 1, 20), ("all plays", 1, 99)):
        y = (
            x.filter(c("yardline_100").is_between(lo, hi))
            .group_by(team="posteam", season="season")
            .agg(v=c("designed").mean())
        )
        y = (
            y.with_columns(v=c("v") - c("v").mean().over("season"))
            .join(qb, on=["team", "season"])
            .join(cal, on=["team", "season"], how="left")
        )
        for who in ("caller", "hc"):
            prev = y.with_columns(season=c("season") + 1)
            pairs_qb = y.join(prev, on=["qb", "season"], suffix="_0").filter(
                c(who) != c(f"{who}_0")
            )
            pairs_call = y.join(prev, on=[who, "season"], suffix="_0").filter(c("qb") != c("qb_0"))
            both = y.join(prev, on=["qb", "season"], suffix="_0").filter(c(who) == c(f"{who}_0"))
            for name, p, cl in (
                ("same QB, new " + who, pairs_qb, "qb"),
                ("same " + who + ", new QB", pairs_call, who),
                ("both kept", both, "qb"),
            ):
                p = p.sort(cl, "season")
                a, b = p["v_0"].to_numpy(), p["v"].to_numpy()
                boot = [corr(a[i], b[i]) for i in cluster_draws(p[cl].to_numpy(), 2000, rng)]
                out(
                    f"  {label:>13}, {name:<22} r {corr(a, b):+.2f} (90% {np.nanquantile(boot, 0.05):+.2f} to {np.nanquantile(boot, 0.95):+.2f}), {p.height} pairs"
                )


if __name__ == "__main__":
    mode = sys.argv[1]
    d = plays()
    out = Out(f"h398_{mode}")
    if mode == "plant":
        plant(table(d, sneaks=False), out)
    else:
        real(d, out)
    out.save()
