# ruff: noqa: E501
"""VOE's building blocks on tiny synthetic frames: point-in-time, planted signal and its honest twin."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from pcf.experts.voe import coverage, data, line, outcome, rct
from pcf.experts.voe import values as V

c = pl.col


def test_vault_stays_closed():
    with pytest.raises(AssertionError):
        data.build(seasons=(2024, 2025))


def test_value_is_shrunk_and_pooled_with_decay():
    t = pl.DataFrame(
        {"gsis_id": ["a", "a"], "season": [2020, 2021], "x": [10.0, 20.0], "n": [100.0, 100.0]}
    )
    v = V.value(t, 100.0).sort("season")
    assert v["v"].to_list() == [10 / 200, 20 / 200]
    pv = V.value(t, 100.0, pooled=True).filter(c("season") == 2021)
    assert pv["v"][0] == pytest.approx(
        (20 + 0.5 * 10) / (100 + 50 + 100)
    )  # 2021 at weight 1, 2020 at 0.5
    assert V.value(t, 100.0, pooled=True).filter(c("season") == 2022)["v"][0] == pytest.approx(
        (0.5 * 20 + 0.25 * 10) / (50 + 25 + 100)
    )


def _team_world(effect: float, seed: int = 0, n_seasons: int = 8, n_teams: int = 32):
    """Teams whose next-season rate follows a player value (effect) beside last season's rate."""
    rng = np.random.default_rng(seed)
    rows = []
    for team in range(n_teams):
        talent = rng.normal(0, 1)
        for s in range(2016, 2016 + n_seasons):
            rows.append((f"T{team}", s, "offense", talent, rng.normal(0, 1)))
    d = pl.DataFrame(rows, schema=["team", "season", "side", "talent", "noise"], orient="row")
    d = d.with_columns(
        rate=effect * c("talent") + c("noise"),
        roster=c("talent") + 0.3 * pl.Series(rng.normal(0, 1, d.height)),
    )
    tr = d.select("team", "season", "side", "rate", n=pl.lit(100))
    sums = d.select("team", "season", "side", v=c("roster"))
    return tr, sums


def test_roster_change_test_finds_planted_signal_and_not_its_twin():
    tr, sums = _team_world(effect=1.0)
    # roster sums are for the season the rate is measured in (value from the season before: here the same talent)
    s = sums.rename({"v": "x"})
    real = rct.gain(tr, s, "offense", ["x"], seasons=range(2020, 2024))
    assert real.gain > 0.1 and real.lo > 0
    tr0, sums0 = _team_world(effect=0.0)
    twin = rct.gain(tr0, sums0.rename({"v": "x"}), "offense", ["x"], seasons=range(2020, 2024))
    assert twin.lo < 0.05 and not twin.clear() or twin.gain < 0.05  # no signal: no clear gain


def test_shuffled_values_keep_counts_and_groups():
    v = {
        "j": pl.DataFrame(
            {"gsis_id": list("abcd"), "season": [2020] * 4, "v": [1.0, 2.0, 3.0, 4.0]}
        )
    }
    info = pl.DataFrame(
        {"gsis_id": list("abcd"), "season": [2020] * 4, "group": ["DL", "DL", "DB", "DB"]}
    )
    out = rct.shuffled(v, info, 1)["j"]
    assert sorted(out["v"].to_list()) == [1.0, 2.0, 3.0, 4.0]
    for g in ("DL", "DB"):
        assert sorted(out.filter(c("group") == g)["v"].to_list()) == sorted(
            {"DL": [1.0, 2.0], "DB": [3.0, 4.0]}[g]
        )


def test_line_credit_weights_sum_to_one_per_play():
    spots = line.SPOTS
    plays = []
    for i, (gap, loc) in enumerate(
        [("tackle", "left"), ("guard", "right"), (None, "middle"), (None, None)]
    ):
        for sp in spots:
            plays.append((f"g{i}", i, "p", 2020, "T", sp, 0.0, 1.0, gap, loc))
    lm = pl.DataFrame(
        plays,
        schema=[
            "game_id",
            "play_id",
            "gsis_id",
            "season",
            "team",
            "spot",
            "pass",
            "sresid",
            "run_gap",
            "run_location",
        ],
        orient="row",
    )
    lm = lm.with_columns(gsis_id=c("spot"), prim=line.primary(c("run_gap"), c("run_location")))
    for scheme in line.SCHEMES:
        t = line.credited(lm, scheme)
        assert t["n"].sum() == pytest.approx(4.0)  # four plays, one unit of credit each
    p80 = line.credited(lm, "p80").filter(c("gsis_id") == "LT")["n"][0]
    assert p80 == pytest.approx(
        0.8 + 0.05 + 0.05 + 0.2
    )  # off left tackle, then three plays where he is not the primary
    assert lm.filter(c("run_gap") == "tackle")["prim"][0] == "LT"
    assert lm.filter(c("run_location") == "middle")["prim"][0] == "C"


def test_usual_share_is_last_seasons_only():
    p = pl.DataFrame(
        {
            "pass": [1.0] * 4,
            "receiver_player_id": ["r1", "r1", "r2", "r1"],
            "posteam": ["A"] * 4,
            "season": [2019, 2019, 2019, 2020],
        }
    )
    u = coverage.usual_share(p)
    assert sorted(u.filter(c("gsis") == "r1")["season"].to_list()) == [
        2020,
        2021,
    ]  # 2019's share applies from 2020, 2020's from 2021
    assert u.filter((c("gsis") == "r1") & (c("season") == 2020))["u"][0] == pytest.approx(2 / 3)


def test_situation_model_never_sees_the_future():
    rng = np.random.default_rng(0)
    n = 4000
    base = pl.DataFrame(
        {
            "season": rng.integers(2010, 2020, n),
            **{k: rng.normal(size=n) for k in data.SIT},
            "epa": rng.normal(size=n),
        }
    )
    a = outcome.situation(base, "epa", first=2016)
    later = base.with_columns(
        epa=pl.when(c("season") >= 2017).then(c("epa") + 5.0).otherwise(c("epa"))
    )  # a planted shift in 2017
    b = outcome.situation(later, "epa", first=2016)
    x = a.filter(c("season") == 2016)["x_epa"].to_numpy()
    y = b.filter(c("season") == 2016)["x_epa"].to_numpy()
    assert np.allclose(x, y)  # 2016's expectation can't move when only 2017's outcomes change
    assert not np.allclose(
        a.filter(c("season") == 2018)["x_epa"], b.filter(c("season") == 2018)["x_epa"]
    )  # and 2018 does see it


def _n9_frames(effect: float):
    from pcf.experts.voe import n9

    rng = np.random.default_rng(1)
    games = [f"g{i}" for i in range(40)]
    rows, on = [], []
    for gi, g in enumerate(games):
        for k in range(30):
            star = rng.random() < 0.4
            rows.append(
                (
                    g,
                    k,
                    2020,
                    "T",
                    "offense",
                    0,
                    gi % 4,
                    0,
                    float(effect * star + rng.normal(0, 1)),
                    0.0,
                )
            )
            if star:
                on.append((g, k, "offense", "star", "T", 2020))
            if rng.random() < 0.4:
                on.append((g, k, "offense", "dud", "T", 2020))
    x = pl.DataFrame(
        rows,
        schema=["game_id", "play_id", "season", "team", "side", "cell", "fold", "dummy", "y", "f"],
        orient="row",
    ).drop("dummy")
    o = pl.DataFrame(
        on, schema=["game_id", "play_id", "side", "gsis_id", "team", "season"], orient="row"
    )
    rot = pl.DataFrame(
        {
            "team": ["T", "T"],
            "season": [2020, 2020],
            "side": ["offense"] * 2,
            "gsis_id": ["star", "dud"],
        }
    )
    return n9, x, o, rot


def test_n9_dml_finds_a_planted_effect_and_not_a_null():
    n9, x, o, rot = _n9_frames(1.0)
    t = n9.dml(x, o, rot, "y", cross=True, cells=True).with_columns(e=c("x") / c("n"))
    e = dict(zip(t["gsis_id"], t["e"], strict=True))
    assert e["star"] == pytest.approx(1.0, abs=0.25)
    assert abs(e["dud"]) < 0.25
    n9, x, o, rot = _n9_frames(0.0)
    t = n9.dml(x, o, rot, "y", cross=True, cells=True).with_columns(e=c("x") / c("n"))
    assert t["e"].abs().max() < 0.25


def test_run_defense_counts_run_plays_only():
    """F1129: a sack is named a tackle for loss too, and run defense's chances are run snaps."""
    ids = {k: [None, None] for k in {*data.RUSH_IDS, *data.COVER_IDS, *data.RUND_IDS}}
    ids["tackle_for_loss_1_player_id"] = ["runner_stopper", "sacker"]
    ids["sack_player_id"] = [None, "sacker"]
    p = pl.DataFrame(
        {"season": [2020, 2020], "play_type": ["run", "pass"], "pass": [0.0, 1.0],
         "passer_player_id": [None, "q"], "rusher_player_id": ["r", None],
         "receiver_player_id": [None, None], "sresid": [0.0, 0.0], **ids},
        schema_overrides={k: pl.String for k in [*ids, "receiver_player_id"]},
    )  # fmt: skip
    players = ["runner_stopper", "sacker"]
    on = pl.DataFrame(
        {"gsis_id": players * 2, "season": [2020] * 4, "side": ["defense"] * 4,
         "play_type": ["run", "run", "pass", "pass"]}
    )  # fmt: skip
    info = pl.DataFrame({"gsis_id": players, "season": [2020, 2020], "group": ["DL", "DL"]})

    def over(**kw):
        t = V.job_tables(p, on, info, near=False, by_group=True, **kw)["run_d"]
        return dict(zip(t["gsis_id"], t["x"], strict=True))

    assert over() == {"runner_stopper": 0.5, "sacker": -0.5}  # one run stop, one run snap each
    assert over(run_d_all_plays=True) == {
        "runner_stopper": 0.0,
        "sacker": 0.0,
    }  # as first published


def test_a_teams_snaps_are_counted_by_game_and_play():
    """Play numbers repeat across games (F1134): two games of two plays are four snaps, not two."""
    on = pl.DataFrame(
        [(g, k, "T", 2020, "offense", "p", "WR") for g in ("g1", "g2") for k in (1, 2)],
        schema=["game_id", "play_id", "team", "season", "side", "gsis_id", "group"],
        orient="row",
    )
    vals = pl.DataFrame({"gsis_id": ["p"], "season": [2019], "v": [1.0]})
    got = rct.roster_sum(on, vals).row(0, named=True)
    assert got["roster"] == pytest.approx(1.0)  # on every snap: a share of one, not two
