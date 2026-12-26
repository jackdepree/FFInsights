import numpy as np
import polars as pl
from scipy import sparse

from pcf.validation import attribution as A


def test_expected_uses_earlier_seasons_only():
    rows = pl.DataFrame(
        {
            "season": [2015, 2015, 2016, 2016, 2017],
            "cell": ["a", "b", "a", "a", "a"],
            "y": [1.0, 0.0, 0.0, 0.0, 100.0],
        }
    )
    got = A.expected_from_earlier(rows, "y", [["cell"]], [2016, 2017], pull=0.0)
    assert got.filter(pl.col("season") == 2016)["expected"].to_list() == [1.0, 1.0]
    assert got.filter(pl.col("season") == 2017)["expected"].to_list() == [1 / 3]


def test_expected_pulls_thin_and_unseen_cells_to_the_level_above():
    rows = pl.DataFrame({"season": [1, 1, 2], "cell": ["a", "a", "new"], "y": [1.0, 3.0, 0.0]})
    got = A.expected_from_earlier(rows, "y", [["cell"]], [2], pull=10.0)
    assert got["expected"].to_list() == [2.0]


def test_members_pools_the_rare():
    z = A.members([["a", "b"], ["a"], ["a", "c"]], rare=2)
    assert z.shape == (3, 2)  # a, and b with c as "rare"
    assert np.asarray(z.sum(1)).ravel().tolist() == [2, 1, 2]


def test_shares_recovers_a_planted_split():
    rg = np.random.default_rng(1)
    n = 6000
    who, team = rg.integers(0, 80, n), rg.integers(0, 60, n)
    y = rg.normal(0, 0.6, 80)[who] + rg.normal(0, 0.3, 60)[team] + rg.normal(0, 1, n)
    fit = A.Shares([A.one_hot(who), A.one_hot(team)], sparse.csr_matrix(np.ones((n, 1))), y)
    x = fit.best()
    share = fit.shares(x, [0, 1])[0]
    assert 0.65 < share[0] < 0.92
    drawn, kept = fit.draws(x, 300)
    assert 0.05 < kept < 0.8
    assert np.median(fit.shares(drawn, [0, 1])[:, 0]) > 0.6


def test_residualize_gives_the_within_group_slope():
    rg = np.random.default_rng(2)
    n = 4000
    a, b = rg.integers(0, 50, n), rg.integers(0, 30, n)
    x = rg.normal(0, 1, n) + 0.5 * a / 50 + b / 30
    y = 2.0 * x + rg.normal(0, 5, 50)[a] + rg.normal(0, 5, 30)[b] + rg.normal(0, 0.1, n)
    r = A.residualize(x, [a, b])
    assert abs(r @ y / (r @ r) - 2.0) < 0.01
