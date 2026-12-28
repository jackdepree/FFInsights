"""Shared by team-capital's run scripts: the gateway (worktree tables where main lacks them), the
aging share frame and the saved panels (interim/team-capital-v1 in this checkout's data/)."""

from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from pcf.data.gateway import Gateway, TableSource
from pcf.data.tables.store import read_part
from pcf.experts.aging import data as AD
from pcf.experts.aging import frame as AF
from pcf.experts.team_capital import panel as P

PCF = Path(__file__).resolve().parents[2]
OUT = PCF / "data" / "interim" / "team-capital-v1"
NEW_TABLES = ("contract", "cap_year", "transaction")
END = datetime(2025, 8, 1, tzinfo=UTC)  # before the vault season's first game
A_YEARS = range(2015, 2025)
B_YEARS = range(2018, 2025)


class Layered(TableSource):
    """The new money tables from this checkout's data/ if built there; the rest from config."""

    def part(self, name: str, part: str) -> pl.DataFrame:
        key = (name, part)
        if key not in self._cache:
            local = PCF / "data" / "tables"
            root = local if name in NEW_TABLES and (local / name).exists() else None
            self._cache[key] = read_part(name, part, self.seasons, root).collect()
        return self._cache[key]


def gateway() -> Gateway:
    return Gateway(Layered())


def shares() -> pl.DataFrame:
    """Aging's snap-share rows (seasons to 2024 only)."""
    return AF.base_rows(AD.seasons(), "snap")


def cached(name: str, build) -> pl.DataFrame:
    path = OUT / f"{name}.parquet"
    if not path.exists():
        OUT.mkdir(parents=True, exist_ok=True)
        build().write_parquet(path)
    return pl.read_parquet(path)


def a_panel() -> pl.DataFrame:
    return cached("a", lambda: P.a_rows(shares(), gateway(), A_YEARS))


def birth() -> pl.DataFrame:
    return AD.seasons().group_by("gsis_id").agg(
        birth=pl.col("birth").drop_nulls().first(), entry=pl.col("entry").min()
    )


def b_panel() -> pl.DataFrame:
    return cached("b", lambda: P.b_rows(shares(), birth(), gateway(), B_YEARS, END))


def team_shares() -> pl.DataFrame:
    """Snap share by player, season and team (aging's games: his snaps over his team's)."""
    return (
        AD.games()
        .filter(pl.col("s_den") > 0)
        .group_by("gsis_id", "season", "team")
        .agg(u=pl.col("s_num").sum() / pl.col("s_den").sum())
    )


def gate_panel() -> pl.DataFrame:
    return cached(
        "gate", lambda: P.gate_rows(shares(), team_shares(), birth(), gateway(), range(2018, 2025))
    )
