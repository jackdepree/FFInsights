"""The range function on made-up histories: earlier weeks only, and each piece does what it
says."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from pcf.composites.outcome_distributions import allin, ranges, tail, ties

c = pl.col
SEASONS = [2021]
STEP = 202110


def history(seed: int = 0) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(predictions, frame): 2 seasons of 16 weeks, 24 receivers and 8 passers a week; misses
    grow with the projection."""
    rng = np.random.default_rng(seed)
    pred, frame = [], []
    for season in (2020, 2021):
        for week in range(1, 17):
            for i in range(32):
                pos = "QB" if i < 8 else "WR"
                mean = 4.0 + (i % 12)
                pid, game, team = f"p{i:02d}", f"{season}_{week:02d}_{i % 4}", f"T{i % 8}"
                y = max(0.0, mean + rng.normal(0, 1 + mean / 3))
                pred.append((pid, game, mean))
                frame.append(
                    (
                        pid,
                        game,
                        pos,
                        season,
                        season * 100 + week,
                        y,
                        team,
                        f"T{(i + 4) % 8}",
                        float(i),
                        0.9,
                    )
                )
    return (
        pl.DataFrame(pred, schema=["gsis_id", "game_id", "mean"], orient="row"),
        pl.DataFrame(
            frame,
            schema=[
                "gsis_id",
                "game_id",
                "position",
                "season",
                "week_id",
                "y",
                "team",
                "opponent",
                "volume",
                "p_play",
            ],
            orient="row",
        ),
    )


def upto(d: pl.DataFrame) -> pl.DataFrame:
    return d.filter(c("week_id") <= STEP).sort("week_id", "gsis_id", "game_id")


def changed_later(frame: pl.DataFrame) -> pl.DataFrame:
    return frame.with_columns(y=pl.when(c("week_id") >= STEP).then(c("y") * 3 + 7).otherwise("y"))


@pytest.mark.parametrize(
    "method",
    [
        ranges.tier_ranges,
        ranges.smooth_ranges,
        lambda p, s: ranges.split_ranges(ranges.tier_ranges(p, s), ranges.smooth_ranges(p, s)),
        lambda p, s: allin.all_in(p, s),
        tail.tail_ranges,
    ],
    ids=["tiers", "smooth", "split", "all_in", "tail"],
)
def test_a_range_never_reads_its_own_week_or_later(method):
    pred, frame = history()
    cols = ("q10", "q50", "q90", "q95", "q99")
    before = method(ranges.prepared(pred, frame, extra=("p_play",)), SEASONS)
    after = method(ranges.prepared(pred, changed_later(frame), extra=("p_play",)), SEASONS)
    for name in (n for n in cols if n in before.columns):
        np.testing.assert_allclose(upto(before)[name], upto(after)[name])
    assert upto(before).height > 100


def test_split_takes_tiers_at_the_top_and_the_line_below():
    pred, frame = history()
    p = ranges.prepared(pred, frame)
    t, s = ranges.tier_ranges(p, SEASONS), ranges.smooth_ranges(p, SEASONS)
    got = (
        ranges.split_ranges(t, s)
        .join(t.select(*ranges.KEYS, t="q90"), on=ranges.KEYS)
        .join(s.select(*ranges.KEYS, s="q90"), on=ranges.KEYS)
    )
    # 8 passers and 24 receivers a week are all in the top 30
    assert got.filter((c("tier") <= ranges.TOP) & (c("q90") != c("t"))).height == 0
    assert got.filter((c("tier") > ranges.TOP) & (c("q90") != c("s"))).height == 0


def test_a_certain_no_show_has_a_range_of_zero():
    pred, frame = history()
    frame = frame.with_columns(p_play=pl.when(c("gsis_id") == "p09").then(0.0).otherwise("p_play"))
    got = allin.raw_ranges(ranges.prepared(pred, frame, extra=("p_play",)), SEASONS)
    out = got.filter((c("gsis_id") == "p09") & (c("season") == 2021))
    assert out.height > 0
    assert out.select(c("q10", "q50", "q90").abs().max()).row(0) == (0.0, 0.0, 0.0)


def test_mixture_quantile_matches_a_large_draw():
    rng = np.random.default_rng(1)
    misses = np.sort(rng.normal(0, 4, 4000))
    cum = np.arange(1, len(misses) + 1, dtype=float)
    draws = np.where(rng.random(200_000) < 0.7, 10 + rng.choice(misses, 200_000), 0.0)
    for tau in (0.1, 0.5, 0.9):
        got = allin.mixture_quantile(misses, cum, 10.0, 0.7, tau)
        assert got == pytest.approx(np.quantile(draws, tau), abs=0.2)


def test_fitted_tail_recovers_a_known_one():
    e = np.random.default_rng(2).exponential(5.0, 20_000)
    got = tail.gpd_tail(e, np.ones(len(e)), [0.95, 0.99])
    np.testing.assert_allclose(got, -5.0 * np.log([0.05, 0.01]), rtol=0.05)


def test_tied_totals_are_wider_than_independent_ones():
    pred, frame = history()
    f = frame.join(pred, on=ranges.KEYS)
    z, grids = ties.marginals(f)
    unit = {
        "combo": "pair",
        "game_id": "g",
        "team": "T0",
        "week_id": STEP,
        "season": 2021,
        "members": [("QB1", 0), ("WR1", 0)],
        "mean": [10.0, 10.0],
        "group": [z["group"].first()] * 2,
        "y": 20.0,
    }
    free = ties.draw_sums([unit], grids, None)
    tied = ties.draw_sums([unit], grids, {(STEP, "same", "QB1", "WR1"): 0.8})
    assert tied["q90"][0] - tied["q10"][0] > free["q90"][0] - free["q10"][0]
