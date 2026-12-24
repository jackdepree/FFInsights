"""player-opportunity's next-game ranges: backs' usage thirds and the rookie lift (N27)."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import ranges as N

c = pl.col


def _rows(n: int = 1200, seed: int = 0) -> pl.DataFrame:
    """Backs and receivers over three seasons: backs' carries spread more at high forecasts, and
    early-pick rookies get 3 more than forecast."""
    rng = np.random.default_rng(seed)
    pos = rng.choice(["RB", "WR"], n)
    pred = rng.uniform(1, 18, n)
    rookie = rng.random(n) < 0.25
    pick = np.where(rng.random(n) < 0.5, 5, 250)
    bonus = np.where(rookie & (pick == 5), 3.0, 0.0)
    phi = np.where(pred > 12, 40.0, 2.0)
    y = rng.negative_binomial(phi, phi / (phi + pred + bonus))
    return pl.DataFrame(
        {
            "season": rng.choice([2017, 2018, 2019], n),
            "pos": pos,
            "played": True,
            "years_exp": np.where(rookie, 0, 3),
            "draft_number": np.where(pick == 5, 5.0, None).tolist(),
            "p_use": 1.0,
            "carries": y,
            "carries_pred": pred,
        },
        strict=False,
    )


def test_capital_runs_from_the_first_pick_to_undrafted():
    x = pl.DataFrame({"pick": [1.0, 300.0, None]}).select(N.capital(c("pick")))
    assert x.to_series().to_list() == [1.0, 0.0, 0.0]


def test_only_backs_take_a_dispersion_per_usage_third():
    d = _rows()
    train, test = d.filter(c("season") < 2019), d.filter(c("season") == 2019)
    out = N.forecast("carries", train, test)
    per = dict(out.group_by("pos").agg(c("phi").n_unique()).iter_rows())
    assert per == {"RB": 3, "WR": 1}
    off = N.forecast("carries", train, test, tiers=False, lift=False)
    assert off.group_by("pos").agg(c("phi").n_unique())["phi"].to_list() == [1, 1]
    assert np.allclose(off["mean"], off["carries_pred"])


def test_the_rookie_lift_is_off_unless_asked_for():
    d = _rows()
    train, test = d.filter(c("season") < 2019), d.filter(c("season") == 2019)
    out = N.forecast("carries", train, test)
    assert np.allclose(out["mean"], out["carries_pred"])


def test_rookies_with_draft_capital_are_lifted_and_nobody_else_moves():
    d = _rows(4000)
    train, test = d.filter(c("season") < 2019), d.filter(c("season") == 2019)
    out = N.forecast("carries", train, test, lift=True)
    moved = out.with_columns(by=c("mean") - c("carries_pred"))
    assert moved.filter(c("years_exp") != 0)["by"].abs().max() < 1e-12
    early = moved.filter((c("years_exp") == 0) & (c("draft_number") == 5))["by"].mean()
    late = moved.filter((c("years_exp") == 0) & c("draft_number").is_null())["by"].mean()
    assert early > 2 and abs(late) < 1
    assert np.allclose(out["mean_if"], out["carries_pred"])  # the if-plays forecast is as before


def test_the_ranges_read_no_outcome_of_the_rows_they_forecast():
    d = _rows()
    train, test = d.filter(c("season") < 2019), d.filter(c("season") == 2019)
    a = N.forecast("carries", train, test)
    b = N.forecast("carries", train, test.with_columns(carries=c("carries") + 50))
    for name in ("mean", "q10", "q50", "q90"):
        assert np.allclose(a[name], b[name])


def test_dispersions_by_position_can_come_from_their_own_rows():
    d = _rows()
    train, test = d.filter(c("season") < 2019), d.filter(c("season") == 2019)
    other = _rows(seed=1).filter(c("season") < 2019)
    a = N.forecast("carries", train, test, lift=False)
    b = N.forecast("carries", train, test, lift=False, by_position=other)
    changed = (
        a.with_columns(other=b["phi"]).group_by("pos").agg((c("phi") - c("other")).abs().max())
    )
    got = dict(changed.iter_rows())
    assert got["RB"] == 0 and got["WR"] > 0
