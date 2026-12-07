# ruff: noqa: E501
"""referee-crews, shared tables for the exploration (2026-12-07). Discovery only; the 2025 vault is never read.

- `plays()`: play-by-play 2015-2024 with the flag columns and the categories.
- `games()`: one row per game: the referee (the crew), flags and categories, drives, total points, yards a play, EPA a play.
- `crew_to_date()`: each crew's rates before each game (earlier games only, this season and the last at half weight), shrunk to the league.
- `boot()`: a bootstrap interval over blocks (games, or teams).
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
DATA = Path(os.environ.get("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")) / "raw" / "nflverse"
SEASONS = range(2015, 2025)  # the vault (2025) is never read
RNG = np.random.default_rng(0)

PF = ["Unnecessary Roughness", "Roughing the Passer", "Face Mask", "Horse Collar Tackle", "Taunting",
      "Unsportsmanlike Conduct", "Lowering the Head to Initiate Contact", "Personal Foul", "Roughing the Kicker",
      "Disqualification", "Fighting", "Low Block", "Clipping", "Chop Block", "Illegal Blindside Block", "Lowering the Head to Make Contact"]  # fmt: skip
CATS = {
    "false_start": c("penalty_type") == "False Start",
    "hold_off": c("penalty_type") == "Offensive Holding",
    "hold_def": c("penalty_type") == "Defensive Holding",
    "dpi": c("penalty_type") == "Defensive Pass Interference",
    "opi": c("penalty_type") == "Offensive Pass Interference",
    "rtp": c("penalty_type") == "Roughing the Passer",
    "pf": c("penalty_type").is_in(PF),
    "offside": c("penalty_type").is_in(["Defensive Offside", "Neutral Zone Infraction", "Encroachment", "Offside on Free Kick"]),
}
COLS = ["game_id", "play_id", "season", "week", "season_type", "home_team", "away_team", "posteam", "defteam", "drive", "fixed_drive",
        "play_type", "penalty", "penalty_type", "penalty_team", "pass", "rush", "qb_dropback", "air_yards", "yards_gained", "epa",
        "down", "ydstogo", "yardline_100", "qtr", "score_differential", "game_seconds_remaining", "half_seconds_remaining"]  # fmt: skip


def norm(name: pl.Expr) -> pl.Expr:
    return name.str.to_lowercase().str.replace_all(r"[^a-z ]", "").str.strip_chars()


def plays() -> pl.DataFrame:
    parts = []
    for s in SEASONS:
        f = DATA / "pbp" / f"season={s}" / f"play_by_play_{s}.parquet"
        d = pl.read_parquet(f)
        parts.append(d.select([x for x in COLS if x in d.columns]))
    p = pl.concat(parts, how="diagonal_relaxed").filter(c("play_type").is_not_null())
    p = p.with_columns(c("penalty").fill_null(0).cast(pl.Int32))
    p = p.with_columns(**{k: (v & (c("penalty") == 1)).fill_null(False).cast(pl.Int32) for k, v in CATS.items()})
    p = p.with_columns(
        flag_run=((c("rush") == 1) & (c("penalty") == 1)).cast(pl.Int32),
        flag_deep=((c("air_yards") >= 20) & (c("penalty") == 1)).fill_null(False).cast(pl.Int32),
    )
    return p


def games(p: pl.DataFrame) -> pl.DataFrame:
    s = pl.read_parquet(DATA / "schedules" / "games.parquet").filter(c("season").is_in(list(SEASONS)))
    s = s.select("game_id", "season", "week", "game_type", "gameday", "gametime", "weekday", "home_team", "away_team", "total", "total_line", "spread_line",
                 "roof", "div_game", crew=norm(c("referee")))  # fmt: skip
    scrim = p.filter(c("play_type").is_in(["pass", "run"]))
    agg = p.group_by("game_id").agg(
        flags=c("penalty").sum(), **{k: c(k).sum() for k in [*CATS, "flag_run", "flag_deep"]},
        drives=c("fixed_drive").n_unique(), plays_all=pl.len(),
    )
    sc = scrim.group_by("game_id").agg(ypp=c("yards_gained").mean(), epa_pp=c("epa").mean(), scrim=pl.len(),
                                       runs=(c("rush") == 1).sum(), deep=(c("air_yards") >= 20).sum())  # fmt: skip
    g = s.join(agg, on="game_id", how="inner").join(sc, on="game_id", how="left")
    return g.sort("gameday", "gametime", "game_id")


def crew_to_date(g: pl.DataFrame, cols: list[str], per: str | None = "drives", k: float = 16.0, last_w: float = 0.5, league: pl.DataFrame | None = None) -> pl.DataFrame:
    """Each crew's rate of each column before each game: its earlier games this season (weight 1) and last season (weight
    last_w), per `per` (drives, or per game when None), shrunk to the league's rate with k games' worth of weight.
    Returns game_id plus `<col>_crew` (the shrunk rate minus the league's, so 0 is an average crew) and `n_crew` (weighted games)."""
    g = g.with_columns(_i=pl.int_range(pl.len()))
    rows = g.select("game_id", "season", "crew", "_i", *cols, *([per] if per else []))
    out = []
    by_crew = {k_: d for (k_,), d in rows.partition_by("crew", as_dict=True).items()}
    lg_src = rows if league is None else league
    lg_all = lg_src.group_by("season").agg(**{x: c(x).sum() for x in [*cols, *([per] if per else [])]}, n=pl.len())
    for r in rows.iter_rows(named=True):
        d = by_crew[r["crew"]]
        prior = d.filter((c("_i") < r["_i"]) & (c("season") >= r["season"] - 1))
        w = np.where(prior["season"].to_numpy() == r["season"], 1.0, last_w)
        lg = lg_all.filter(c("season") == r["season"] - 1)
        res = {"game_id": r["game_id"], "n_crew": float(w.sum())}
        for x in cols:
            num = float((prior[x].to_numpy() * w).sum())
            den = float((prior[per].to_numpy() * w).sum()) if per else float(w.sum())
            if lg.height:
                lr = lg[x].item() / (lg[per].item() if per else lg["n"].item())
            else:
                lr = num / den if den else 0.0
            kden = k * (lg_src[per].mean() if per else 1.0)
            res[f"{x}_crew"] = (num + lr * kden) / (den + kden) - lr
        out.append(res)
    return pl.DataFrame(out)


def boot(fn, blocks: np.ndarray, n: int = 1000) -> tuple[float, float, float]:
    """fn(index array) -> statistic; resamples whole blocks."""
    keys = np.unique(blocks)
    idx = {k_: np.flatnonzero(blocks == k_) for k_ in keys}
    full = fn(np.arange(len(blocks)))
    bs = []
    for _ in range(n):
        pick = RNG.choice(keys, len(keys))
        bs.append(fn(np.concatenate([idx[k_] for k_ in pick])))
    lo, hi = np.nanpercentile(bs, [5, 95])
    return full, lo, hi


def fmt(t, pct=False, d=3):
    m = 100 if pct else 1
    u = "%" if pct else ""
    return f"{m * t[0]:+.{d}f}{u} (90% {m * t[1]:+.{d}f} to {m * t[2]:+.{d}f})"


_ = re
