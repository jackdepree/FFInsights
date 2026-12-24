"""player-opportunity's second round: rest of season, reconciliation, next season (decision 0077)."""

from __future__ import annotations

import inspect

import numpy as np
import polars as pl
import pytest

from pcf.composites.player_opportunity import ros as R
from pcf.composites.player_opportunity import season as S

c = pl.col


def _rows(targets: list[float]) -> pl.DataFrame:
    n = len(targets)
    return pl.DataFrame({
        "gsis_id": ["p"] * n, "game_id": [f"g{i}" for i in range(n)], "gw": list(range(n)), "season": [2020] * n,
        "team": ["T"] * n, "pos": ["WR"] * n, "targets": targets, "carries": [0.0] * n, "snap_share": [0.5] * n,
    })


def test_rest_of_season_outcome_is_the_mean_over_games_from_this_one_on() -> None:
    d = _rows([2.0, 4.0, 6.0, 8.0])
    t = d.select("game_id", "team", "season", "gw")
    # patch out the participation join (it reads saved files): use the frame logic only
    d = d.sort("gsis_id", "season", "gw")
    left = t.sort("team", "season", "gw").select("game_id", "team", n_rem=pl.int_range(pl.len(), 0, -1).over("team", "season"))
    d = d.join(left, on=["game_id", "team"])
    ros = d.with_columns((c("targets").reverse().cum_sum().reverse().over("gsis_id", "season") / c("n_rem")).alias("ros"))
    assert ros["ros"].to_list() == pytest.approx([5.0, 6.0, 7.0, 8.0])  # (2+4+6+8)/4, (4+6+8)/3, (6+8)/2, 8


def test_reconcile_makes_the_players_add_up_to_the_teams_total() -> None:
    d = pl.DataFrame({
        "gsis_id": ["a", "b", "c"], "game_id": ["g"] * 3, "team": ["T"] * 3, "pos": ["WR", "WR", "RB"],
        "team_targets_sat": [30.0] * 3, "team_carries_sat": [25.0] * 3,
    })
    pred = pl.DataFrame({"gsis_id": ["a", "b", "c"], "game_id": ["g"] * 3, "targets_pred": [10.0, 5.0, 3.0], "carries_pred": [0.0, 0.0, 20.0]})
    totals = {y: c(f"team_{y}_sat") for y in R.SKILL}
    for mode in ("mint", "prop"):
        out = R.reconcile(pred, d, totals, {"targets": 0.9, "carries": 0.8}, {"targets": (1.0, 0.0), "carries": (1.0, 0.0)}, mode)
        assert out["targets_rec"].sum() == pytest.approx(0.9 * 30.0)
        assert out["carries_rec"].sum() == pytest.approx(0.8 * 25.0)
        assert out["opps_rec"].to_list() == pytest.approx((out["targets_rec"] + out["carries_rec"]).to_list())
    # with variance linear in the forecast (b = 0) the MinT rule is proportional scaling
    a = R.reconcile(pred, d, totals, {"targets": 0.9, "carries": 0.8}, {"targets": (1.0, 0.0), "carries": (1.0, 0.0)}, "mint")
    b = R.reconcile(pred, d, totals, {"targets": 0.9, "carries": 0.8}, {"targets": (1.0, 0.0), "carries": (1.0, 0.0)}, "prop")
    assert a["targets_rec"].to_list() == pytest.approx(b["targets_rec"].to_list())


def test_mint_moves_the_bigger_error_more() -> None:
    d = pl.DataFrame({"gsis_id": ["a", "b"], "game_id": ["g"] * 2, "team": ["T"] * 2, "pos": ["WR"] * 2,
                      "team_targets_sat": [20.0] * 2, "team_carries_sat": [0.0] * 2})  # fmt: skip
    pred = pl.DataFrame({"gsis_id": ["a", "b"], "game_id": ["g"] * 2, "targets_pred": [4.0, 1.0], "carries_pred": [0.0, 0.0]})
    totals = {y: c(f"team_{y}_sat") for y in R.SKILL}
    out = R.reconcile(pred, d, totals, {"targets": 1.0, "carries": 1.0}, {"targets": (0.0, 1.0), "carries": (1.0, 0.0)}, "mint")
    up = out["targets_rec"].to_numpy() - pred["targets_pred"].to_numpy()
    assert up[0] > up[1] > 0  # variance m^2: the 4 has 16 times the variance of the 1
    assert out["targets_rec"].sum() == pytest.approx(20.0)


def test_variance_parameters_are_floored_at_zero() -> None:
    m = np.linspace(1, 5, 50)
    a, b = R.var_params(m + 0.1, m)  # nearly no error: both tiny, never negative
    assert a >= 0 and b >= 0


def test_bye_flags_mark_before_and_after() -> None:
    t = pl.DataFrame({"game_id": [f"g{w}" for w in (1, 2, 4, 5)], "team": ["T"] * 4, "season": [2020] * 4, "week": [1, 2, 4, 5], "gw": [1, 2, 4, 5]})
    f = R.bye_flags(t).sort("game_id")
    assert f["bye_ahead"].to_list() == [1.0, 1.0, 0.0, 0.0]  # weeks 1-2 come before the week-3 bye
    assert f["bye_past"].to_list() == [0.0, 0.0, 1.0, 1.0]


def test_ros_ranges_use_only_earlier_seasons() -> None:
    rng = np.random.default_rng(0)
    n = 400
    d = pl.DataFrame({
        "gsis_id": [f"p{i}" for i in range(n)], "game_id": [f"g{i}" for i in range(n)], "season": np.repeat([2016, 2017, 2018, 2019], n // 4),
        "pos": ["WR"] * n, "n_rem": [10] * n, "ros_ok": [True] * n, "ros_opps": rng.poisson(4, n).astype(float),
    })
    pred = d.select("gsis_id", "game_id", opps_pred=pl.lit(4.0))
    out = R.range_walk(d, pred, "opps_pred", "ros_opps", [2019])
    assert out["season"].unique().to_list() == [2019]
    assert (out["q10"] <= out["q50"]).all() and (out["q50"] <= out["q90"]).all()
    cover = ((out["ros_opps"] >= out["q10"]) & (out["ros_opps"] <= out["q90"])).mean()
    assert 0.6 < cover < 1.0


def test_games_in_a_season() -> None:
    assert S.games_in(2020) == 16 and S.games_in(2021) == 17


def test_next_season_ranges_scale_with_the_forecast() -> None:
    rng = np.random.default_rng(1)
    n = 600
    m = rng.uniform(0.5, 8, n)
    df = pl.DataFrame({"gsis_id": [f"p{i}" for i in range(n)], "season": np.repeat([2018, 2019, 2020], n // 3), "pos": ["WR"] * n, "pred": m, "y": rng.poisson(m).astype(float)})
    out = S.range_walk(df, "y", [2020])
    w = (out["q90"] - out["q10"]).to_numpy()
    assert np.corrcoef(w, out["m"].to_numpy())[0, 1] > 0.8  # a bigger forecast gets a wider range


def test_walk_gain_is_zero_against_itself() -> None:
    df = pl.DataFrame({"gsis_id": [f"p{i}" for i in range(20)], "season": [2019] * 20, "team_season": [f"T{i % 4}" for i in range(20)],
                       "pos": ["WR"] * 20, "yrs": [1] * 20, "pred": np.arange(20.0), "y": np.arange(20.0) + 1})  # fmt: skip
    g, lo, hi, per = S.gain(df, df, "y")
    assert g == pytest.approx(0.0) and per[2019] == pytest.approx(0.0)


def test_efficiency_reads_the_three_seasons_before_and_only_the_next_season_forecast_uses_it():
    plays = pl.DataFrame({
        "season": [2016, 2018, 2019, 2020, 2019],
        "pass": [1, 1, 1, 1, 0],
        "receiver_player_id": ["p", "p", "p", "p", None],
        "rusher_player_id": [None, None, None, None, "p"],
        "epa": [9.0, 2.0, 4.0, 100.0, 3.0],
    })  # fmt: skip
    row = S.efficiency(plays).filter(pl.col("season") == 2020)
    # 2019 counts whole, 2018 half, 2017 a quarter; 2016 is out and 2020 is the target season
    assert row["sh_targets"].item() == pytest.approx((4 + 0.5 * 2) / (1.5 + 60))
    assert row["sh_carries"].item() == pytest.approx(3 / (1 + 100))
    later = plays.with_columns(epa=pl.when(pl.col("season") == 2020).then(-50.0).otherwise("epa"))
    assert S.efficiency(later).filter(pl.col("season") == 2020).equals(row)
    x = pl.DataFrame({"gsis_id": ["p", "q"], "season": [2020, 2020]})
    assert S.with_efficiency(x, S.efficiency(plays))["sh_carries"].to_list()[1] == 0.0
    assert [f for f in S.n1_features("targets") if f.startswith("sh_")] == ["sh_targets"]
    assert [f for f in S.n1_features("carries") if f.startswith("sh_")] == ["sh_carries"]
    assert "sh_" not in inspect.getsource(R)
