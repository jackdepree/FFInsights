"""game-simulator on the real data: nothing known after a cutoff moves what it reads before it,
and its records reproduce the real scores."""

from datetime import UTC, datetime

import polars as pl
import pytest

from pcf.composites.game_simulator import records as R
from pcf.data.gateway import Gateway, TableSource
from pcf.validation.leakage import future_world

pytestmark = pytest.mark.local_data
c = pl.col
SEASON = 2018


def world() -> Gateway:
    return Gateway(TableSource(seasons=list(range(1999, SEASON + 1))))


@pytest.mark.parametrize("mode", ["delete", "scramble"])
def test_the_future_moves_neither_the_plays_nor_elo(mode):
    cutoff = datetime(SEASON, 10, 15, tzinfo=UTC)
    before = R.games_table(world(), [SEASON]).filter(
        c("kickoff") < datetime(SEASON, 10, 8, tzinfo=UTC)
    )
    ids = before["game_id"]
    later = future_world(world(), cutoff, mode)

    def plays(g: Gateway) -> pl.DataFrame:
        return R.records_season(g, SEASON).filter(c("game_id").is_in(ids.implode()))

    def gaps(g: Gateway) -> pl.DataFrame:
        return (
            R.elo_gaps(g, [2014, SEASON]).filter(c("game_id").is_in(ids.implode())).sort("game_id")
        )

    assert plays(world()).equals(plays(later))
    assert gaps(world()).equals(gaps(later))


def test_records_add_up_to_the_real_scores():
    r = R.records_season(world(), SEASON)
    home = pl.when(c("off") == 0).then(c("pts_off")).otherwise(c("pts_def")).cast(pl.Int32)
    away = pl.when(c("off") == 0).then(c("pts_def")).otherwise(c("pts_off")).cast(pl.Int32)
    got = r.group_by("game_id").agg(h=home.sum(), a=away.sum())
    j = got.join(R.games_table(world(), [SEASON]), on="game_id")
    assert j.height > 250
    assert j.filter((c("h") != c("home_score")) | (c("a") != c("away_score"))).height == 0
