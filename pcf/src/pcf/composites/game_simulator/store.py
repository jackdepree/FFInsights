"""The only module here that reads or writes files. It saves what `records` built through the
gateway (so twenty seasons are cleaned once) and the harness's runs, under the outputs zone."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import numpy as np
import polars as pl

from pcf.composites.game_simulator import records as R
from pcf.config import get_config
from pcf.data.gateway import Gateway, TableSource

c = pl.col
FIRST = 1999  # ratings of 2000 read 1999; no pool draws from it
LAST = 2024
VAULT = 2025  # its frozen one-time test is all of 2025 (decision 0158)
EP_CACHE: dict = {}


def root() -> Path:
    return get_config().zone("outputs") / "game-simulator"


@dataclass
class Data:
    """Everything the simulator reads: the records, and the games with Elo's expected margin."""

    records: pl.DataFrame
    games: pl.DataFrame
    _ep: dict = field(default_factory=dict)

    def ep(self, season: int) -> np.ndarray:
        first, last = R.ep_seasons(season)
        if (first, last) not in self._ep:
            self._ep[first, last] = R.ep_table(self.records, first, last)
        return self._ep[first, last]


def assemble(seasons: list[int]) -> Data:
    """Records and games for `seasons` through the gateway, a season at a time."""
    frames = []
    for s in seasons:
        frames.append(R.records_season(Gateway(TableSource(seasons=[s])), s))
    every = Gateway(TableSource(seasons=list(range(FIRST, max(seasons) + 1))))
    games = R.games_table(every, seasons)
    gap = R.elo_gaps(every, [s for s in seasons if s > FIRST])
    games = games.join(gap, on="game_id", how="left")
    return Data(pl.concat(frames), games)


def folder(vault: bool = False) -> Path:
    return root() / ("vault_inputs" if vault else "inputs")


def build(open_vault: bool = False) -> Data:
    """Build and save the inputs. Without `open_vault` nothing from the vault season is read."""
    last = VAULT if open_vault else LAST
    data = assemble(list(range(FIRST, last + 1)))
    out = folder(open_vault)
    out.mkdir(parents=True, exist_ok=True)
    data.records.write_parquet(out / "records.parquet")
    data.games.write_parquet(out / "games.parquet")
    return data


@cache
def inputs(vault: bool = False) -> Data:
    out = folder(vault)
    return Data(pl.read_parquet(out / "records.parquet"), pl.read_parquet(out / "games.parquet"))


# --- the harness's runs -------------------------------------------------------------------------


def path(name: str, vault: bool = False) -> Path:
    out = root() / ("vault_runs" if vault else "runs")
    out.mkdir(parents=True, exist_ok=True)
    return out / name


def saved_json(name: str, vault: bool = False) -> dict | None:
    p = path(name, vault)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def write_json(name: str, value: dict, vault: bool = False) -> None:
    path(name, vault).write_text(json.dumps(value, indent=1), encoding="utf-8")


def saved_frame(name: str, vault: bool = False) -> pl.DataFrame:
    return pl.read_parquet(path(name, vault))


def write_frame(name: str, frame: pl.DataFrame, vault: bool = False) -> None:
    final = path(name, vault)
    tmp = final.with_suffix(".tmp")
    frame.write_parquet(tmp)
    tmp.replace(final)


def exists(name: str, vault: bool = False) -> bool:
    return path(name, vault).exists()
