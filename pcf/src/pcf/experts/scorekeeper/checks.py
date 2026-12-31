"""The brief's two assumption checks on the observed stadium leans (diagnostics, not gates).

- **Crew changes:** a stadium-season's lean against the mean of that stadium's previous three,
  in units of the column's robust spread of such residuals. A steady crew leaves about as many
  beyond 3 as a normal curve (0.27%); replaced crews leave more.
- **Shared buildings:** two tenants in one building share its crew, so their leans should be
  closer than two random teams' (schedules differ, so sampling noise alone is too tight a bar).
"""

from __future__ import annotations

import numpy as np
import polars as pl

c = pl.col
FAR = 3.0
CHANCE = 0.0027


def crew_changes(stadiums: pl.DataFrame) -> pl.DataFrame:
    """From `crew.by_stadium`: per column, stadium-seasons with a lean far from the stadium's
    previous three seasons. Returns column, stadium_id, season, resid, z."""
    st = stadiums.sort("column", "stadium_id", "season")
    prior = st.select("column", "stadium_id", "season", "C")
    j = (
        st.join(prior, on=["column", "stadium_id"], suffix="_p")
        .filter(c("season_p") < c("season"), c("season_p") >= c("season") - 3)
        .group_by("column", "stadium_id", "season")
        .agg(C=c("C").first(), m=c("C_p").mean())
        .with_columns(resid=c("C") - c("m"))
    )
    sd = (1.4826 * (c("resid") - c("resid").median()).abs().median()).over("column")
    return j.with_columns(z=c("resid") / sd).sort("column", "stadium_id", "season")


def tenants(obs: pl.DataFrame, draws: int = 2000, seed: int = 0) -> pl.DataFrame:
    """From `crew.observed`: per column, whether two tenants' leans are closer than two random
    teams' of the same season. `ratio` is the tenants' mean squared gap over the random pairs';
    `p` the share of random draws as close as the tenants. Returns column, pairs, ratio, p."""
    key = ["column", "stadium_id", "season"]
    pair = obs.join(obs, on=key, suffix="_b").filter(c("team") < c("team_b"))
    rng = np.random.default_rng(seed)
    out = []
    for (name,), g in pair.sort(*key).group_by(["column"], maintain_order=True):
        o = obs.filter(c("column") == name)
        by = {s: v["C"].to_numpy() for (s,), v in o.sort("team").group_by(["season"])}
        real = float(((g["C"] - g["C_b"]) ** 2).mean())
        null = np.zeros(draws)
        for season in g["season"].to_list():
            x = by[season]
            i = rng.integers(0, len(x), draws)
            j = (i + rng.integers(1, len(x), draws)) % len(x)
            null += (x[i] - x[j]) ** 2
        null /= g.height
        out.append(
            {
                "column": name,
                "pairs": g.height,
                "ratio": real / float(null.mean()),
                "p": float((null <= real).mean()),
            }
        )
    return pl.DataFrame(out)
