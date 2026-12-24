"""player-opportunity's QB rushing row (I961, N27)."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import qb

c = pl.col
SEASONS = (2015, 2016, 2017, 2018)


def _games(seed: int = 0) -> pl.DataFrame:
    """Ten QBs, 16 weeks a season, each with his own carries a game."""
    rng = np.random.default_rng(seed)
    out = []
    for q in range(10):
        for s in SEASONS:
            for w in range(1, 17):
                car = int(rng.poisson(1 + q))
                out.append((f"q{q}", f"{s}_{w:02d}_{q}", s, w, car, car * 5))
    names = ["gsis_id", "game_id", "season", "week", "carries", "rushing_yards"]
    return pl.DataFrame(out, schema=names, orient="row")


def test_a_played_game_needs_a_pass_a_sack_or_a_carry():
    stats = pl.DataFrame(
        {"gsis_id": ["a", "b"], "game_id": ["g", "g"], "season": [2015] * 2, "week": [1] * 2,
         "attempts": [None, 0], "sacks_suffered": [None, 0], "carries": [2, None],
         "rushing_yards": [9, None]}
    )  # fmt: skip
    assert qb.qb_games(stats)["gsis_id"].to_list() == ["a"]


def test_the_row_beats_nothing_it_has_not_seen_and_follows_the_quarterback():
    games = _games()
    rows = games.select("gsis_id", "game_id", "season", "week").with_columns(part_play=1.0)
    out = qb.rushing_row(rows, games, [2017, 2018])
    early = rows["season"].to_numpy() < 2017
    assert out["carries"].is_null().to_numpy().tolist() == early.tolist()
    assert out["raw"].null_count() == 0
    by = out.with_columns(q=c("gsis_id")).group_by("q").agg(c("carries").mean())
    got = dict(by.iter_rows())
    assert got["q9"] > got["q0"] + 6


def test_a_row_does_not_read_its_own_game_or_later_ones():
    games = _games()
    rows = games.select("gsis_id", "game_id", "season", "week").with_columns(part_play=1.0)
    cut = (c("season") == 2018) & (c("week") >= 8)
    later = games.with_columns(carries=pl.when(cut).then(c("carries") + 30).otherwise("carries"))
    a = qb.rushing_row(rows, games, [2017, 2018])
    b = qb.rushing_row(rows, later, [2017, 2018])
    before = (rows["season"] < 2018) | (rows["week"] <= 8)
    for name in ("carries", "obvious", "raw"):
        assert np.allclose(a.filter(before)[name].fill_null(0), b.filter(before)[name].fill_null(0))
    assert not np.allclose(a["raw"], b["raw"])
