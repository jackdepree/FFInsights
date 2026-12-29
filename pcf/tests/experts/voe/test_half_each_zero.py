import polars as pl
from polars.testing import assert_frame_equal

from pcf.experts.voe import half_each_zero as Z

c = pl.col

INFO = pl.DataFrame(
    {"gsis_id": ["q", "w", "q"], "season": [2020, 2020, 2021], "group": ["QB", "WR", "QB"]}
)


def plays() -> pl.DataFrame:
    # 2020: a completion, a sack and a trick-play throw by a receiver; 2021: one completion
    return pl.DataFrame(
        {
            "season": [2020, 2020, 2020, 2021],
            "pass": [1, 1, 1, 1],
            "sack": [0, 1, 0, 0],
            "passer_player_id": ["q", "q", "w", "q"],
            "receiver_player_id": ["r", None, "r", "r"],
            "sresid": [1.0, -2.0, 4.0, 0.6],
        }
    )


def test_average_is_the_quarterbacks_own_and_one_a_season():
    a = Z.average(plays(), INFO)
    # 2020: (0.5 - 2.0) / 2 quarterback chances; the receiver's throw is left out
    assert a["m"].to_list() == [-0.75, 0.3]
    assert a["chances"].to_list() == [2, 1]


def test_it_comes_off_every_passer_chance_and_quarterbacks_sum_to_zero():
    t = Z.passer_table(plays(), INFO).sort("season", "gsis_id")
    q, w = t.filter(c("season") == 2020).iter_rows(named=True)
    assert q["x"] == 0.0 and q["n"] == 2
    assert w["x"] == 2.0 + 0.75  # the non-quarterback gets the same amount off


def test_a_later_season_does_not_move_an_earlier_one():
    p = plays()
    changed = p.with_columns(sresid=pl.when(c("season") == 2021).then(9.0).otherwise(c("sresid")))
    a, b = (Z.passer_table(x, INFO).filter(c("season") == 2020).sort("gsis_id") for x in (p, changed))
    assert_frame_equal(a, b)
