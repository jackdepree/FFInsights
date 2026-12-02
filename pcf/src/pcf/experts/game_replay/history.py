"""game-replay's walk-forward history in the standard schema (rule e; decision 0069, calls 32-34), its 200 saved
draws a game, and its MLflow attempt. Outputs in `outputs/game-replay/in_season/<run_id>/`:

- `history.parquet`: per game (keys `game_id`, with season, week, home and away team), quantities
  `home_points`, `away_points`, `home_margin`, `total_points`, each with mean, q10, q50, q90, as of the
  kickoff (every input is from completed games before it; the calibration from earlier seasons);
- `draws.parquet`: 200 calibrated draws a game (`draw`, `home_points`, `away_points`) for the game simulator.

Two variants: `in_season` is the shipped cone (rung 0, a normal cone on Elo's centre, drawn jointly with the
margin-total correlation of earlier seasons' misses); `engine` is the replay's draws on the same centre (rung 3,
the plain shuffle's shape), which tie rung 0 and are kept, unshipped, for the game simulator's build to test.

The shipped cone for each quantity is `SHIP` (set from the ladder's results; decision 0069, call 33): its
draws, moved and scaled by its walk-forward shift and factor. Rows start in 2008 (the first season with an
earlier calibration season), so 2008 is in the history but not scored.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import UTC_TIME
from pcf.experts.game_replay import ladder as L
from pcf.experts.game_replay import report as R

c = pl.col
MODEL, VERSION = "game-replay", "v1"
VARIANT = "in_season"
N_DRAWS = 200
SHIP = {
    "margin": "simple",
    "total": "simple",
}  # rung 0 ships: rung 3 ties it on both (rule k; call 33)
ENGINE = {
    "margin": "plain@centre",
    "total": "plain@centre",
}  # the replay's draws, saved beside it unshipped (call 34)
STD = [
    "as_of",
    "quantity",
    "mean",
    "q10",
    "q50",
    "q90",
    "model",
    "model_version",
    "run_id",
    "train_end",
    "cadence",
]


def calibrated_draws(
    ship: dict[str, str] | None = None,
) -> tuple[pl.DataFrame, np.ndarray, np.ndarray]:
    """The frame and, per game, the shipped cones' calibrated margin and total draws (games, runs)."""
    ship = ship or SHIP
    f, cn = R.cones()
    gid = f["game_id"].to_list()
    out = {}
    if all(ship[q] == "simple" for q in ("margin", "total")):
        # rung 0's normal cones, drawn jointly with the margin-total correlation of earlier seasons' misses
        season = f["season"].to_numpy()
        rm, rt = (f["margin"] - f["c0_margin"]).to_numpy(), (f["total"] - f["c0_total"]).to_numpy()
        rho = np.full(f.height, np.nan)
        for t in np.unique(season):
            tr = (season < t) & np.isfinite(rm) & np.isfinite(rt)
            if tr.sum() >= 100:
                rho[season == t] = np.corrcoef(rm[tr], rt[tr])[0, 1]
        sdm, sdt = L.walk_sd(f, "margin", "c0_margin"), L.walk_sd(f, "total", "c0_total")
        z = np.random.default_rng(L.SEED).standard_normal((2, f.height, L.RUNS))
        z2 = rho[:, None] * z[0] + np.sqrt(1 - np.nan_to_num(rho)[:, None] ** 2) * z[1]
        return (
            f,
            f["c0_margin"].to_numpy()[:, None] + sdm[:, None] * z[0],
            f["c0_total"].to_numpy()[:, None] + sdt[:, None] * z2,
        )
    for q in ("margin", "total"):
        r = ship[q]
        base = r.split("@")[0]
        k, d = L.load_draws(base)
        ix = dict(zip(k["game_id"].to_list(), range(k.height), strict=True))
        d = d[np.array([ix[g] for g in gid])]
        v = d[:, 0] - d[:, 1] if q == "margin" else d[:, 0] + d[:, 1]
        e = cn[(r, q)]
        centre = f[f"c0_{q}"].to_numpy() if r.endswith("@centre") else e["mu"]
        out[q] = centre[:, None] + e["shift"][:, None] + e["k"][:, None] * (v - e["mu"][:, None])
    return f, out["margin"], out["total"]


def build(run_id: str, ship: dict[str, str] | None = None) -> tuple[pl.DataFrame, pl.DataFrame]:
    f, m, t = calibrated_draws(ship)
    ok = np.isfinite(m).all(1) & np.isfinite(t).all(1) & (f["season"].to_numpy() >= 2008)
    f, m, t = f.filter(pl.Series(ok)), m[ok], t[ok]
    home, away = (t + m) / 2, (t - m) / 2
    parts = []
    for qn, v in (
        ("home_points", home),
        ("away_points", away),
        ("home_margin", m),
        ("total_points", t),
    ):
        qs = np.percentile(v, [10, 50, 90], axis=1)
        parts.append(f.select("game_id", "season", "week", "home_team", "away_team", "kickoff").with_columns(
            quantity=pl.lit(qn), mean=pl.Series(v.mean(1)), q10=pl.Series(qs[0]), q50=pl.Series(qs[1]), q90=pl.Series(qs[2])))  # fmt: skip
    h = pl.concat(parts)
    ends = {s: datetime(s + 1, 2, 28, tzinfo=UTC) for s in range(2006, 2025)}
    h = h.with_columns(as_of=c("kickoff").cast(UTC_TIME), train_end=(c("season") - 1).replace_strict(ends, return_dtype=UTC_TIME),
                       model=pl.lit(MODEL), model_version=pl.lit(VERSION), run_id=pl.lit(run_id), cadence=pl.lit("in_season"))  # fmt: skip
    h = h.select("game_id", "season", "week", "home_team", "away_team", *STD)
    sel = np.arange(N_DRAWS)
    dr = pl.DataFrame(
        {
            "game_id": np.repeat(f["game_id"].to_numpy(), N_DRAWS),
            "draw": np.tile(sel, f.height).astype(np.int16),
            # a side's points can't be negative (rule h): the normal cone puts 1.5% of side draws below 0, the
            # replay's 0.3%; the saved draws are clipped at 0 (the history's quantiles are from the unclipped draws)
            "home_points": np.maximum(home[:, sel], 0).ravel().astype(np.float32),
            "away_points": np.maximum(away[:, sel], 0).ravel().astype(np.float32),
        }
    )
    return h, dr


def save(no_log: bool = False, ship: dict[str, str] | None = None) -> dict:
    """The shipped history (rung 0) under `in_season`, and the replay's draws (rung 3, unshipped) under `engine`."""
    out = _save(no_log, ship or SHIP, VARIANT)
    out["engine"] = _save(no_log, ENGINE, "engine")
    return out


def _save(no_log: bool, ship: dict[str, str], variant: str) -> dict:
    from pcf.core import tracking

    if no_log:
        h, dr = build("dry-run", ship)
        print(variant)
        print(
            h.group_by("quantity").agg(
                pl.len(), c("mean").mean(), (c("q90") - c("q10")).mean().alias("width")
            )
        )
        return {}
    with tracking.attempt(MODEL, train_end=datetime(2024, 2, 28, tzinfo=UTC), name=f"game-replay v1 {variant}", variant=variant,
                          params={"ship_margin": ship["margin"], "ship_total": ship["total"], "runs": L.RUNS, "window": 8}) as run:  # fmt: skip
        h, dr = build(run.info.run_id, ship)
        d = get_config().zone("outputs") / MODEL / variant / run.info.run_id
        d.mkdir(parents=True, exist_ok=True)
        h.write_parquet(d / "history.parquet")
        dr.write_parquet(d / "draws.parquet")
        tracking.log_metrics({"rows": float(h.height), "draw_rows": float(dr.height)})
        print(f"saved {h.height} rows and {dr.height} draws to {d}")
        return {"run_id": run.info.run_id, "rows": h.height, "draws": dr.height}
