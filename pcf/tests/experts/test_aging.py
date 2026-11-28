"""aging: the pull of the share, the design's columns, the weighted ridge, the climb's keep rule,
the spike ranges, the life table's count quantiles and the resampled gain, on synthetic rows."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from pcf.experts.aging import common as K
from pcf.experts.aging import frame as F
from pcf.experts.aging import history as H
from pcf.experts.aging import ladder as L

c = pl.col


def test_pulled_shrinks_by_k_and_lags_by_season():
    rows = pl.DataFrame({
        "gsis_id": ["a", "a", "a"], "season": [2010, 2011, 2012], "pos": ["WR"] * 3,
        "n": [100.0, 100.0, 300.0], "u": [0.30, 0.20, 0.25], "mu": [0.10, 0.10, 0.15],
    })  # fmt: skip
    r = F.pulled(rows, {"WR": 100.0}).sort("season")
    assert r["x"].to_list() == pytest.approx([0.10, 0.05, 0.075])
    assert r["l1"].to_list()[1:] == pytest.approx([0.10, 0.05])
    assert r["l1"][0] is None and r["l2"].to_list()[2] == pytest.approx(0.10)


def test_design_widths_and_stage_columns():
    n = 7
    d = {k: np.linspace(0.1, 1, n) for k in ("x", "yrs", "cm_pass", "cm_rush", "pre_pbp", "star")}
    d |= {"l1": np.r_[np.nan, np.ones(n - 1)], "l2": np.full(n, np.nan), "age": np.full(n, 30.0)}
    full = ("plain", "years", "age", "mileage", "stars")
    X = F.design_np(d, full)
    assert X.shape == (n, 5 + 2 + 3 + 3 + 3)
    assert X[0, 3] == 1.0 and X[1, 3] == 0.0  # the missing-lag flag
    assert F.stage_columns(full) == [5, 6, 7, 8, 9]
    assert F.stage_columns(("plain", "age")) == [5, 6, 7]
    assert F.agez(np.array([50.0, np.nan]))[0].tolist() == pytest.approx([11 / 5, 0.0])


def test_wls_recovers_a_line_and_leaves_the_intercept_unpenalised():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(500, 2))
    y = 3.0 + X @ np.array([1.0, -2.0])
    b = F.wls(X, y, np.ones(500), ridge=0.0)
    assert b == pytest.approx([3.0, 1.0, -2.0], abs=1e-8)
    b2 = F.wls(X, y, np.ones(500), ridge=1e6)
    assert b2[0] == pytest.approx(y.mean(), abs=1e-2) and np.abs(b2[1:]).max() < 1e-3


def test_cluster_gain_resamples_players():
    rng = np.random.default_rng(1)
    ids = np.repeat(np.arange(100), 3)
    old = rng.uniform(1, 2, 300)
    g, lo, hi = K.cluster_gain(old, old * 0.9, ids, draws=200)
    assert g == pytest.approx(0.10) and lo == pytest.approx(0.10) and hi == pytest.approx(0.10)
    noisy = old * rng.uniform(0.8, 1.2, 300)
    g, lo, hi = K.cluster_gain(old, noisy, ids, draws=200)
    assert lo <= g <= hi and K.clear((g, lo, hi)) == (lo > 0)


def _walked(T: list[int], extra: float) -> pl.DataFrame:
    """A walk's output: `f:plain` a noisy forecast, `f:plain+years` closer by `extra`."""
    rng = np.random.default_rng(2)
    rows = []
    for t in T:
        for i in range(400):
            y = rng.normal()
            rows.append({"gsis_id": f"p{i}", "season": t - 1, "T": t, "pos": "WR", "y": y, "w": 1.0,
                         "gone": False, "f:plain": y + rng.normal(0, 1),
                         "f:plain+years": y + rng.normal(0, 1 - extra),
                         "f:plain+age": y + rng.normal(0, 1),
                         "f:plain+years+age": y + rng.normal(0, 1 - extra)})  # fmt: skip
    return pl.DataFrame(rows)


def test_climb_keeps_a_clear_add_on_and_drops_a_tie(monkeypatch):
    monkeypatch.setattr(L, "addons_for", lambda kind, pos: ("years", "age"))
    f = _walked(list(K.TEST), extra=0.3)
    champ, steps = L.climb(f, "touch", "WR")
    assert champ == ("plain", "years")
    assert [(a, kept) for a, _, _, kept in steps] == [("years", True), ("age", False)]


def test_ranges_spike_mean_is_the_product_and_quantiles_are_ordered():
    rng = np.random.default_rng(3)
    rows = []
    for t in range(2010, 2014):
        for i in range(300):
            gone = bool(rng.random() < 0.2)
            rows.append({"gsis_id": f"p{i}", "T": t, "mu": 0.1, "f:x": rng.normal(0, 0.05),
                         "p:x": 0.8, "gone": gone,
                         "yraw": 0.0 if gone else float(np.clip(0.1 + rng.normal(0, 0.06), 0, 1))})  # fmt: skip
    r = L.ranges(pl.DataFrame(rows), "f:x", "p:x")
    assert set(r["T"].unique().to_list()) == {2011, 2012, 2013}
    assert (r["mean"] - r["p_nonzero"] * r["if_nonzero_mean"]).abs().max() < 1e-12
    assert ((r["q10"] <= r["q50"]) & (r["q50"] <= r["q90"])).all()
    assert (r["q10"] == 0).all()  # a 20% chance of leaving puts the 10th percentile at zero
    cov = L.range_scores(r.with_columns(w=pl.lit(1.0)))["coverage"]
    assert 0.65 < cov < 0.92


def test_count_quantiles_from_survival_chances():
    lp = np.array([[0.0] * 20, [1.0] * 3 + [0.0] * 17, [0.95, 0.5, 0.2] + [0.0] * 17])
    q = H._count_q(lp)
    assert q[0].tolist() == [0, 0, 0]
    assert q[1].tolist() == [3, 3, 3]
    assert q[2].tolist() == [1, 1, 3]  # P(N=0)=.05, P(N<=1)=.5, P(N<=2)=.8, P(N<=3)=1
