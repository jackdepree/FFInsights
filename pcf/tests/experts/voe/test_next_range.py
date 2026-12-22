"""Decision 0103: next season's ranges. Earlier seasons only, and the history's own columns untouched."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest
from polars.testing import assert_frame_equal

from pcf.experts.voe import next_range as NR

c = pl.col


def _world(sd: float = 0.1, seed: int = 0, players: int = 300, seasons=range(2016, 2025)):
    """Every job: points around 0, next season's rate = points + normal noise."""
    rng = np.random.default_rng(seed)
    hist, rates = [], []
    for job in [*NR.JOBS, "cover"]:
        for s in seasons:
            points = rng.normal(0, 0.05, players)
            ids = [f"p{i}" for i in range(players)]
            hist.append(pl.DataFrame({"gsis_id": ids, "season": [s] * players, "job": [job] * players,
                                      "chances": rng.uniform(10, 500, players), "points": points,
                                      "q10": points - 0.01, "q90": points + 0.01}))  # fmt: skip
            rates.append(pl.DataFrame({"gsis_id": ids, "season": [s] * players, "job": [job] * players,
                                       "rate": points + rng.normal(0, sd, players)}))  # fmt: skip
    cast = [c("season").cast(pl.Int32)]
    return pl.concat(hist).with_columns(cast), pl.concat(rates).with_columns(cast)


def test_existing_columns_are_untouched_and_adding_twice_is_the_same():
    h, r = _world()
    out = NR.add(h, r)
    assert out.columns == [*h.columns, "next_q10", "next_q90"]
    assert_frame_equal(out.select(h.columns), h, check_exact=True)
    assert_frame_equal(NR.add(out, r), out)


def test_ranges_hold_80_percent_of_a_known_spread_and_only_tested_jobs_get_them():
    h, r = _world()
    out = NR.add(h, r)
    cov = NR.coverage(out, r, "next_q10", "next_q90", range(2019, 2025))
    assert 0.78 < float(cov["inside"].mean()) < 0.82
    assert float(cov["width"].mean()) == pytest.approx(2 * 1.2816 * 0.1, rel=0.05)
    assert out.filter(c("job") == "cover")["next_q10"].null_count() == out.filter(c("job") == "cover").height
    assert out.filter(c("season") == 2016)["next_q10"].drop_nulls().len() == 0


def test_no_look_ahead():
    """Changing what happened after season s (rates of seasons s on) leaves season s's ranges alone."""
    h, r = _world()
    base = NR.add(h, r)
    moved = NR.add(h, r.with_columns(rate=pl.when(c("season") >= 2021).then(c("rate") + 5).otherwise(c("rate"))))
    early = c("season") <= 2021  # season 2021's ranges use value seasons up to 2020
    assert_frame_equal(base.filter(early), moved.filter(early))
    later = (c("season") == 2023) & (c("job") == "qb")
    assert (moved.filter(later)["next_q90"] - base.filter(later)["next_q90"]).min() > 1


def test_defense_rates_are_priced_in_points_saved():
    raw = {(False, False): {j: pl.DataFrame({"gsis_id": ["a"], "season": [2021], "x": [10.0], "n": [400.0]}) for j in NR.OFF},
           (False, True): {j: pl.DataFrame({"gsis_id": ["a"], "season": [2021], "x": [8.0], "n": [400.0]}) for j in NR.DEF}}  # fmt: skip
    ppu = {j: pl.DataFrame({"season": [2020], "pts": [-2.0]}) for j in NR.DEF}
    out = NR.next_rates(raw, ppu)
    assert set(out["season"]) == {2020}
    assert out.filter(c("job") == "rush")["rate"][0] == pytest.approx(2.0 * 8 / 400)
    assert out.filter(c("job") == "qb")["rate"][0] == pytest.approx(10 / 400)
