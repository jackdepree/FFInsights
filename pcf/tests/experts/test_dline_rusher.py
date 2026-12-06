"""The carrier's rating reads only carries known before the kickoff, and a run net of the carrier
takes his habit out of the front's residual; synthetic rows."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl

from pcf.experts.dline_play import rusher as R

c = pl.col
T0 = datetime(2019, 9, 8, 17, tzinfo=UTC)


def _week(i: int) -> datetime:
    return T0 + timedelta(days=7 * i)


def test_rating_reads_only_earlier_known_carries_and_shrinks():
    carries = pl.DataFrame(
        {
            "rusher_id": ["a", "a", "a", "b"],
            "resid": [1.0, 1.0, 99.0, -1.0],
            "known_at": [_week(0), _week(0), _week(2), _week(0)],
        }
    )
    who = pl.DataFrame(
        {
            "rusher_id": ["a", "a", "a", "b", "z"],
            "kickoff": [_week(0), _week(1), _week(2)] + [_week(1)] * 2,
        }
    )
    out = R.as_of_rating(carries, who, k=2.0).sort("rusher_id", "kickoff")
    # nothing before week 0; week 2's own carry (known at its kickoff) is not read; unseen is 0
    assert np.allclose(out["rus"].to_numpy(), [0.0, 0.5, 0.5, -1 / 3, 0.0])
    assert out["rus_n"].to_list() == [0, 2, 2, 1, 0]


def test_net_residual_takes_the_carrier_out():
    rows, games = [], []
    for season in (2018, 2019):
        for wk in range(6):
            k = datetime(season, 9, 1, tzinfo=UTC) + timedelta(days=7 * wk)
            gid = f"{season}_{wk}"
            games.append({"game_id": gid, "team": "A", "kickoff": k})
            for i in range(20):
                rows.append(
                    {
                        "game_id": gid,
                        "play_id": i,
                        "posteam": "A",
                        "season": season,
                        "down": 1,
                        "dist": 2,
                        # the carrier "hit" is stuffed on every run, "ok" never
                        "stuff": 1.0 if i < 10 else 0.0,
                        "rusher_id": "hit" if i < 10 else "ok",
                        "known_at": k + timedelta(hours=6),
                    }
                )
    net = R.net_team_games(pl.DataFrame(rows), pl.DataFrame(games), first=2018, k=1e-9)
    net = net.sort("game_id")
    assert net.filter(c("game_id").str.starts_with("2018"))["sn_res"].null_count() == 6  # burn-in
    # once each carrier is known, every run's net residual is 0
    assert np.allclose(net.filter(c("game_id").str.starts_with("2019"))["sn_res"].to_numpy(), 0.0)
