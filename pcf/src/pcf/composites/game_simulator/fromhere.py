""" "From here": play many games on from one spot and count how they end (BRIEF.md, outputs)."""

from __future__ import annotations

from collections import Counter

import numpy as np
import polars as pl

from pcf.composites.game_simulator import harness, store
from pcf.composites.game_simulator.engine import simulate
from pcf.composites.game_simulator.ratings import rating

c = pl.col


def matchup_tilt(spec: str, season: int, home: str, away: str, gap: float | None, week: int | None):
    """(tilt for home and away, Elo gap used) for one matchup. `gap` is Elo's expected home
    margin; when left out, the game must be on the season's schedule."""
    d = store.inputs()
    cfg = harness.parse(spec)
    cal = harness.calibrate(spec, season)
    games = harness.season_games(d, season)
    row = games.filter(c("home_team") == home, c("away_team") == away)
    if gap is None:
        if row.is_empty():
            raise ValueError(
                f"{away} at {home} isn't on the {season} schedule: give --gap (Elo's home margin)"
            )
        gap = float(row["gap"][0])
    if week is None:
        week = int(row["week"][0]) if row.height else int(games["week"].max()) + 1
    if not cfg.tilt:
        return np.zeros(2), gap
    base = cal["lambda"] * gap / cal["k"]
    rate = 0.0
    if cfg.rate:
        table = harness._team_table(False, season, season)
        ho, hd = rating(table, season, home, week)
        ao, ad = rating(table, season, away, week)
        rate = cfg.rate * ((ho + ad) + (ao + hd)) / 2 / cal["kappa"]
    return np.clip(np.array([base, -base]) + rate, -1, 1), gap


def play_on(
    spec: str, season: int, tilt: np.ndarray, start: dict | None, n: int, seed: int
) -> pl.DataFrame:
    """`n` fake games of one matchup from `start` (the opening kickoff when None)."""
    d = store.inputs()
    cfg = harness.parse(spec)
    cal = harness.calibrate(spec, season)
    pool = harness.make_pool(d, cfg, season, harness.source_strength(d, cfg, season, cal, False))
    gap = tilt[0] * cal["k"]
    opts = harness.options(cfg)
    return simulate(
        pool, np.tile(tilt, (n, 1)), seed=seed, opts=opts, gap=np.full(n, gap), start=start
    )


def summarise(ev: pl.DataFrame, start: dict | None, n: int) -> dict:
    """Who wins and how the games end. Points scored before the start are added to each side."""
    before = (0, 0) if start is None else tuple(start["score"])
    sim = ev["sim"].to_numpy().astype(np.int64)
    off = ev["off"].to_numpy()
    po, pd = ev["pts_off"].to_numpy().astype(int), ev["pts_def"].to_numpy().astype(int)
    home = before[0] + np.bincount(sim, weights=np.where(off == 0, po, pd), minlength=n).astype(int)
    away = before[1] + np.bincount(sim, weights=np.where(off == 0, pd, po), minlength=n).astype(int)
    margin = home - away
    last = ev.group_by("sim", maintain_order=True).last()
    last_score = (
        ev.filter((c("pts_off") > 0) | (c("pts_def") > 0))
        .group_by("sim", maintain_order=True)
        .last()
    )
    late = last_score.filter(c("half") >= 2, c("clock") <= 120)
    scores = Counter(zip(home.tolist(), away.tolist(), strict=True))
    ot = last.filter(c("half") == 3).height
    return {
        "games": n,
        "home_wins": float((margin > 0).mean()),
        "away_wins": float((margin < 0).mean()),
        "ties": float((margin == 0).mean()),
        "mean_score": (float(home.mean()), float(away.mean())),
        "margin_q10_50_90": [float(np.quantile(margin, q)) for q in (0.1, 0.5, 0.9)],
        "overtime": ot / n,
        "scored_in_last_2_min": late.height / n,
        "kneel_ends_it": last.filter(c("kind") == 5).height / n,
        "common_finals": [(f"{h}-{a}", cnt / n) for (h, a), cnt in scores.most_common(6)],
    }


def from_here(spec: str, season: int, home: str, away: str, start: dict, gap: float | None = None,
              week: int | None = None, n: int = 20_000, seed: int = 0) -> dict:  # fmt: skip
    tilt, gap = matchup_tilt(spec, season, home, away, gap, week)
    out = summarise(play_on(spec, season, tilt, start, n, seed), start, n)
    return out | {
        "season": season,
        "home": home,
        "away": away,
        "elo_home_margin": gap,
        "spec": spec,
    }
