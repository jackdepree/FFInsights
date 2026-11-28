"""pullback: a label that only marks high levels falls under the pull-back; a label with its own
effect stays beyond it; the walk-forward leftovers use earlier seasons only."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from pcf.validation import pullback as P

c = pl.col


def _players(own: float, seed: int = 0) -> pl.DataFrame:
    """Players with a true level; y = level + own × label + noise; the label marks the top fifth
    of last season's y (so it carries the level) or is random when own > 0 is tested."""
    rng = np.random.default_rng(seed)
    rows = []
    level = rng.normal(0, 1, 400)
    for s in range(2010, 2018):
        prev = level + rng.normal(0, 0.7, 400)
        lab = (prev > np.quantile(prev, 0.8)).astype(float) if own == 0 else (rng.random(400) < 0.2) * 1.0
        y = level + own * lab + rng.normal(0, 0.7, 400)
        for i in range(400):
            rows.append({"gsis_id": f"p{i}", "season": s, "prev": prev[i], "lab": lab[i], "y": y[i]})
    return pl.DataFrame(rows)


def test_a_label_that_marks_high_levels_falls_under_the_pull_back():
    r = P.pullback_null(_players(0.0), "y", "lab", ["prev"], draws=200)
    assert r.raw[1] > 0  # the labelled players' y is higher...
    assert not (r.beyond[1] > 0)  # ...but not beyond what their level forecasts
    assert "pull-back" in r.verdict


def test_a_label_with_its_own_effect_is_beyond_it():
    r = P.pullback_null(_players(0.8, seed=1), "y", "lab", ["prev"], draws=200)
    assert r.beyond[0] == pytest.approx(0.8, abs=0.15) and r.beyond[1] > 0


def test_leftovers_fit_on_earlier_seasons_only():
    d = _players(0.0, seed=2)
    a = P.leftovers(d, "y", ["prev"], min_train=300)
    b = P.leftovers(d.with_columns(y=pl.when(c("season") == 2017).then(99.0).otherwise(c("y"))),
                    "y", ["prev"], min_train=300)  # fmt: skip
    keep = c("season") < 2017
    assert a.filter(keep)["_expect"].to_list() == pytest.approx(b.filter(keep)["_expect"].to_list())
    assert a["season"].min() == 2011
