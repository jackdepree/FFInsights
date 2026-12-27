# ruff: noqa: E501
"""war version 6's opponent step on small synthetic unit-games."""

import numpy as np
import polars as pl
from polars.testing import assert_frame_equal

from pcf.experts.war import opponent as OPP

c = pl.col


def toy(seasons=range(2018, 2023), games=40) -> pl.DataFrame:
    rng = np.random.default_rng(0)
    rows = []
    for s in seasons:
        for g in range(games):
            own = {(t, side): rng.normal(0, 0.1) for t in ("A", "B") for side in "od"}
            qb = {t: rng.normal(0, 1) for t in ("A", "B")}
            for (t, side), m in own.items():
                other = "B" if t == "A" else "A"
                y = m + 0.5 * own[(other, "d" if side == "o" else "o")] + (0.05 * qb[other] if side == "d" else 0)
                rows.append((f"{s}_{g}", t, side, s, g % 17 + 1, y + rng.normal(0, 0.02), qb[t] if side == "o" else 0.0, m))
    x = pl.DataFrame(rows, schema=["game_id", "team", "side", "season", "week", "uvg", "qb", "mean"], orient="row")
    return x.with_columns(q10=c("mean") - 0.1, q50=c("mean"), q90=c("mean") + 0.1)


def test_the_opponent_is_the_other_teams_other_unit():
    x = OPP.attach(toy(games=2))
    g = {(r["team"], r["side"]): r for r in x.filter(c("game_id") == "2019_0").iter_rows(named=True)}
    assert g[("A", "o")]["opp"] == g[("B", "d")]["own"]
    assert g[("A", "d")]["opp"] == g[("B", "o")]["own"]
    assert g[("A", "d")]["opp_qb"] == g[("B", "o")]["qb"]
    assert g[("A", "o")]["opp_qb"] is None


def test_the_step_starts_one_season_in_and_the_quarterback_two():
    fc = toy()
    x = OPP.add(fc)
    first = x.filter(c("season") == 2018)
    assert_frame_equal(first.select("mean", "q10", "q50", "q90"), fc.filter(c("season") == 2018).select("mean", "q10", "q50", "q90"))
    assert x["own"].to_list() == fc["mean"].to_list()
    # 2019 fits without the quarterback: scrambling him changes 2020 on only
    other = OPP.add(fc.with_columns(qb=c("qb").reverse()))
    moved = (x["mean"] - other["mean"]).abs()
    assert moved.filter(x["season"] < OPP.FIRST_QB).max() == 0
    assert moved.filter((x["season"] >= OPP.FIRST_QB) & (x["side"] == "d")).max() > 0
    assert moved.filter(x["side"] == "o").max() == 0
    assert OPP.add(fc, sides=("o", "d")).filter(c("side") == "o")["mean"].to_list() != fc.filter(c("side") == "o")["mean"].to_list()
    assert OPP.gain(x.filter(c("season") >= 2020))[1] > 0


def test_an_offense_keeps_its_own_forecast_and_ranges():
    fc = toy()
    x = OPP.add(fc)
    keep = ["mean", "q10", "q50", "q90"]
    assert_frame_equal(x.filter(c("side") == "o").select(keep), fc.filter(c("side") == "o").select(keep))
    assert x.filter((c("side") == "d") & (c("season") >= OPP.FIRST_OPPONENT))["mean"].to_list() != fc.filter((c("side") == "d") & (c("season") >= OPP.FIRST_OPPONENT))["mean"].to_list()


def test_no_later_result_reaches_a_season():
    fc = toy()
    late = fc.with_columns(uvg=pl.when(c("season") >= 2021).then(c("uvg") + 5).otherwise(c("uvg")))
    a, b = OPP.add(fc), OPP.add(late)
    keep = a["season"] <= 2021
    assert_frame_equal(a.filter(keep).select("mean", "q10", "q90"), b.filter(keep).select("mean", "q10", "q90"))


def test_a_week_with_a_missing_opponent_forecast_keeps_the_units_own():
    fc = toy()
    gone = (c("game_id") == "2021_3") & (c("team") == "B")
    x = OPP.add(fc.filter(~gone))
    a = x.filter(c("game_id") == "2021_3")
    assert a.height == 2 and a["opp"].null_count() == 2
    for k in ("mean", "q10", "q50", "q90"):
        assert a[k].to_list() == a[{"mean": "own"}.get(k, f"own_{k}")].to_list()
    assert x["mean"].null_count() == 0


def test_the_shuffled_null_adds_nothing():
    x = OPP.add(toy(), shuffle=1)
    assert OPP.gain(x.filter(c("season") >= 2020))[0] < 0.02
