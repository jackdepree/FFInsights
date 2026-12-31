"""RULES.md's test D (brief, step 5): when a rusher sits in the same game, how far does each
version's rating gap go with the drop in his team's pressure. war/onoff's own design and saved
rows (2019-2024 here, so every version has PFR's pressures); only the VOE rating is swapped.
`python .../causal.py planted` first (no real result), then `... run <base>`."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "war" / "onoff"))
import core  # noqa: E402
import judge  # noqa: E402

c = pl.col
SEASONS = list(range(2019, 2025))
ALL_ROWS, RAT = judge.rows_of, judge.RAT
judge.rows_of = lambda design, job, what: ALL_ROWS(design, job, what).filter(c("season").is_in(SEASONS))
judge.Design.factor = lambda self, model: 1.0  # per spread of the gap, so units drop out


def design(vals: pl.DataFrame) -> tuple:
    """The judge's pass-rush design with this version's values in VOE's place."""
    v = vals.select(pid="gsis_id", season=c("season") + 1, new="v", n="n")
    r = RAT.filter(c("job") == "rush").join(v, on=["pid", "season"], how="left")
    repl = r.filter(c("n") >= 50).group_by("season").agg(q=c("new").quantile(0.25))
    r = r.join(repl, on="season", how="left").with_columns(voe=c("new"), voe_repl=c("q")).select(RAT.columns)
    judge.RAT = pl.concat([RAT.filter(c("job") != "rush"), r])
    d = judge.Design("main", "rush", "y")
    fit = d.one(d.gap("voe", d.vector("voe")))
    null = [d.one(p) for p in d.shuffles("voe")]
    return d, fit, np.array([n["b"] * n["sd"] for n in null])


def main(mode: str, base: str = "press", names: tuple = core.VERSIONS) -> None:
    g = core.games()
    rat = core.ratings(g, base)
    got = {n: design(rat[n]) for n in names}
    d0, f0, null0 = got["v4"]
    print(f"{d0.n} dropbacks, {d0.men} men, seasons 2019-2024; points of pressure per spread of the rating gap")
    z = judge.Z90
    for n, (d, fit, null) in got.items():
        assert d.n == d0.n and np.array_equal(d.ry, d0.ry)
        se = max(float(np.sqrt(d.cluster_cov(fit["infl"][:, None])[0, 0])) * fit["sd"], float(null.std()))
        u = fit["infl"] * fit["sd"] - f0["infl"] * f0["sd"]
        dse = max(float(np.sqrt(max(d.cluster_cov(u[:, None])[0, 0], 0))), float((null - null0).std())) if n != "v4" else 0.0
        if mode == "planted":
            line = f"  {n:13s} a true 0.9 a spread found {np.mean(null + 0.009 - z * se > 0):.0%}, nothing planted {np.mean(null - z * se > 0):.0%}"
            if n != "v4":
                line += "; a true gap over v4 of " + ", ".join(f"+{p:.1f} found {np.mean((null - null0) + p / 100 - z * dse > 0):.0%}" for p in (0.1, 0.2, 0.4))
            print(line)
        else:
            e = 100 * fit["b"] * fit["sd"]
            line = f"  {n:13s} {e:+.2f} ({e - 100 * z * se:+.2f} to {e + 100 * z * se:+.2f})"
            if n != "v4":
                diff = e - 100 * f0["b"] * f0["sd"]
                line += f"; less v4 {diff:+.2f} ({diff - 100 * z * dse:+.2f} to {diff + 100 * z * dse:+.2f})"
            by = []
            for s in SEASONS:
                m = d.season[d.g] == s
                rx, ry = fit["rx"][m], d.ry[m]
                by.append(f"{s} {100 * fit['sd'] * float(rx @ ry / (rx @ rx)):+.2f}")
            print(line + "\n      by season: " + ", ".join(by))


if __name__ == "__main__":
    main(*sys.argv[1:])
