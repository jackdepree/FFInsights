"""draft-slot: the usage frames, contract vacancy, the walk's point-in-time, the rungs and ranges."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.data.gateway import FrameSource, Gateway
from pcf.experts.draft_slot import data as D
from pcf.experts.draft_slot import model as M
from pcf.experts.draft_slot import walk as W

c = pl.col


def _ps(rows):
    """(gsis_id, season, team, rpos, offensive-share sum)."""
    return pl.DataFrame(
        rows, schema=["gsis_id", "season", "team", "rpos", "off"], orient="row"
    ).with_columns(deff=pl.lit(0.0), st=pl.lit(0.0), teams=pl.concat_list("team"), opps=0.0)


def _contracts(rows):
    return pl.DataFrame(rows, schema=["gsis_id", "season", "team", "years"], orient="row")


def test_gone_means_an_expired_deal_and_no_new_one_with_the_team():
    last = _ps([(p, 2020, "KC", "WR", 8.0) for p in "abcd"])
    deals = _contracts([
        ("a", 2017, "KC", 4),  # ran out after 2020: gone
        ("b", 2017, "KC", 4), ("b", 2021, "KC", 2),  # re-signed: stays
        ("c", 2019, "KC", 3),  # still runs
        ("d", 2017, "KC", 4), ("d", 2021, "NE/NYJ", 2),  # signed elsewhere: gone
    ])  # fmt: skip
    out = D.gone(deals, last).sort("gsis_id")
    assert out["gone"].to_list() == [True, False, False, True]


def test_vacancy_rises_when_the_starter_leaves_and_ignores_the_future():
    ps = _ps([("a", 2020, "KC", "QB", 16.0), ("b", 2020, "NE", "QB", 16.0),
              ("a", 2021, "KC", "QB", 16.0)])  # fmt: skip
    deals = _contracts([("a", 2017, "KC", 4), ("b", 2019, "NE", 5)])
    vac = D.room_vacancy(ps, deals, 2021).sort("team")
    assert vac["vac"].to_list() == [1.0, 0.0]
    later = D.room_vacancy(ps.filter(c("season") <= 2020), deals, 2021).sort("team")
    assert later["vac"].to_list() == [1.0, 0.0]


def test_a_player_with_no_snaps_counts_zero_and_relative_usage_is_capped():
    drafted = pl.DataFrame({"cls": [2020, 2020], "pick": [1, 2], "gsis_id": ["a", "z"],
                            "group": ["QB", "QB"]})  # fmt: skip
    ps = _ps([("a", 2020, "KC", "QB", 16.0)])
    out = D.career_rows(drafted, ps, {"QB": 0.5}, last=2021).filter(c("k") == 1)
    assert out["u"].to_list() == [1.0, 0.0]
    assert out["rel"].to_list() == [1.5, 0.0]


def _rows(seed: int = 0, classes=range(2013, 2021)) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for cls in classes:
        for pick in range(1, 200):
            group = D.GROUPS[pick % 9]
            rel = np.clip(1.2 - 0.22 * np.log(pick) + rng.normal(0, 0.1), 0, 1.5)
            rows.append((cls, pick, (pick - 1) // 32 + 1, group, 1, cls, float(rel), f"{cls}_{pick}"))
    names = ["cls", "pick", "round", "group", "k", "season", "rel", "gsis_id"]
    return pl.DataFrame(rows, schema=names, orient="row")


def test_the_rungs_recover_a_log_pick_curve_and_beat_the_position_mean():
    r = _rows()
    train, test = r.filter(c("cls") < 2020), r.filter(c("cls") == 2020)
    y = test["rel"].to_numpy()
    err = {n: ((y - f(train, test)) ** 2).mean() for n, f in M.RUNGS.items()}
    assert err["1-linear"] < 0.3 * err["0-baseline"]
    assert err["2-structured"] < 1.2 * err["1-linear"]
    assert err["3-trees"] < err["0-baseline"]


def test_ranges_hold_about_eight_in_ten_and_the_spike_mean_is_consistent():
    r = _rows()
    train, test = r.filter(c("cls") < 2020), r.filter(c("cls") == 2020)
    past = W.inner_oos(train, M.linear_rung)
    pred = test.with_columns(pred=pl.Series(M.linear_rung(train, test)))
    out = W.ranges(pred, past)
    inside = ((out["rel"] >= out["q10"]) & (out["rel"] <= out["q90"])).mean()
    assert 0.7 < inside < 0.9
    assert np.allclose(out["pred"], out["p_nonzero"] * out["if_nonzero_mean"])


def test_gain_is_the_share_of_error_removed():
    g, lo, hi = W.gain(np.full(50, 2.0), np.full(50, 1.0), np.arange(50), 1)
    assert g == lo == hi == 0.5


def _world(extra_future: bool):
    """A toy gateway: one team's picks and snaps, 2013-2016; with `extra_future`, a changed 2016."""
    def at(y):
        return datetime(y, 5, 1, tzinfo=UTC)

    picks, snaps, deals = [], [], []
    for season in range(2013, 2017):
        for pick in range(1, 101):
            pid = f"{season}_{pick}"
            picks.append((season, pick, (pick - 1) // 32 + 1, "KC", pid,
                          ["QB", "RB", "WR", "TE"][pick % 4], at(season)))  # fmt: skip
        for cls in range(2013, season + 1):
            for pick in range(1, 101):
                share = max(0.0, 0.9 - pick / 150)
                if extra_future and season == 2016:
                    share = 1.0
                snaps.append((f"{cls}_{pick}", f"{season}_01_A_B", season, "KC", "WR", share,
                              datetime(season, 10, 1, tzinfo=UTC)))  # fmt: skip
    names = ["season", "pick", "round", "team", "gsis_id", "position", "known_at"]
    pick_part = pl.DataFrame(picks, schema=names, orient="row")
    snap = pl.DataFrame(snaps, schema=["gsis_id", "game_id", "season", "team", "position",
                                       "offense_pct", "known_at"], orient="row")  # fmt: skip
    roster = snap.select("gsis_id", "game_id", "season", "known_at", "team", "position")
    stats = roster.select("gsis_id", "game_id", "season", "known_at",
                          targets=pl.lit(1), carries=pl.lit(1))  # fmt: skip
    snap = snap.select("gsis_id", "game_id", "season", "known_at", "offense_pct",
                       defense_pct=pl.lit(None, pl.Float64), st_pct=pl.lit(None, pl.Float64))  # fmt: skip
    deals_part = pl.DataFrame(
        schema={"contract_id": pl.Int32, "season": pl.Int32, "known_at": pl.Datetime("us", "UTC"),
                "gsis_id": pl.String, "team": pl.String, "years": pl.Int32}
    )  # fmt: skip
    ints = [c("season").cast(pl.Int32)]
    return D.Frames(Gateway(FrameSource({
        ("draft_pick", "pick"): pick_part.with_columns(*ints, c("pick").cast(pl.Int32)),
        ("contract", "signed"): deals_part,
        ("player_game", "roster"): roster.with_columns(*ints),
        ("player_game", "snaps"): snap.with_columns(*ints),
        ("player_game", "stats"): stats.with_columns(*ints),
    })))  # fmt: skip


def test_a_class_is_trained_only_on_what_its_draft_could_know():
    """Changing the class's own season (and later) leaves its training rows identical."""
    a, b = W.Step(_world(False), 2016), W.Step(_world(True), 2016)
    assert a.train.equals(b.train)
    assert a.bench == b.bench
    assert a.train["season"].max() == 2015
    assert a.test.filter(c("k") == 1)["rel"].to_list() != b.test.filter(c("k") == 1)["rel"].to_list()
