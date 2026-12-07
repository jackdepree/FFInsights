"""Night batch N17: shared pieces. Odds and pass rules are in N17_bets.md (committed first).
Every season stops at 2024 (decision 0079)."""

# ruff: noqa: E501

from __future__ import annotations

from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.validation.nulls import no_noise

seal()
c = pl.col
LAST = 2024
HERE = Path(__file__).resolve().parent


class Out:
    """Print and keep each line; `save` writes the .txt (and the per-season .csv)."""

    def __init__(self, name: str):
        self.name, self.lines, self.seasons = name, [], []

    def __call__(self, *parts):
        line = " ".join(str(p) for p in parts)
        self.lines.append(line)
        print(line, flush=True)

    def season(self, test: str, by: dict, **extra):
        for s, v in sorted(by.items()):
            self.seasons.append({"test": test, "season": int(s), "gain": float(v), **extra})

    def save(self):
        (HERE / f"{self.name}.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        if self.seasons:
            pl.DataFrame(self.seasons).write_csv(HERE / f"{self.name}_seasons.csv")


def data_dir() -> Path:
    return get_config().zone("outputs").parent


def read_to_last(path, col: str = "season") -> pl.DataFrame:
    """A parquet read that stops at 2024 at the read."""
    return pl.scan_parquet(path).filter(c(col) <= LAST).collect()


# ---------------------------------------------------------------- VOE's roster-change test
def gain_frame(g) -> pl.DataFrame:
    """A `voe.rct.Gain`'s squared errors as a scored frame for `pcf.validation.compare`."""
    return pl.DataFrame({"team": g.teams.astype(str), "season": g.seasons, "block": g.teams.astype(str), "loss": g.se1})


def harness(new, base) -> str:
    """`no_noise` on two Gains (same rows), teams resampled (a retrospective test)."""
    verdict, comp = no_noise(gain_frame(new), gain_frame(base), ["team", "season"], block="block")
    return f"{verdict} ({comp.verdict})"


def versus_txt(rct, new, base) -> tuple[str, float, float, float]:
    d, lo, hi = rct.versus(new, base)
    return f"{100 * d:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f})", d, lo, hi


def by_season_diff(new, base) -> dict:
    return {s: 100 * (new.by_season[s] - base.by_season[s]) for s in new.by_season}


def seasons_txt(by: dict) -> str:
    return ", ".join(f"{s} {v:+.1f}" for s, v in sorted(by.items()))
