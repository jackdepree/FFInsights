"""The no-noise interval that counts the fitting seed's luck (decision 0082)."""

import numpy as np
import polars as pl
import pytest

from pcf.validation.compare import compare, compare_seeds
from pcf.validation.nulls import no_noise

KEYS = ["id"]


def scored(loss: np.ndarray) -> pl.DataFrame:
    return pl.DataFrame(
        {"id": np.arange(len(loss)), "step": np.arange(len(loss)) % 40, "loss": loss}
    )


def runs(shifts, base):
    return [scored(base + s) for s in shifts]


@pytest.fixture
def base():
    return np.random.default_rng(0).uniform(1, 2, 400)


def test_identical_seeds_match_the_single_seed_comparison(base):
    a, b = scored(base - 0.01), scored(base)
    one = compare(a, b, KEYS)
    many = compare_seeds([a] * 3, [b] * 3, KEYS)
    assert many.diff == pytest.approx(one.diff)
    assert (many.lo, many.hi) == pytest.approx((one.lo, one.hi))
    assert (many.seeds, one.seeds, many.rows) == (3, 1, 400)


def test_a_seed_that_flips_the_result_widens_the_interval(base):
    """One seed says clearly worse; over seeds that disagree it is a tie."""
    without = [scored(base)] * 4
    with_ = runs([0.02, -0.02, 0.03, -0.01], base)
    assert no_noise(with_[0], without[0], KEYS)[0] == "adds noise"
    verdict, comp = no_noise(with_, without, KEYS)
    assert verdict == "neutral"
    assert comp.diff == pytest.approx(0.005)


def test_row_order_does_not_change_the_interval(base):
    a, b = scored(base + np.linspace(-0.1, 0.1, 400)), scored(base)
    assert compare(a, b, KEYS) == compare(a.reverse(), b, KEYS)


def test_seeds_must_score_the_same_rows(base):
    a, b = scored(base), scored(base)
    with pytest.raises(ValueError, match="same rows"):
        compare_seeds([a, a.head(300)], [b, b], KEYS)
    with pytest.raises(ValueError, match="at least 2"):
        compare_seeds([a], [b], KEYS)
