import numpy as np
import polars as pl

from pcf.validation import crossed as X

c = pl.col


def test_crossed_effects_takes_the_other_owner_out():
    # two receivers of different quality, each with two passers; passer "g" adds 1 a target
    rows = [
        {"r": r, "q": q, "t": 100.0, "e": 100 * (own + lift)}
        for r, own in (("a", 2.0), ("b", -2.0))
        for q, lift in (("g", 0.5), ("h", -0.5))
    ]
    f = X.crossed_effects(pl.DataFrame(rows), "r", "q", "t", "e", 1e-6, 1e-6)
    assert abs((f["g"] - f["h"]) - 1.0) < 1e-6


def _design(pair_sd: float, seed: int = 1) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    qb, coach = rng.normal(0, 1, 400), rng.normal(0, 0.5, 100)
    pair: dict = {}
    rows = []
    for q in range(400):
        k = int(rng.integers(100))
        for s in range(8):
            if rng.random() < 0.3:
                k = int(rng.integers(100))
            p = pair.setdefault((q, k), rng.normal(0, pair_sd) if pair_sd else 0.0)
            rows.append({"q": q, "k": k, "s": s, "v": qb[q] + coach[k] + p + rng.normal(0, 1)})
    return pl.DataFrame(rows)


def test_pair_variance_finds_a_planted_pair_part_and_nothing_without_one():
    planted = X.pair_variance(_design(0.8), "q", "k", "s", "v", draws=200)
    assert abs(planted["pair_var"] - 0.64) < 0.25 and planted["lo90"] > 0
    nothing = X.pair_variance(_design(0.0), "q", "k", "s", "v")
    assert abs(nothing["pair_var"]) < 0.2


def test_earlier_expected_reads_only_earlier_seasons():
    rows = pl.DataFrame(
        {"season": [1] * 40 + [2] * 40, "k": ["x"] * 80, "v": [1.0] * 40 + [9.0] * 40}
    )
    out = X.earlier_expected(rows, "v", [["k"]], [2])
    assert out["expected"].unique().to_list() == [1.0]


def test_real_share_is_near_zero_for_pure_luck_and_high_for_skill():
    rng = np.random.default_rng(0)
    n = np.full(2000, 100)
    assert abs(X.real_share(rng.binomial(n, 0.1), n)) < 0.1
    skill = rng.uniform(0.02, 0.3, 2000)
    assert X.real_share(rng.binomial(n, skill), n) > 0.7
