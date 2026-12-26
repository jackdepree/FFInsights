# ruff: noqa: E501
"""N29: H310 (drops are mostly luck, and never the quarterback's). Rules: N29_bets.md.
Writes n29_drops.txt and _seasons.csv. PFR counts no catchable balls, so the by-week series uses
catches + drops as the catchable ones."""

from __future__ import annotations

import numpy as np
from n29_common import (  # fmt: skip
    LAST,
    SEED,
    Out,
    boot,
    c,
    corr,
    gain,
    keep,
    pbp,
    pl,
    seas,
    seasons_table,
    throws,
    txt,
)

from pcf.validation.crossed import real_share

out = Out("n29_drops")
rng = np.random.default_rng(SEED)

t = throws(pbp(2018)).with_columns(
    comp=c("complete_pass").fill_null(0), yds=c("receiving_yards").fill_null(0.0)
)
rec = (
    t.filter(c("receiver_player_id").is_not_null())
    .group_by("season", id="receiver_player_id", team="posteam")
    .agg(catches=c("comp").sum())
)
rec = (
    rec.sort(["catches", "team"], descending=[True, False])
    .group_by("season", "id", maintain_order=True)
    .agg(team=c("team").first(), catches=c("catches").sum())
)
pfr = seasons_table(
    "player_game",
    "pfr",
    range(2018, LAST + 1),
    ["game_id", "season", "gsis_id", "pfr_rec_receiving_drop", "pfr_pass_passing_drops"],
)
reg = t["game_id"].unique()
pfr = pfr.filter(c("game_id").is_in(reg.implode()))
dr = pfr.group_by("season", id="gsis_id").agg(drops=c("pfr_rec_receiving_drop").sum())
week = rec.join(dr, on=["season", "id"], how="left").with_columns(
    c("drops").fill_null(0).cast(pl.Int64)
)
week = (
    week.with_columns(k=c("drops"), n=(c("catches") + c("drops")).cast(pl.Int64))
    .filter(c("n") >= 40)
    .sort("season", "id")
)

ftn = seasons_table(
    "play",
    "ftn",
    range(2022, LAST + 1),
    ["game_id", "play_id", "is_catchable_ball", "is_contested_ball", "is_drop"],
)
f = t.filter(c("receiver_player_id").is_not_null()).join(
    ftn.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="inner"
)
f = f.filter(c("is_catchable_ball") & ~c("is_contested_ball"))
throw = f.group_by("season", id="receiver_player_id", team="posteam").agg(
    n=pl.len(), k=c("is_drop").sum()
)
throw = (
    throw.sort(["n", "team"], descending=[True, False])
    .group_by("season", "id", maintain_order=True)
    .agg(team=c("team").first(), n=c("n").sum(), k=c("k").sum())
)
throw = throw.filter(c("n") >= 30).sort("season", "id")

qb = (
    pfr.filter(c("pfr_pass_passing_drops").is_not_null())
    .group_by("season", id="gsis_id")
    .agg(k=c("pfr_pass_passing_drops").sum().cast(pl.Int64))
)
qbx = (
    t.filter(c("passer").is_not_null())
    .group_by("season", id="passer")
    .agg(att=pl.len(), comp=c("comp").sum(), yds=c("yds").sum())
)
qbx = (
    qbx.join(qb, on=["season", "id"])
    .filter(c("att") >= 200)
    .with_columns(n=(c("comp") + c("k")).cast(pl.Int64))
    .sort("season", "id")
)


def shares(x: pl.DataFrame) -> dict:
    """Real share of the spread inside each season (pooled by rows), its interval, and the repeat."""
    k, n, s = (
        x["k"].to_numpy().astype(float),
        x["n"].to_numpy().astype(float),
        x["season"].to_numpy(),
    )
    seas_ = np.unique(s)
    rows = [np.flatnonzero(s == v) for v in seas_]

    def stat(i: np.ndarray) -> float:
        num = den = 0.0
        si = s[i]
        for v in seas_:
            j = i[si == v]
            var = np.var(k[j] / n[j], ddof=1)
            num += var * real_share(k[j], n[j]) * len(j)
            den += var * len(j)
        return num / den

    every = np.concatenate(rows)
    lo, hi = boot(stat, x["id"].to_numpy(), draws=1000)
    p = x.join(
        x.select(
            "id",
            season=c("season") - 1,
            k2="k",
            n2="n",
            team2="team" if "team" in x.columns else "id",
        ),
        on=["id", "season"],
    ).sort("season", "id")
    mean_rate = c("k").sum().over("season") / c("n").sum().over("season")
    mean_next = c("k2").sum().over("season") / c("n2").sum().over("season")
    p = p.with_columns(a=c("k") / c("n") - mean_rate, b=c("k2") / c("n2") - mean_next)
    return {
        "real": stat(every),
        "lo": lo,
        "hi": hi,
        "pairs": p,
        "rate": k.sum() / n.sum(),
        "rows": len(k),
        "n": n.mean(),
    }


def repeat(p: pl.DataFrame) -> tuple[float, float, float]:
    a, b = p["a"].to_numpy(), p["b"].to_numpy()
    lo, hi = boot(lambda i: corr(a[i], b[i]), p["id"].to_numpy())
    return corr(a, b), lo, hi


def report(label: str, x: pl.DataFrame, movers: bool = True) -> dict:
    s = shares(x)
    r = repeat(s["pairs"])
    out(f"  {label}: {s['rows']} seasons, {s['n']:.0f} balls each, drop rate {s['rate']:.1%}; real share of the spread {s['real']:+.0%} (90% {s['lo']:+.0%} to {s['hi']:+.0%}); "
        f"repeat r {r[0]:+.3f} (90% {r[1]:+.3f} to {r[2]:+.3f}, n={s['pairs'].height})")  # fmt: skip
    if movers:
        m = s["pairs"].filter(c("team") != c("team2"))
        rm = repeat(m)
        out(f"     on a new team: r {rm[0]:+.3f} (90% {rm[1]:+.3f} to {rm[2]:+.3f}, n={m.height})")
    return {**s, "r": r}


def planted(x: pl.DataFrame, label: str, sds=(0.0, 0.02)) -> None:
    """Every receiver-season redrawn at the league rate (nothing real), then a fixed skill per receiver (sd 2 points)."""
    _, ids = np.unique(x["id"].to_numpy(), return_inverse=True)
    n = x["n"].to_numpy()
    rate = x["k"].sum() / n.sum()
    for sd in sds:
        g = np.random.default_rng(SEED + 5)
        res = []
        for _ in range(50):
            p = np.clip(rate + g.normal(0, sd, ids.max() + 1)[ids], 0.0, 1.0)
            y = x.with_columns(k=pl.Series(g.binomial(n, p)))
            s = shares_quick(y)
            res.append(s)
        real, r, above = (np.array(v) for v in zip(*res, strict=True))
        expect = sd**2 / (sd**2 + np.mean(rate * (1 - rate) / n))
        out(
            f"  planted [{label}] skill sd {sd:.3f}: real share {real.mean():+.0%} (it adds {expect:.0%}), repeat {r.mean():+.3f}; repeat's interval above zero {int(above.sum())} of 50"
        )


def shares_quick(x: pl.DataFrame) -> tuple[float, float, bool]:
    num = den = 0.0
    for (_,), g in x.group_by("season", maintain_order=True):
        var = g.select((c("k") / c("n")).var()).item()
        num += var * real_share(g["k"].to_numpy(), g["n"].to_numpy()) * g.height
        den += var * g.height
    p = x.join(x.select("id", season=c("season") - 1, k2="k", n2="n"), on=["id", "season"]).sort(
        "season", "id"
    )
    a = p.with_columns(
        a=c("k") / c("n") - (c("k") / c("n")).mean().over("season"),
        b=c("k2") / c("n2") - (c("k2") / c("n2")).mean().over("season"),
    )
    u, v, who = a["a"].to_numpy(), a["b"].to_numpy(), a["id"].to_numpy()
    lo, _ = boot(lambda i: corr(u[i], v[i]), who, draws=200)
    return num / den, corr(u, v), lo > 0


out("== planted checks")
planted(week, "PFR, 2018-24")
planted(throw, "FTN, 2022-24")
planted(qbx.select("season", "id", "k", "n"), "the QB, PFR 2018-24", sds=(0.0, 0.005, 0.01))
out("\n== the receiver")
w = report("by week, PFR 2018-24, 40+ (the longer series)", week)
th = report("throw by throw, FTN 2022-24, catchable and not contested, 30+", throw)
out("\n== the quarterback: his receivers' drops per catch or drop, 200+ attempts")
q = report("PFR 2018-24", qbx.select("season", "id", "k", "n"), movers=False)

mostly = w["real"] < 0.5 and w["hi"] < 0.5
skill = w["r"][1] > 0
never = q["r"][1] <= 0
out(
    f"\nrule: mostly luck {mostly} (real share under 50% with its interval); can be a skill {skill} (repeat's interval above zero); never the QB's {never}"
)

# pays: next season's completion rate and yards a throw, drops counted as catches
x = qbx.with_columns(cmp=c("comp") / c("att"), ypa=c("yds") / c("att"), ypc=c("yds") / c("comp"))
x = x.with_columns(
    cmp_adj=(c("comp") + c("k")) / c("att"), ypa_adj=(c("yds") + c("k") * c("ypc")) / c("att")
)
pay = x.join(
    x.select("id", season=c("season") - 1, y_cmp="cmp", y_ypa="ypa"), on=["id", "season"]
).sort("season", "id")
for label, base, adj, y in (
    ("completion rate", "cmp", "cmp_adj", "y_cmp"),
    ("yards a throw", "ypa", "ypa_adj", "y_ypa"),
):
    ea, eb, cl, se = [], [], [], []
    for s in range(2020, LAST + 1):
        tr, te = pay.filter(c("season") < s - 1), pay.filter(c("season") == s - 1)
        errs = []
        for feat in (adj, base):
            b = np.polyfit(tr[feat].to_numpy(), tr[y].to_numpy(), 1)
            errs.append((np.polyval(b, te[feat].to_numpy()) - te[y].to_numpy()) ** 2)
        ea.append(errs[0])
        eb.append(errs[1])
        cl.append(te["id"].to_numpy())
        se.append(np.full(te.height, s))
    g = gain(np.concatenate(ea), np.concatenate(eb), np.concatenate(cl), np.concatenate(se))
    out(
        f"pays, next season's {label} (2020-{LAST}, n={sum(map(len, ea))}): drops counted as catches {txt(g)}; by season {seas(g[3])}"
    )
    keep(out, f"H310 next-season {label}", g)
out.save()
