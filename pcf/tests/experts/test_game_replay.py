"""game-replay's engine and calibration on synthetic games (decision 0069)."""
# ruff: noqa: E501

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest

from pcf.experts.game_replay import engine as E
from pcf.experts.game_replay import ladder as L


def _toy(gain: int = 100, fumble: int = 0, n_games: int = 10):
    """Two teams playing each other n_games times; every snap gains `gain` yards."""
    t0 = datetime(2010, 9, 1, tzinfo=UTC)
    games = pl.DataFrame(
        {
            "game_id": [f"g{i}" for i in range(n_games)],
            "kickoff": [t0 + timedelta(days=7 * i) for i in range(n_games)],
            "home_team": ["A" if i % 2 == 0 else "B" for i in range(n_games)],
            "away_team": ["B" if i % 2 == 0 else "A" for i in range(n_games)],
            "season": [2010] * n_games,
            "week": list(range(1, n_games + 1)),
        }
    )
    rows, drives = [], []
    for i in range(n_games):
        for team, opp in (("A", "B"), ("B", "A")):
            for d in range(10):
                drives.append(
                    {
                        "game_id": f"g{i}",
                        "posteam": team,
                        "fixed_drive": d,
                        "start": 75,
                        "start_down": 1,
                        "start_togo": 10,
                        "sim": True,
                    }
                )
                for p in range(3):
                    rows.append(
                        {
                            "game_id": f"g{i}",
                            "play_id": 1000 * d + p,
                            "season": 2010,
                            "posteam": team,
                            "defteam": opp,
                            "down": 1 + p,
                            "togo": 10,
                            "y0": 75 if p == 0 else 15,
                            "y": gain,
                            "it": 0,
                            "fum": fumble,
                            "lost": fumble,
                            "fdp": 0,
                            "nosnap": 0,
                        }
                    )
    snaps = pl.DataFrame(rows).with_columns(
        pl.col("down").cast(pl.Int8),
        pl.col("togo", "y0", "y").cast(pl.Int16),
        pl.col("it", "fum", "lost", "fdp", "nosnap").cast(pl.Int8),
    )
    return games, snaps, pl.DataFrame(drives)


def _league(snaps, bf=E.bucket_full, nb=8, p_lost=0.0):
    pol = np.zeros((4, 10, 3))
    pol[..., 2] = 1.0  # always punt
    pk = E.pack(snaps)
    b = bf(snaps["down"].to_numpy(), snaps["togo"].to_numpy(), snaps["y0"].to_numpy())
    return E.League(pol, (0.0, 0.0), p_lost, [pk[b == j] for j in range(nb)])


@pytest.mark.parametrize("kind", ["situation", "plain"])
def test_every_drive_scores_when_every_snap_goes_the_distance(kind):
    bf, nb = E.BUCKETS[kind]
    games, snaps, drives = _toy()
    pools = E.Pools(snaps, drives, games, bf, nb)
    k = pools.side_keys(games.filter(pl.col("game_id") == "g9"))
    out = E.replay(
        pools,
        _league(snaps, bf, nb),
        k["oi"],
        k["oq"],
        k["di"],
        k["dq"],
        50,
        np.random.default_rng(0),
        bf,
    )
    assert out.shape == (2, 50)
    assert np.all(out == 70.0)  # 10 drives a game in the window, each a touchdown


def test_lost_fumbles_end_every_drive():
    games, snaps, drives = _toy(gain=3, fumble=1)
    pools = E.Pools(snaps, drives, games)
    k = pools.side_keys(games.filter(pl.col("game_id") == "g9"))
    out = E.replay(
        pools,
        _league(snaps, p_lost=1.0),
        k["oi"],
        k["oq"],
        k["di"],
        k["dq"],
        20,
        np.random.default_rng(0),
    )
    assert np.all(out == 0.0)


def test_windows_hold_only_earlier_games():
    games, snaps, drives = _toy()
    pools = E.Pools(snaps, drives, games)
    k = pools.side_keys(games.filter(pl.col("game_id") == "g3"))
    oi, oq = int(k["oi"][0]), int(k["oq"][0])
    assert oq == 3
    n = int((pools.o_off[oi, :, oq] - pools.o_off[oi, :, max(oq - E.WINDOW, 0)]).sum())
    assert n == 3 * 30  # three earlier games, 30 snaps each
    first = pools.side_keys(games.filter(pl.col("game_id") == "g0"))
    assert (
        int((pools.o_off[int(first["oi"][0]), :, 0] - pools.o_off[int(first["oi"][0]), :, 0]).sum())
        == 0
    )


def test_pinball_and_calibration_walk_forward():
    rng = np.random.default_rng(0)
    season = np.repeat(np.arange(2007, 2013), 300)
    y = rng.normal(2.0, 10.0, season.size)
    centre = np.zeros(season.size)
    dev = np.tile(np.array([-6.4, 0.0, 6.4]), (season.size, 1))  # half the true width
    q, sh, k = L.calibrate(season, y, centre, dev)
    assert np.isnan(q[season == 2007]).all()  # no earlier season to fit on
    late = season >= 2009
    assert np.allclose(sh[late], 2.0, atol=1.0)
    assert np.all((k[late] > 1.6) & (k[late] < 2.4))  # the width doubles
    assert L.pinball(np.array([0.0]), np.array([[0.0, 0.0, 0.0]]))[0] == 0.0
    assert L.pinball(np.array([10.0]), np.array([[0.0, 0.0, 0.0]]))[0] == pytest.approx(
        (1 + 5 + 9) / 3
    )


def test_shuffled_copy_keeps_each_week_s_teams():
    games, snaps, drives = _toy(n_games=4)
    games = pl.concat(
        [
            games,
            games.with_columns(
                pl.col("game_id") + "x",
                pl.col("home_team").replace({"A": "C", "B": "D"}),
                pl.col("away_team").replace({"A": "C", "B": "D"}),
            ),
        ]
    )
    snaps = pl.concat(
        [
            snaps,
            snaps.with_columns(
                pl.col("game_id") + "x",
                pl.col("posteam").replace({"A": "C", "B": "D"}),
                pl.col("defteam").replace({"A": "C", "B": "D"}),
            ),
        ]
    )
    drives = pl.concat(
        [
            drives,
            drives.with_columns(
                pl.col("game_id") + "x", pl.col("posteam").replace({"A": "C", "B": "D"})
            ),
        ]
    )
    pools = E.Pools(snaps, drives, games)
    k = pools.side_keys(games.filter(pl.col("week") == 3))
    p = L.permuted_keys(k, games.filter(pl.col("week") == 3), np.random.default_rng(3))
    assert sorted(p["oi"].to_list()) == sorted(k["oi"].to_list())
    assert sorted(p["oq"].to_list()) == sorted(k["oq"].to_list())
