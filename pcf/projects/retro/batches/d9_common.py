# ruff: noqa: E501, I001, B026
"""Night batch D9: shared frames and scoring for the team and game ideas (D9_bets.md).

Reuses team-strength's explore harness (`common.py`, `voe_game.py`): walk-forward ridge, gains with
a 90% interval from resampled clusters, VOE's job sums over this week's lineup. Import after seal().
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "team-strength" / "explore"))
from common import OUTS, RUNS, TESTS, fmt, gain, games, hist, lazy, src, wf  # noqa: E402, F401
from voe_game import job_sums, to_game, voe_values, weights  # noqa: E402, F401

c = pl.col
LAST = 2024
DRAWS = 2000
SEED = 20261207
MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
OFFJ, DEFJ = ["qb", "back", "receiver"], ["rush", "run_d"]
SHIP = OFFJ + DEFJ
COPIES = 19


def team_games(first: int = 2015) -> pl.DataFrame:
    """One row per team and regular-season game: opponent, coach, margin, the closing spread from
    the team's side, total, and its offense's EPA a play (all, pass) with the plays behind each."""
    g = games(first, LAST)
    rows = []
    for me, opp, sign in (("home", "away", 1.0), ("away", "home", -1.0)):
        rows.append(g.select("game_id", "season", "week", "sw", team=c(f"{me}_team"), opponent=c(f"{opp}_team"),
                             coach=c(f"{me}_coach"), margin=sign * c("margin"), spread=sign * c("spread_line"),
                             total=c("total_line"), home=pl.lit(sign > 0)))
    t = pl.concat(rows)
    eff = lazy(src.part("team_game", "efficiency")).filter(c("season").is_between(first, LAST)).select(
        "game_id", "team", "eff_plays", "eff_epa", "eff_pass_plays", "eff_pass_epa")
    t = t.join(eff, on=["game_id", "team"], how="left")
    t = t.with_columns(off_epa=c("eff_epa") / c("eff_plays"), off_pass_epa=c("eff_pass_epa") / c("eff_pass_plays"))
    return t.sort("team", "season", "week")


def ratings() -> pl.DataFrame:
    """game_id, team: team-efficiency's walk-forward ratings going into the game."""
    # filtered at the read: the saved history has the vault season's rows (decision 0079)
    h = pl.scan_parquet(OUTS / RUNS["eff"] / "history.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST).collect()
    return h.select("game_id", "team", "off_rating", "def_rating", "off_pass", "def_pass").unique(["game_id", "team"])


def with_ratings(t: pl.DataFrame) -> pl.DataFrame:
    """Team-games with its own ratings and the opponent's (opp_*)."""
    r = ratings()
    t = t.join(r, on=["game_id", "team"], how="inner")
    return t.join(r.rename({"team": "opponent", **{k: f"opp_{k}" for k in ["off_rating", "def_rating", "off_pass", "def_pass"]}}), on=["game_id", "opponent"], how="inner")


def elo_margin() -> pl.DataFrame:
    h = hist("elo").filter((c("quantity") == "home_margin") & (c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST))
    return h.select("game_id", elo=c("mean"), home_rating="home_rating", away_rating="away_rating")


def lineup() -> pl.DataFrame:
    """weights() (roster, usual snap share, Out or Doubtful) with each player's position."""
    w = weights()
    ro = lazy(src.part("player_game", "roster")).filter(c("season").is_between(2016, LAST)).select("gsis_id", "game_id", "position").unique(["gsis_id", "game_id"])
    return w.join(ro, on=["gsis_id", "game_id"], how="left")


def boot(num: np.ndarray, den: np.ndarray, clusters: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    """sum(num) / sum(den) with a 90% interval from resampled clusters."""
    u, inv = np.unique(clusters, return_inverse=True)
    a, b = np.bincount(inv, num), np.bincount(inv, den)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    d = (w @ a) / (w @ b)
    return float(a.sum() / b.sum()), float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))


def slope(y: np.ndarray, x: np.ndarray, clusters: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    """Slope of y on x (both centred here), 90% interval from resampled clusters."""
    xc, yc = x - x.mean(), y - y.mean()
    return boot(xc * yc, xc * xc, clusters, seed)


def f3(t: tuple[float, float, float], d: int = 3) -> str:
    return f"{t[0]:+.{d}f} (90% {t[1]:+.{d}f} to {t[2]:+.{d}f})"


def shuffled(df: pl.DataFrame, cols: list[str], within: list[str], seed: int) -> pl.DataFrame:
    """These columns moved together to other rows of the same `within` group."""
    rng = np.random.default_rng(seed)
    d = df.with_row_index("_i").with_columns(_r=pl.Series(rng.random(df.height)))
    src_i = d.sort([*within, "_r"])["_i"].to_numpy()
    dst_i = d.sort([*within, "_i"])["_i"].to_numpy()
    out = {}
    for col in cols:
        v = df[col].to_numpy().copy()
        new = v.copy()
        new[dst_i] = v[src_i]
        out[col] = new
    return df.with_columns([pl.Series(k, v) for k, v in out.items()])


def by_season(base_se: np.ndarray, new_se: np.ndarray, season: np.ndarray) -> dict[int, float]:
    return {int(s): float(100 * (1 - new_se[season == s].sum() / base_se[season == s].sum())) for s in np.unique(season)}


class Saver:
    """Per-season gains, written beside the script as <name>_seasons.csv."""

    def __init__(self, name: str):
        self.name, self.rows = name, []

    def add(self, test: str, seasons: dict[int, float], unit: str = "gain_pct") -> None:
        self.rows += [{"test": test, "season": int(s), "value": float(v), "unit": unit} for s, v in seasons.items()]
        print("      by season: " + " ".join(f"{s % 100:02d}:{v:+.3g}" for s, v in seasons.items()), flush=True)

    def write(self) -> None:
        pl.DataFrame(self.rows).write_csv(HERE / f"{self.name}_seasons.csv")


def wf_gain(df: pl.DataFrame, y: str, base: list[str], new: list[str], first_train: int, save: Saver | None, label: str,
            tests=TESTS, cluster: str = "sw") -> tuple[float, float, float]:
    """Walk-forward ridge: what `new` columns add to `base`, percent of squared error removed."""
    te = df["season"].is_in(list(tests)).to_numpy()
    yy = df[y].to_numpy()[te]
    a = (yy - wf(df, base, y=y, first_train=first_train, tests=tests)[te]) ** 2
    b = (yy - wf(df, [*base, *new], y=y, first_train=first_train, tests=tests)[te]) ** 2
    out = gain(a, b, df[cluster].to_numpy()[te])
    print(f"  {label}: {fmt(out)}", flush=True)
    if save is not None:
        save.add(label, by_season(a, b, df["season"].to_numpy()[te]))
    return out
