"""What aging's build shares (projects/aging/BRIEF.md; decision 0056): positions, sides, seasons,
the cache and report folders, the report writer and the players-resampled gain.

**Positions** (decision 0056, call 2): the roster's position, by the season's mode, mapped to QB,
RB (with FB, HB), WR, TE, OL (T, G, C, OT, OG), DL (DE, DT, NT), LB (OLB, ILB, MLB), DB (CB, S,
SS, FS, SAF; the roster calls corners DB from 2016), K, P and LS.

**Two kinds of usage share** (the brief's terms):
- `touch`: QB dropbacks, RB carries plus targets, WR and TE targets, over his team's, 2002 on;
- `snap`: snaps on his side (offense; defense; special teams for K, P, LS) over his team's, 2013 on.
Both are summed over every game he was on the team's game-day roster, so missed games and
benchings count as lost usage. A player out of the league next season has a share of 0.

The 2025 vault stays closed: nothing here reads a season after `LAST`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config

c = pl.col
PROJECT = "aging"
FIRST_PBP = 1999  # mileage counts from here
FIRST = 2002  # rosters, touch share
FIRST_SNAP = 2013  # snap counts
LAST = 2024  # the last season read; 2025 is the vault
TEST = tuple(range(2016, 2025))  # target seasons
EARLY = tuple(range(2010, 2016))  # the earlier-seasons check (W14)
COPIES = 19
Z80 = 1.2815515655446004
POS = {
    "QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE",
    "OL": "OL", "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL",
    "DL": "DL", "DE": "DL", "DT": "DL", "NT": "DL",
    "LB": "LB", "OLB": "LB", "ILB": "LB", "MLB": "LB",
    "DB": "DB", "CB": "DB", "S": "DB", "SS": "DB", "FS": "DB", "SAF": "DB",
    "K": "K", "P": "P", "LS": "LS",
}  # fmt: skip
SKILL = ("QB", "RB", "WR", "TE")
ALL = ("QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB", "K", "P", "LS")
SIDE = {p: "offense" for p in ("QB", "RB", "WR", "TE", "OL")} | {
    p: "defense" for p in ("DL", "LB", "DB")
} | {p: "st" for p in ("K", "P", "LS")}
KINDS = {"touch": SKILL, "snap": ALL}
FIRST_OF = {"touch": FIRST, "snap": FIRST_SNAP}
STAR_POS = ("QB", "RB")
AGE_BANDS = ((-1.0, 26.0), (26.0, 30.0), (30.0, 99.0))  # under 26, 26-29, 30+


def cache_dir() -> Path:
    path = get_config().zone("interim") / "aging_build"
    path.mkdir(parents=True, exist_ok=True)
    return path


def report_dir() -> Path:
    path = Path(__file__).resolve().parents[4] / "projects" / "aging" / "build"
    path.mkdir(parents=True, exist_ok=True)
    return path


class Report:
    """Lines printed and kept, written to `projects/aging/build/<name>.txt`, with metrics."""

    def __init__(self, name: str):
        self.name = name
        self.lines: list[str] = []
        self.metrics: dict[str, float] = {}

    def __call__(self, *lines: str) -> None:
        for line in lines or ("",):
            print(line, flush=True)
            self.lines.append(line)

    def metric(self, key: str, value: float) -> None:
        self.metrics[key] = float(value)

    def save(self) -> Path:
        path = report_dir() / f"{self.name}.txt"
        path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        return path


def rng(offset: int = 0) -> np.random.Generator:
    return np.random.default_rng(get_config().seed + offset)


def cluster_gain(
    err_old: np.ndarray, err_new: np.ndarray, ids: np.ndarray, draws: int = 1000, seed: int = 0
) -> tuple[float, float, float]:
    """The share of the old model's (weighted) error the new one removes, positive when the new
    is better, with a 90% interval from resampling players (`ids`)."""
    _, inv = np.unique(ids, return_inverse=True)
    a = np.bincount(inv, err_new)
    b = np.bincount(inv, err_old)
    if b.sum() <= 0:
        return 0.0, 0.0, 0.0
    idx = rng(seed).integers(0, len(a), (draws, len(a)))
    g = 1 - a[idx].sum(1) / b[idx].sum(1)
    return float(1 - a.sum() / b.sum()), float(np.quantile(g, 0.05)), float(np.quantile(g, 0.95))


def fmt(g: tuple[float, float, float]) -> str:
    return f"{100 * g[0]:+.2f}% ({100 * g[1]:+.2f}% to {100 * g[2]:+.2f}%)"


def clear(g: tuple[float, float, float]) -> bool:
    return g[1] > 0


def age_band(age: pl.Expr) -> pl.Expr:
    return (
        pl.when(age < 26).then(pl.lit("under 26")).when(age < 30).then(pl.lit("26-29"))
        .otherwise(pl.lit("30+"))
    )  # fmt: skip
