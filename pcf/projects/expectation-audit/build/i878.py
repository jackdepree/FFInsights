"""I878: a recentred nflverse `xpass` against PCF's walk-forward `pcf_xpass` (pass rule in
BUILD_BETS.md). Recentred: each play's nflverse `xpass` plus the league's (pass - xpass) over this
season's earlier weeks, pulled toward last season's with a weight of 2,000 plays.

    python projects/expectation-audit/build/i878.py > projects/expectation-audit/build/i878.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from pcf.data.tables.store import read_part  # noqa: E402

c = pl.col
SEASONS = list(range(2006, 2025))
TEST = range(2010, 2025)
PRIOR = 2000.0
KEY = ["game_id", "play_id"]


def plays() -> pl.DataFrame:
    pbp = read_part("play", "pbp", SEASONS).select(
        *KEY, "season", "week", "posteam", "pass", "xpass"
    )
    ours = read_part("play", "pace", SEASONS).select(*KEY, "pcf_xpass")
    d = pbp.join(ours, on=KEY).filter(
        c("xpass").is_not_null(), c("pcf_xpass").is_not_null(), c("pass").is_not_null()
    )
    return d.collect()


def recentre(d: pl.DataFrame) -> pl.DataFrame:
    wk = (
        d.group_by("season", "week")
        .agg(s=(c("pass") - c("xpass")).sum(), n=pl.len())
        .sort("season", "week")
        .with_columns(
            s0=c("s").cum_sum().over("season") - c("s"),
            n0=c("n").cum_sum().over("season") - c("n"),
        )
    )
    last = (
        wk.group_by("season")
        .agg(m=c("s").sum() / c("n").sum())
        .with_columns(c("season") + 1)
    )
    wk = wk.join(last, on="season", how="left").with_columns(c("m").fill_null(0.0))
    wk = wk.with_columns(shift=(c("s0") + PRIOR * c("m")) / (c("n0") + PRIOR))
    return d.join(wk.select("season", "week", "shift"), on=["season", "week"], how="left").with_columns(
        re_xpass=(c("xpass") + c("shift")).clip(0.001, 0.999)
    )


def boot(diff: np.ndarray, weight: np.ndarray, n: int = 2000) -> tuple[float, float, float]:
    """Seasons resampled: the weighted mean of per-season differences and its 90% interval."""
    rng = np.random.default_rng(0)
    ix = rng.integers(0, len(diff), (n, len(diff)))
    means = (diff[ix] * weight[ix]).sum(1) / weight[ix].sum(1)
    mid = float((diff * weight).sum() / weight.sum())
    lo, hi = np.quantile(means, [0.05, 0.95])
    return mid, float(lo), float(hi)


def log_loss(y: pl.Expr, p: pl.Expr) -> pl.Expr:
    p = p.clip(1e-6, 1 - 1e-6)
    return -(y * p.log() + (1 - y) * (1 - p).log())


def main() -> None:
    d = recentre(plays())
    y = c("pass").cast(pl.Float64)
    per = (
        d.filter(c("season").is_in(list(TEST)))
        .group_by("season")
        .agg(
            n=pl.len(),
            nv=log_loss(y, c("xpass")).mean(),
            ours=log_loss(y, c("pcf_xpass")).mean(),
            re=log_loss(y, c("re_xpass")).mean(),
            bias_nv=(y - c("xpass")).mean(),
            bias_ours=(y - c("pcf_xpass")).mean(),
            bias_re=(y - c("re_xpass")).mean(),
        )
        .sort("season")
    )
    pl.Config.set_tbl_rows(30)
    pl.Config.set_tbl_cols(12)
    print("== Play log loss and bias (actual - expected) by season")
    print(per)
    w = per["n"].to_numpy().astype(float)
    base = float((per["ours"].to_numpy() * w).sum() / w.sum())
    mid, lo, hi = boot(per["re"].to_numpy() - per["ours"].to_numpy(), w)
    print(
        f"recentred - pcf_xpass, log loss: {mid / base:+.2%} (90% {lo / base:+.2%} to {hi / base:+.2%}; "
        f"negative favours recentred); seasons better {int((per['re'] < per['ours']).sum())}/{per.height}"
    )

    print("\n== Next game's pass rate from the season's pass rate over expected to date")
    g = d.group_by("season", "week", "posteam").agg(
        rate=y.mean(),
        n=pl.len(),
        **{f"s_{v}": (y - c(x)).sum() for v, x in (("ours", "pcf_xpass"), ("re", "re_xpass"))},
    ).sort("season", "posteam", "week")
    over = ["season", "posteam"]
    g = g.with_columns(
        n0=c("n").cum_sum().over(over) - c("n"),
        **{f"x_{v}": c(f"s_{v}").cum_sum().over(over) - c(f"s_{v}") for v in ("ours", "re")},
    ).filter(c("n0") > 0)
    g = g.with_columns(x_ours=c("x_ours") / c("n0"), x_re=c("x_re") / c("n0"))
    err = {"ours": [], "re": []}
    for s in TEST:
        tr, te = g.filter(c("season") < s), g.filter(c("season") == s)
        for v in err:
            a = np.column_stack([np.ones(tr.height), tr[f"x_{v}"].to_numpy()])
            b = np.linalg.lstsq(a, tr["rate"].to_numpy(), rcond=None)[0]
            e = (te["rate"].to_numpy() - b[0] - b[1] * te[f"x_{v}"].to_numpy()) ** 2
            err[v].append((e.mean(), te.height))
    ours = np.array([e for e, _ in err["ours"]])
    re = np.array([e for e, _ in err["re"]])
    w = np.array([n for _, n in err["ours"]], float)
    base = float((ours * w).sum() / w.sum())
    mid, lo, hi = boot(re - ours, w)
    print(
        f"recentred - pcf_xpass, squared error: {mid / base:+.2%} (90% {lo / base:+.2%} to "
        f"{hi / base:+.2%}); seasons better {int((re < ours).sum())}/{len(re)}"
    )


if __name__ == "__main__":
    main()
