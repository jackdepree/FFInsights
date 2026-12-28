# ruff: noqa: E501
"""I1598: a mini value in VOE's slot of WAR's weekly forecast. Rules: MINI_VALUE.md. Needs
`without_voe.py` (projects/war/disagree) on the path. About 80 seconds."""

import numpy as np
import polars as pl
import without_voe as Q

from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
K = 150


def mini(plays: pl.DataFrame) -> pl.DataFrame:
    """VOE's frame (gsis_id, season, job, points, chances) from WAR's plays alone."""
    passed = c("passer_player_id").is_not_null()
    jobs = [
        ("qb", "passer_player_id", passed),
        ("receiver", "receiver_player_id", passed),
        ("back", "rusher_player_id", ~passed),
    ]
    x = pl.concat([
        plays.filter(when & c(who).is_not_null()).select("season", "epa", gsis_id=c(who), job=pl.lit(job))
        for job, who, when in jobs
    ])  # fmt: skip
    x = x.with_columns(over=c("epa") - c("epa").mean().over("season", "job"))
    s = x.group_by("gsis_id", "season", "job").agg(tot=c("over").sum(), chances=pl.len())
    past = pl.concat([
        s.select("gsis_id", "job", season=c("season") + lag, t=c("tot") * w, n=c("chances") * w)
        for lag, w in ((0, 1.0), (1, 0.5), (2, 0.25))
    ])  # fmt: skip
    past = past.group_by("gsis_id", "season", "job").agg(c("t").sum(), c("n").sum())
    out = s.join(past, on=["gsis_id", "season", "job"]).with_columns(points=c("t") / (c("n") + K))
    return out.select("gsis_id", "season", "job", "points", c("chances").cast(pl.Float64))


def main() -> None:
    Q.seal()
    small = mini(D.frames().plays)
    own = R.voe
    before = Q.units_table()
    R.voe = lambda _, m, raw=False: own(small, m, raw)
    after = Q.units_table()
    R.voe = own
    old, new = Q.forecast(before, Q.COLS), Q.forecast(after, Q.COLS)
    none = Q.forecast(before, [x for x in Q.COLS if x != "Pv"])
    for side, label in (("o", "offense"), ("d", "defense")):
        g, lo, hi = (100 * v for v in Q.losses(old, new["mean"].to_numpy(), side))
        print(
            f"{label}: mini against VOE {g:+.3f}% ({lo:+.3f} to {hi:+.3f}) -> {'passes' if lo > -0.25 else 'FAILS'}"
        )
        g, lo, hi = (100 * v for v in Q.losses(none, new["mean"].to_numpy(), side))
        print(f"   mini against nothing {g:+.3f}% ({lo:+.3f} to {hi:+.3f})")
        for s in Q.TEST:
            k = ((old["season"] == s) & (old["side"] == side)).to_numpy()
            y = old["uvg"].to_numpy()[k]
            print(
                f"   {s}: {100 * (1 - np.sum((y - new['mean'].to_numpy()[k]) ** 2) / np.sum((y - old['mean'].to_numpy()[k]) ** 2)):+.3f}%"
            )
    k = (before["side"] == "o").to_numpy()
    b, a = (
        z.sort("game_id", "team", "side").filter(c("side") == "o")["Pv"].to_numpy()
        for z in (before, after)
    )
    print(f"offense column, mini with VOE: r {np.corrcoef(a, b)[0, 1]:.3f} ({k.sum()} unit-games)")


if __name__ == "__main__":
    main()
