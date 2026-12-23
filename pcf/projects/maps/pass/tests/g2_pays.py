# ruff: noqa: E501
"""Does group 2b's real part pay? Next season beside last season's own number, fit on 2022->2023,
scored on 2023->2024, QBs with 150+ dropbacks in both seasons. H323: the mix of long-hold endings
on next season's sack rate. I1121: the off-script share on next season's points a dropback."""

import common as K
import numpy as np
import polars as pl
from common import c, say


def main():
    d = K.dropbacks((2022, 2023, 2024))
    d = d.with_columns((c("read_thrown").is_in(["SD", "CHK"]).fill_null(False) | c("is_throw_away").fill_null(False) | (c("qb_scramble") == 1)).alias("off"),
                       ((c("time_to_throw") >= 3) & (c("sack") == 0)).fill_null(False).alias("longt"))
    t = d.group_by("season", "qb").agg(pl.len().alias("n"), c("sack").mean(), c("epa").mean(), c("off").mean(),
                                       c("is_throw_away").fill_null(False).filter(c("longt")).mean().alias("away")).filter(c("n") >= 150)
    t = t.with_columns([(c(x) - c(x).mean().over("season")).alias(x) for x in ("sack", "epa", "off", "away")])
    p = t.join(t.with_columns((c("season") - 1).alias("season")), on=["season", "qb"], suffix="_n")
    tr, te = p.filter(c("season") == 2022), p.filter(c("season") == 2023)
    rng = np.random.default_rng(12)
    say(f"Fit on {tr.height} QBs, scored on {te.height}. Change in squared error against his own last-season number alone.")
    for label, target, extra in (("H323: sack rate, adding throwaway share on long holds", "sack", "away"),
                                 ("I1121: points a dropback, adding off-script share", "epa", "off")):
        def gain(xtr, xte, ytr, yte, target=target):
            m = lambda f, x: np.column_stack([np.ones(f.height), f[target].to_numpy(), *x])  # noqa: E731
            p0 = m(te, []) @ K.ridge(m(tr, []), ytr, 0.01)
            p1 = m(te, [xte]) @ K.ridge(m(tr, [xtr]), ytr, 0.01)
            diff, se0 = (yte - p0) ** 2 - (yte - p1) ** 2, (yte - p0) ** 2
            return 100 * diff.sum() / se0.sum(), diff, se0

        xtr, xte = tr[extra].to_numpy(), te[extra].to_numpy()
        ytr, yte = tr[target + "_n"].to_numpy(), te[target + "_n"].to_numpy()
        v, diff, se0 = gain(xtr, xte, ytr, yte)
        lo, hi = K.boot_ratio(diff, se0, np.arange(len(diff)))
        null = [gain(rng.permutation(xtr), rng.permutation(xte), ytr, yte)[0] for _ in range(19)]
        say(f"  {label}: {v:+.1f}% [{100 * lo:+.1f}, {100 * hi:+.1f}], copies up to {max(null):+.1f}%")
        a, b = rng.standard_normal(tr.height), rng.standard_normal(te.height)
        for size in (0.0, 0.5):
            say(f"    planted check: {size:.1f} of the target's spread tied to a made-up input -> {gain(a, b, ytr + size * ytr.std() * a, yte + size * ytr.std() * b)[0]:+.1f}%")


if __name__ == "__main__":
    main()
