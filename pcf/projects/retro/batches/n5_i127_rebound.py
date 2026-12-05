# ruff: noqa: E501
"""Night batch N5, team ratings: I127, teams hit hard by injuries rebound.

The idea (IDEAS.md I127): last season's snap-weighted games lost (AGL) goes with this season's
rise in net EPA per play (+0.19), so a team-strength prior should pull an injury-wrecked team back
toward its healthy level faster.

Odds (Claude, mid-November before any test): 50% that it adds 0.5% or more to the week 1-4
of net EPA per play beside last season's rating. Seasons stop at 2024.

Per team-season S (2017-2024): y = the team's mean net EPA per play in weeks 1-4 of S; prior = its
mean net EPA per play over all of season S-1; agl = its games lost in S-1. Walk forward by season:
for each test season T in 2019-2024, fit on seasons before T, predict T. Model A: y ~ prior
(ordinary least squares). Model B: y ~ prior + agl. The gain = 100 * (SSE_A - SSE_B) / SSE_A over
all test team-seasons; a 90% interval by resampling seasons' teams (1000 draws of team-seasons,
seed 0). Also each season's gain; saved as the `_seasons.csv`. Print B's `agl` coefficient for
each fit.

Pass rule (written before the run): PASS if the gain is 0.5% or more and its 90% interval is
above 0.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n5_i127_rebound.py | Out-File -Encoding utf8 projects/retro/batches/n5_i127_rebound.txt
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.data.tables.store import load
from pcf.experts.availability.common import INPUTS, schedule, timeline
from pcf.experts.availability.measures import agl as agl_rows

c = pl.col
HERE = Path(__file__).parent


def net_epa(seasons: list[int]) -> pl.DataFrame:
    """Per team-game: net EPA per play (offense's minus defense's EPA allowed)."""
    tg = load("team_game", parts=["schedule", "efficiency"], seasons=seasons)
    tg = tg.filter(c("game_type") == "REG")
    own = tg.select(
        "game_id", "season", "week", "team", "opponent",
        own_plays=c("eff_plays").cast(pl.Float64),
        own_epa=c("eff_epa").cast(pl.Float64),
    )
    opp = (
        tg.select("game_id", team="opponent", opp_plays=c("eff_plays").cast(pl.Float64),
                  opp_epa=c("eff_epa").cast(pl.Float64))
        .group_by("game_id", "team")
        .agg(opp_plays=c("opp_plays").sum(), opp_epa=c("opp_epa").sum())
    )
    return (
        own.join(opp, on=["game_id", "team"], how="left")
        .with_columns(
            net=(c("own_epa") - c("opp_epa").fill_null(0.0))
            / (c("own_plays") + c("opp_plays").fill_null(0.0)),
        )
        .filter(c("own_plays") > 0)
    )


def season_agl(seasons: list[int]) -> pl.DataFrame:
    """Per team-season: last season's snap-weighted games lost (both sides)."""
    gw = Gateway()
    view = gw.view(END_OF_TIME, "in_season", INPUTS)
    sched = schedule(view, seasons)
    tl = timeline(view, max(seasons), sched).filter(c("season").is_in(seasons))
    a = agl_rows(tl)
    return (
        a.group_by("team", season=c("season"))
        .agg(agl=c("agl").sum())
        .with_columns(c("season") + 1)
        .rename({"season": "S"})
    )


def fit_a(train: np.ndarray, test: np.ndarray) -> np.ndarray:
    """OLS y ~ prior with an intercept; test predictions."""
    xt = np.column_stack([np.ones(len(train)), train[:, 0]])
    beta, *_ = np.linalg.lstsq(xt, train[:, 2], rcond=None)
    return np.column_stack([np.ones(len(test)), test[:, 0]]) @ beta


def fit_b(train: np.ndarray, test: np.ndarray) -> tuple[np.ndarray, float]:
    """OLS y ~ prior + agl with an intercept; test predictions and the agl coef."""
    xt = np.column_stack([np.ones(len(train)), train[:, 0], train[:, 1]])
    beta, *_ = np.linalg.lstsq(xt, train[:, 2], rcond=None)
    xe = np.column_stack([np.ones(len(test)), test[:, 0], test[:, 1]])
    return xe @ beta, float(beta[2])


def main() -> None:
    games = net_epa(list(range(2016, 2024 + 1)))
    print(f"team-games: {games.height:,}", flush=True)
    early = (
        games.filter(c("week") <= 4)
        .group_by("team", season=c("season"))
        .agg(y=c("net").mean(), n=c("net").len())
    )
    full = games.group_by("team", season=c("season")).agg(prior=c("net").mean())
    agls = season_agl(list(range(2016, 2024)))
    rows = (
        early.rename({"season": "S"})
        .join(full.rename({"season": "S_prev", "prior": "prior"}),
              left_on=["team", c("S") - 1], right_on=["team", "S_prev"], how="inner")
        .join(agls, on=["team", "S"], how="inner")
        .sort("S", "team")
    )
    print(f"team-seasons: {rows.height:,}; S {rows['S'].min()}-{rows['S'].max()}", flush=True)
    preds = []
    for t in range(2019, 2024 + 1):
        tr = rows.filter(c("S") < t).select("prior", "agl", "y").to_numpy().astype(float)
        te = rows.filter(c("S") == t).select("prior", "agl", "y").to_numpy().astype(float)
        pa = fit_a(tr, te)
        pb, coef = fit_b(tr, te)
        sa = float(((te[:, 2] - pa) ** 2).sum())
        sb = float(((te[:, 2] - pb) ** 2).sum())
        print(f"  fit -> {t}: B agl coef {coef:+.4f}; season gain "
              f"{100 * (sa - sb) / sa:+.3f}% (n={len(te)})", flush=True)
        preds.append(pl.DataFrame({"S": [t] * len(te), "y": te[:, 2], "pa": pa, "pb": pb}))
    p = pl.concat(preds)
    ya, yb = p["y"].to_numpy(), p["y"].to_numpy()
    ra = (ya - p["pa"].to_numpy()) ** 2
    rb = (yb - p["pb"].to_numpy()) ** 2
    gain = 100 * (ra.sum() - rb.sum()) / ra.sum()
    rng = np.random.default_rng(0)
    idx = np.arange(p.height)
    samp = []
    for _ in range(1000):
        s = rng.choice(idx, size=len(idx), replace=True)
        samp.append(100 * (ra[s].sum() - rb[s].sum()) / ra[s].sum())
    lo, hi = float(np.quantile(samp, 0.05)), float(np.quantile(samp, 0.95))
    print(f"gain {gain:+.3f}% ({lo:+.3f} to {hi:+.3f}); test rows {p.height:,}", flush=True)
    seas = []
    for s in range(2019, 2024 + 1):
        q = p.filter(c("S") == s)
        ya = q["y"].to_numpy()
        ra = (ya - q["pa"].to_numpy()) ** 2
        rb = (ya - q["pb"].to_numpy()) ** 2
        seas.append({"S": s, "gain": 100 * (ra.sum() - rb.sum()) / ra.sum(), "n": q.height})
        print(f"  {s}: gain {seas[-1]['gain']:+.3f}% (n={q.height})", flush=True)
    pl.DataFrame(seas).write_csv(HERE / "n5_i127_rebound_seasons.csv")


if __name__ == "__main__":
    _t0 = datetime.now(UTC)
    main()
    print(f"elapsed {(datetime.now(UTC) - _t0).total_seconds():.0f}s", flush=True)
