"""Shared setup for the older-seasons scripts (projects/older-seasons/PLAN.md, METHOD.md).

Calls the shipped `participation-live` code without changing it. Never reads 2025 or 2026: every
table read goes through a `TableSource` limited to one season. Filled plays are written to the
worktree's gitignored `pcf/data/older-seasons/`; the main data folder is only read.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PCF = Path(__file__).resolve().parents[3]
DATA = os.environ.setdefault("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")
for _v in ("POLARS_MAX_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "4")  # another session shares the machine
sys.path.insert(0, str(PCF / "src"))

import polars as pl  # noqa: E402

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource  # noqa: E402
from pcf.experts.participation_live import grid, reconstruct  # noqa: E402

c = pl.col
OUT = PCF / "data" / os.environ.get("OLDER_OUT", "older-seasons")  # a second run goes elsewhere
HERE = Path(__file__).resolve().parent
OLD = (2013, 2014, 2015)  # snap counts, no answer key
PRACTICE = (2016, 2017, 2018)  # answer key hidden from the fill
TRAIN = (2019, 2020, 2021, 2022, 2023, 2024)
ALLOWED = (*OLD, *PRACTICE, *TRAIN)
SEED = 2026


def views(season: int):
    """(inputs view, gateway) reading only `season`."""
    assert season in ALLOWED, season
    gw = Gateway(TableSource(seasons=[season]))
    return gw.view(END_OF_TIME, "in_season", reconstruct.INPUTS), gw


def raw(season: int) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """(play-by-play, player_game, coaches) for a season, as the shipped grid reads them."""
    view, _ = views(season)
    pbp = view.table("play", seasons=[season])
    pg = view.table("player_game", seasons=[season]).select(
        "gsis_id", "game_id", "team", "position", "offense_snaps", "defense_snaps"
    )
    coaches = reconstruct._coaches(view, [season])
    return pbp, pg, coaches


def truth(season: int) -> pl.DataFrame:
    assert season >= 2016
    _, gw = views(season)
    key = gw.view(END_OF_TIME, "retrospective", reconstruct.ANSWER_KEY)
    return reconstruct.season_truth(key, season)


def plain_grid(season: int) -> pl.DataFrame:
    pbp, pg, _ = raw(season)
    return grid.grid(pbp, pg)
