"""Night batch D14: shared loading (seasons stop at 2024, the vault stays closed), a printer and
cluster-bootstrap helpers. Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR at the main data."""

# ruff: noqa: E501, I001

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal
from pcf.data.tables.store import read_part

seal()
c = pl.col
HERE = Path(__file__).resolve().parent
LAST = 2024
SEED = 20261226
DRAWS = 2000


def part(table: str, name: str, first: int, cols: list[str] | None = None) -> pl.DataFrame:
    """A table part for seasons first..2024, read only."""
    lf = read_part(table, name, list(range(first, LAST + 1)))
    if cols:
        lf = lf.select(cols)
    out = lf.collect()
    if "season" in out.columns:
        assert out["season"].max() <= LAST
    return out


class Out:
    def __init__(self, name: str):
        self.name, self.lines, self.seasons = name, [], []

    def __call__(self, *parts) -> None:
        line = " ".join(str(p) for p in parts)
        self.lines.append(line)
        print(line, flush=True)

    def season(self, idea: str, season: int, value: float, n: int, what: str) -> None:
        self.seasons.append({"idea": idea, "what": what, "season": int(season), "value": float(value), "n": int(n)})

    def save(self) -> None:
        (HERE / f"{self.name}.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        if self.seasons:
            pl.DataFrame(self.seasons).write_csv(HERE / f"{self.name}_seasons.csv")


def groups_of(labels) -> list[np.ndarray]:
    _, inv = np.unique(np.asarray(labels), return_inverse=True)
    order = np.argsort(inv, kind="stable")
    cuts = np.flatnonzero(np.diff(inv[order])) + 1
    return np.split(order, cuts)


def boot(stat, labels, draws: int = DRAWS, seed: int = SEED) -> tuple[float, float]:
    """90% interval of stat(row_index) resampling whole clusters."""
    rng = np.random.default_rng(seed)
    g = groups_of(labels)
    out = np.empty(draws)
    for i in range(draws):
        idx = np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))])
        out[i] = stat(idx)
    lo, hi = np.nanpercentile(out, [5, 95])
    return float(lo), float(hi)


def mean_ci(values: np.ndarray, labels, draws: int = DRAWS, seed: int = SEED) -> tuple[float, float, float]:
    """Mean and its 90% interval resampling whole clusters (fast: sums per cluster)."""
    rng = np.random.default_rng(seed)
    _, inv = np.unique(np.asarray(labels), return_inverse=True)
    n = inv.max() + 1
    s, k = np.bincount(inv, values, n), np.bincount(inv, minlength=n)
    w = rng.multinomial(n, np.full(n, 1 / n), size=draws)
    m = (w @ s) / (w @ k)
    lo, hi = np.percentile(m, [5, 95])
    return float(values.mean()), float(lo), float(hi)


def gain_ci(se_new: np.ndarray, se_base: np.ndarray, labels, draws: int = DRAWS, seed: int = SEED):
    """Share of the base's squared error the new forecast removes, 90% interval by cluster."""
    rng = np.random.default_rng(seed)
    _, inv = np.unique(np.asarray(labels), return_inverse=True)
    n = inv.max() + 1
    a, b = np.bincount(inv, se_new, n), np.bincount(inv, se_base, n)
    w = rng.multinomial(n, np.full(n, 1 / n), size=draws)
    g = 1 - (w @ a) / (w @ b)
    lo, hi = np.percentile(g, [5, 95])
    return float(1 - se_new.sum() / se_base.sum()), float(lo), float(hi)


def ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(X, y, rcond=None)[0]


def r(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.corrcoef(x, y)[0, 1])


PBP = ["game_id", "play_id", "season", "season_type", "week", "posteam", "defteam", "drive", "down", "ydstogo", "yardline_100", "play_type",
       "qb_dropback", "qb_scramble", "sack", "pass_attempt", "passer_id", "passer_player_id", "receiver_player_id", "rusher_player_id",
       "air_yards", "shotgun", "epa", "complete_pass", "two_point_attempt", "qb_kneel", "qb_spike", "receiving_yards"]  # fmt: skip


def plays(first: int, cols: list[str] | None = None) -> pl.DataFrame:
    """Regular-season plays with standard team codes, seasons first..2024."""
    from pcf.data.clean.standard import standard_teams

    p = part("play", "pbp", first, cols or PBP).filter(c("season_type") == "REG")
    for col in ("posteam", "defteam"):
        if col in p.columns:
            p = standard_teams(p, col)
    return p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32))


def team_games(first: int) -> pl.DataFrame:
    """Regular-season team-games: schedule, listed starter and coach, spread, result."""
    s = part("team_game", "schedule", first).filter(c("game_type") == "REG").select("game_id", "team", "season", "week", "opponent", "home")
    p = part("team_game", "pregame", first).select("game_id", "team", "qb_id", "coach", "spread")
    x = part("team_game", "result", first).select("game_id", "team", "margin")
    return s.join(p, on=["game_id", "team"], how="left").join(x, on=["game_id", "team"], how="left").sort("team", "season", "week")


def staff(path_root: Path) -> pl.DataFrame:
    from pcf.data.clean.standard import standard_teams

    d = pl.scan_parquet(path_root / "interim" / "coordinators" / "coordinators.parquet").filter(c("season") <= LAST).collect()
    return standard_teams(d, "team").with_columns(c("season").cast(pl.Int32))


def data_root() -> Path:
    from pcf.config import get_config

    return get_config().zone("outputs").parent


def raw_status(first: int) -> pl.DataFrame:
    """Weekly roster status from the raw files (the built part starts in 2016). Before 2016 it is the
    player's last status of the season, so it only says he finished on a reserve list."""
    from pcf.data.clean.standard import standard_teams

    folder = data_root() / "raw" / "nflverse" / "weekly_rosters"
    frames = [pl.read_parquet(next((folder / f"season={s}").glob("*.parquet")), columns=["season", "week", "team", "gsis_id", "status"]) for s in range(first, LAST + 1)]
    d = pl.concat(frames, how="vertical_relaxed").with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))
    return standard_teams(d, "team").drop_nulls("gsis_id").unique(["gsis_id", "season", "week", "team"], keep="first", maintain_order=True)
