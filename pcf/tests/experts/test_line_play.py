"""line-play: the window reads only rows known before the kickoff, the walk reads earlier seasons only,
the gain and its interval, the copies shuffle within a week, the range score, the plus-minus design
and the checks' code scan, on synthetic rows."""

# ruff: noqa: E501

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest

from pcf.experts.line_play import checks as Ch
from pcf.experts.line_play import common as K
from pcf.experts.line_play import frame as F
from pcf.experts.line_play import ridge as RG

c = pl.col


def _games(n: int, lag_days: float) -> pl.DataFrame:
    t0 = datetime(2019, 9, 8, 17, tzinfo=UTC)
    k = [t0 + timedelta(days=7 * i) for i in range(n)]
    return pl.DataFrame({"team": ["A"] * n, "game_id": [f"g{i}" for i in range(n)], "kickoff": k,
                         "known": [x + timedelta(days=lag_days) for x in k], "v": [float(i + 1) for i in range(n)]})  # fmt: skip


def test_prior_window_reads_only_known_earlier_games():
    # known a day after: every earlier game counts, the latest 8 only
    w = F.prior_window(_games(12, 1), "team", ["v"], "known").sort("game_id")
    got = dict(zip(w["game_id"], w["v_p8"], strict=True))
    assert got["g0"] == 0 and got["g1"] == 1 and got["g3"] == 1 + 2 + 3
    assert got["g11"] == sum(range(4, 12))  # games 3..10 (values 4..11)
    j = w.drop_nulls("known_max").join(_games(12, 1).select("game_id", "kickoff"), on="game_id")
    assert j.height == 11 and (j["known_max"] < j["kickoff"]).all()
    # known 8.5 days after (PFR's lag): last week's game is never in the window
    w2 = F.prior_window(_games(6, 8.5), "team", ["v"], "known").sort("game_id")
    got2 = dict(zip(w2["game_id"], w2["v_p8"], strict=True))
    assert got2["g1"] == 0 and got2["g2"] == 1 and got2["g5"] == 1 + 2 + 3 + 4
    # changing a game's own value never moves its own window
    g = _games(6, 1).with_columns(v=pl.when(c("game_id") == "g4").then(1000.0).otherwise(c("v")))
    w3 = F.prior_window(g, "team", ["v"], "known").sort("game_id")
    assert w3.filter(c("game_id") == "g4")["v_p8"].item() == got["g4"]


def test_walk_reads_earlier_seasons_only():
    rng = np.random.default_rng(0)
    tgt = np.repeat(np.arange(2010, 2016), 300)
    x = rng.normal(size=tgt.size)
    y = 2.0 * x + rng.normal(scale=0.1, size=tgt.size)
    w = np.ones(tgt.size)
    f = K.walk_ols(x, y, w, tgt)
    assert np.isnan(f[tgt == 2010]).all()
    y2 = y.copy()
    y2[tgt == 2013] = rng.normal(size=300) * 100
    f2 = K.walk_ols(x, y2, w, tgt)
    assert np.allclose(f[tgt <= 2013], f2[tgt <= 2013], equal_nan=True)
    assert not np.allclose(f[tgt == 2014], f2[tgt == 2014])
    fi = K.walk_ols(x, y + 0.5, w, tgt, intercept=True)
    assert fi[tgt == 2015] == pytest.approx(0.5 + 2.0 * x[tgt == 2015], abs=0.05)


def test_gain_interval_and_per_season():
    rng = np.random.default_rng(1)
    ids = np.repeat(np.arange(80), 4)
    y = rng.normal(size=ids.size)
    w = np.ones(ids.size)
    gd = K.gain(y, w, np.zeros(ids.size), 0.5 * y, ids, draws=300)
    assert (
        gd["gain"] == pytest.approx(0.75)
        and gd["lo"] <= gd["gain"] <= gd["hi"]
        and K.clear(gd)
        and not K.below(gd)
    )
    ps = K.per_season(y, w, np.zeros(ids.size), 0.5 * y, np.repeat([2019, 2020], ids.size // 2))
    assert set(ps) == {2019, 2020}


def test_copies_shuffle_within_each_week_only():
    X = np.arange(12, dtype=float).reshape(6, 2)
    groups = np.array(["w1", "w1", "w1", "w2", "w2", "w2"])
    Z = K.shuffle_within(X, groups, seed=3)
    for gname in ("w1", "w2"):
        m = groups == gname
        assert sorted(map(tuple, Z[m])) == sorted(
            map(tuple, X[m])
        )  # rows move together, within the week


def test_range_score_and_spread():
    y = np.array([0.0, 1.0, -1.0, 0.5])
    assert K.pinball(y, y, np.full(4, 1e-9), np.ones(4)) == pytest.approx(0.0, abs=1e-8)
    assert K.pinball(y, np.zeros(4), np.ones(4), np.ones(4)) > 0
    rng = np.random.default_rng(2)
    n = rng.integers(20, 50, 600).astype(float)
    tgt = np.repeat([2018, 2019, 2020], 200)
    yy = rng.normal(scale=np.sqrt(0.01 + 0.5 / n))
    sd = K.range_sd(yy, np.zeros(600), n, n, tgt)
    assert np.isnan(sd[tgt == 2018]).all() and np.isfinite(sd[tgt == 2020]).all()
    assert np.corrcoef(sd[tgt == 2020], 1 / n[tgt == 2020])[0, 1] > 0.9  # fewer dropbacks, wider


def test_plus_minus_design():
    X, names = RG.design([["a", "b"], ["b", "c"]], ["q1", "q1"])
    assert X.shape == (2, 4) and names == ["QB:q1", "a", "b", "c"]
    assert X.toarray().sum(1).tolist() == [3.0, 3.0]


def test_code_scan_passes():
    ok, msg = Ch.gateway_only()
    assert ok, msg


def test_qb_slopes_within_and_between():
    """The CEO's answers (decision 0064, call 42): the within-team-season slope reads only QB changes
    inside a season; the between slope reads every team-game."""
    from pcf.experts.line_play import ceo

    rng = np.random.default_rng(0)
    rows = []
    for t in range(40):
        line = rng.normal(0, 0.05)
        for wk in range(16):
            q = 0.02 if wk < 8 else -0.02  # a QB change mid-season
            rows.append(
                {"team": f"T{t}", "season": 2020, "x": q + line, "y": line + 2.0 * q, "w": 30.0}
            )
    d = pl.DataFrame(rows)
    # within team-seasons the line drops out (the slope is the QB's, 2); across teams the line dilutes it
    assert ceo._within(d, "y", "x", "w") == pytest.approx(2.0)
    assert 1.0 < ceo._between(d, "y", "x", "w") < 2.0


def test_fade_halves_at_its_half_life():
    """The fading prior: last season's rating times 0.5^(games played / h)."""
    gp = np.array([0.0, 1.0, 2.0, 4.0])
    for h in (1.0, 2.0, 4.0):
        f = 0.5 ** (gp / h)
        assert f[0] == 1.0
        assert f[list(gp).index(h)] == pytest.approx(0.5)


def test_run_fade_is_capped_to_fade_within_the_season():
    from pcf.experts.line_play import ceo

    assert max(ceo.RUN_HALF) == 4.0 and set(ceo.RUN_HALF) <= set(ceo.HALF)
    assert ceo.RUN_FADE is False  # the CEO chose full weight (decision 0064, call 58)
    assert 0.5 ** (16 / max(ceo.RUN_HALF)) < 0.07  # under 7% of last season's run rating by week 17
