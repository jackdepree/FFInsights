# ruff: noqa: E501
"""war's readers, lineup weights and tests, on small synthetic rows."""

import numpy as np
import polars as pl
import pytest

from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import gate as T
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R
from pcf.experts.war import sizing, split

c = pl.col


def test_no_season_after_the_last_is_read():
    with pytest.raises(ValueError, match="vault"):
        D.frames([2025])


def test_a_touch_rate_is_the_mean_over_replacement_times_touches_a_play():
    plays = pl.DataFrame(
        {
            "season": [2020] * 120, "week": [1] * 120, "game_id": ["g"] * 120,
            "play_id": list(range(120)), "qb_dropback": [1] * 120,
            "epa": [0.3] * 60 + [0.1] * 60,
            "passer_player_id": ["a"] * 60 + ["b"] * 60,
            "rusher_player_id": [None] * 120, "receiver_player_id": [None] * 120,
        },
        schema_overrides={"rusher_player_id": pl.String, "receiver_player_id": pl.String},
    )  # fmt: skip
    m = pl.DataFrame(
        {
            "pid": ["a", "b"],
            "season": [2020, 2020],
            "side": ["o", "o"],
            "grp": ["QB", "QB"],
            "n": [120, 60],
        }
    )
    got = {p: r for p, _, _, r in R.touch(plays, m).iter_rows()}
    # replacement is the 25th percentile of 0.3 and 0.1 (the lower one)
    assert got["a"] == pytest.approx((0.3 - 0.1) * 60 / 120)
    assert got["b"] == pytest.approx(0.0)


def _played():
    """Two games a season for one team: x plays all snaps in 2020, half in 2021's game 1."""
    rows = []
    for season, games in ((2020, ["a1", "a2"]), (2021, ["b1", "b2"])):
        for week, g in enumerate(games, 1):
            x = 60 if season == 2020 else (30 if week == 1 else 45)
            rows += [("x", "T", g, season, week, "o", x), ("y", "T", g, season, week, "o", 60)]
    return pl.DataFrame(
        rows, schema=["pid", "team", "game_id", "season", "week", "side", "snaps"], orient="row"
    )


def _units():
    return pl.DataFrame(
        {"team": ["T"] * 4, "game_id": ["a1", "a2", "b1", "b2"], "side": ["o"] * 4,
         "season": [2020, 2020, 2021, 2021], "week": [1, 2, 1, 2]}
    )  # fmt: skip


def test_a_share_comes_from_earlier_games_and_week_one_from_last_season():
    played = _played()
    rows = played.select(P.LINEUP)
    w = (
        P.weigh(rows, played, _units())
        .filter((c("pid") == "x") & (c("season") == 2021))
        .sort("week")
    )
    assert w["w"].to_list() == pytest.approx([1.0, 0.5])


def test_deleting_the_game_and_after_leaves_its_weights_alone():
    played, units = _played(), _units()
    rows = played.select(P.LINEUP).filter((c("season") == 2021) & (c("week") == 2))
    full = P.weigh(rows, played, units).sort("pid")
    cut = P.weigh(rows, played.filter(~((c("season") == 2021) & (c("week") >= 2))), units).sort(
        "pid"
    )
    assert full["w"].to_list() == pytest.approx(cut["w"].to_list())


def test_a_projection_sums_rates_by_weight_and_counts_the_unrated_as_zero():
    weights = pl.DataFrame(
        {
            "pid": ["x", "z"],
            "team": ["T", "T"],
            "game_id": ["b1", "b1"],
            "season": [2021, 2021],
            "week": [1, 1],
            "side": ["o", "o"],
            "w": [0.5, 1.0],
        }
    )
    rates = pl.DataFrame({"pid": ["x"], "season": [2020], "side": ["o"], "g": [0.2]})
    assert P.project(weights, rates, "g", "p")["p"].to_list() == pytest.approx([0.1])


def _units_with_signal(n=600, effect=0.5, seed=0):
    rng = np.random.default_rng(seed)
    x, noise = rng.normal(size=n), rng.normal(size=n)
    return pl.DataFrame(
        {"team": [f"t{i % 30}" for i in range(n)], "season": [2020 + i % 2 for i in range(n)], "week": [i % 18 for i in range(n)],
         "side": ["o" if i % 2 else "d" for i in range(n)], "base": rng.normal(size=n), "x": x, "uvg": effect * x + noise}
    )  # fmt: skip


def test_the_partial_r_finds_a_planted_column_and_not_a_shuffled_one():
    d = _units_with_signal()
    r, lo, hi = T.partial(d, ["base"], "x", nb=200)
    assert lo > 0.3 and lo <= r <= hi
    assert abs(T.partial(T.shuffled(d, "x", 1), ["base"], "x", nb=0)[0]) < 0.1
    nothing = _units_with_signal(effect=0.0)
    assert T.partial(T.planted(nothing, "x", 0.3), ["base"], "x", nb=0)[0] > 0.2


def test_walk_forward_fits_only_earlier_seasons():
    d = _units_with_signal()
    got = T.walk_forward(d, ["x"], (2020, 2021), min_rows=50)
    assert (
        got.filter(c("season") == 2020)["pred"].null_count()
        == got.filter(c("season") == 2020).height
    )
    changed = d.with_columns(uvg=pl.when(c("season") == 2021).then(0.0).otherwise(c("uvg")))
    again = T.walk_forward(changed, ["x"], (2021,), min_rows=50)
    assert got.filter(c("season") == 2021)["pred"].to_list() == pytest.approx(
        again.filter(c("season") == 2021)["pred"].to_list()
    )


def test_the_plus_minus_gives_the_offense_and_the_defense_their_signs():
    rng = np.random.default_rng(0)
    plays, on = [], []
    for i in range(600):
        good = i % 2 == 0
        plays.append(("g", i, 2020, (0.5 if good else 0.0) + rng.normal(0, 0.1)))
        on.append(("g", i, 2020, "star" if good else "other", "o"))
        on.append(("g", i, 2020, "d1", "d"))
    p = pl.DataFrame(plays, schema=["game_id", "play_id", "season", "epa"], orient="row")
    o = pl.DataFrame(on, schema=["game_id", "play_id", "season", "pid", "side"], orient="row")
    v = {pid: val for pid, _, val, _ in R.plus_minus(p, o, [2020], lam=1).iter_rows()}
    assert v["star"] > v["other"]


def test_points_a_win_costs_is_the_slope_of_wins_on_point_difference():
    games = pl.DataFrame(
        {"team": ["a"] * 4 + ["b"] * 4, "season": [2020] * 8, "game_type": ["REG"] * 8,
         "margin": [10, 10, 10, 10, -10, -10, -10, -10]}
    )  # fmt: skip
    # 4 wins at +40 and 0 at -40: 20 points a win
    assert B.points_per_win(games, 2021) == pytest.approx(20.0)


def test_multipliers_recover_planted_scales_and_shrink_the_noisy_ones():
    rng = np.random.default_rng(0)
    n = 4000
    terms = [*sizing.TERMS["o"], *sizing.TERMS["d"]]
    true = {t: 0.3 if t == "QB" else 1.5 for t in terms}
    cols = {f"m_{t}": rng.normal(0, 0.1, n) for t in terms}
    side = np.repeat(["o", "d"], n // 2)
    y = rng.normal(0, 0.01, n)
    for s, names in sizing.TERMS.items():
        for t in names:
            y = y + np.where(side == s, true[t] * cols[f"m_{t}"], 0)
    units = pl.DataFrame(
        {"side": side, "season": 2020, "game_id": [str(i // 2) for i in range(n)], "uvg": y, **cols}
    )
    got = dict(sizing.multipliers(units, 2020, draws=50).select("term", "m").rows())
    assert abs(got["QB"] - 0.3) < 0.05 and abs(got["DL"] - 1.5) < 0.05
    noisy = units.with_columns(uvg=pl.col("uvg") + pl.Series(rng.normal(0, 1.0, n)))
    wide = sizing.multipliers(noisy, 2020, draws=50)
    assert (wide["m"] - 1).abs().mean() < (wide["raw"] - 1).abs().mean()


def test_sized_values_scale_each_group_and_add_the_rushers_hits():
    ratings = pl.DataFrame(
        {
            "pid": ["a", "b", "q"],
            "season": [2020] * 3,
            "side": ["d", "d", "o"],
            "grp": ["DL", "DL", "QB"],
            "n": [200, 200, 100],
            "rate": [0.0, 0.0, 0.2],
            "repl": [0.0, 0.0, 0.0],
        }
    )
    hits = pl.DataFrame(
        {"pid": ["a", "b"], "season": [2020] * 2, "side": ["d"] * 2, "x": [0.10, 0.0]}
    )
    mults = pl.DataFrame({"term": ["DL", "QB", "hits"], "m": [1.0, 0.25, 0.5]})
    got = {r["pid"]: r for r in sizing.sized(ratings, hits, mults).iter_rows(named=True)}
    assert got["a"]["forward_points"] > got["b"]["forward_points"]
    assert got["q"]["forward_points"] == pytest.approx(0.25 * 0.2 * 100)
    assert got["q"]["season_points"] == pytest.approx(0.2 * 100)


def test_a_missed_game_is_found_and_only_for_a_regular():
    plays = pl.DataFrame(
        {
            "game_id": [f"g{w}" for w in range(1, 7)],
            "season": [2020] * 6,
            "week": list(range(1, 7)),
            "posteam": ["A"] * 6,
            "defteam": ["B"] * 6,
            "play_id": [1] * 6,
        }
    )
    rows = [("star", f"g{w}") for w in (1, 2, 3, 4, 6)] + [("sub", "g1")]
    on = pl.DataFrame(
        {
            "pid": [p for p, _ in rows],
            "game_id": [g for _, g in rows],
            "side": "o",
            "season": 2020,
            "team": "A",
            "play_id": 1,
        }
    )
    got = sizing.absences(on, plays)
    assert got.select("pid", "game_id").rows() == [("star", "g5")]


def test_a_split_pass_gives_the_passer_a_share_and_the_receiver_the_rest_and_sacks_stay_whole():
    rows = []
    for i in range(3):  # three passers each throw 60 targeted passes to their own receiver
        for k in range(60):
            rows.append((f"q{i}", f"r{i}", 1.0 + i, 1, k))
        for k in range(60, 70):  # and take 10 sacks: no receiver
            rows.append((f"q{i}", None, -1.0, 1, k))
    plays = pl.DataFrame(
        rows,
        schema=["passer_player_id", "receiver_player_id", "epa", "qb_dropback", "k"],
        orient="row",
    ).with_columns(season=pl.lit(2024, pl.Int32))
    meta = (
        pl.DataFrame(
            {
                "pid": [f"q{i}" for i in range(3)] + [f"r{i}" for i in range(3)],
                "season": [2024] * 6,
                "side": ["o"] * 6,
                "grp": ["QB"] * 3 + ["WR"] * 3,
                "n": [70] * 3 + [60] * 3,
            }
        )
        .with_columns(c=pl.col("season").cast(pl.Int32))
        .drop("season")
        .rename({"c": "season"})
    )
    full = split.split_rates(plays, meta, 1.0).filter(pl.col("grp") == "QB").sort("pid")
    half = split.split_rates(plays, meta, 0.5).sort("pid")
    # a receiver's credit is the rest of the pass: a share of 1 leaves a receiver nothing
    assert (
        split.split_rates(plays, meta, 1.0).filter(pl.col("grp") == "WR")["rate_split"].abs().max()
        < 1e-9
    )
    # the passer's spread across passers falls by the targeted share of his plays (60 of 70)
    qb_half = half.filter(pl.col("grp") == "QB")["rate_split"].to_numpy()
    spread_full = np.ptp(full["rate_split"].to_numpy())
    assert np.ptp(qb_half) == pytest.approx(spread_full * 0.5, rel=1e-6)
    wr = half.filter(pl.col("grp") == "WR").sort("pid")["rate_split"].to_numpy()
    assert np.ptp(wr) == pytest.approx(
        0.5 * 60 / 60 * 1.0 * 2, rel=1e-6
    )  # epa 1..3 halved, 60 of 60 plays


def test_a_quarterbacks_runs_count_for_him_and_a_fumbled_snap_does_not():
    rows = []
    for i in range(3):  # each: 60 sacks at 0, 20 runs at +i, 5 fumbled snaps at -2; a back runs too
        rows += [(f"q{i}", None, 0.0, 1, 0)] * 60
        rows += [(None, f"q{i}", float(i), 0, 0)] * 20
        rows += [(None, f"q{i}", -2.0, 0, 1)] * 5
        rows += [(None, "b0", 5.0, 0, 0)] * 30
    plays = pl.DataFrame(
        rows,
        schema=["passer_player_id", "rusher_player_id", "epa", "qb_dropback", "aborted_play"],
        orient="row",
    ).with_columns(season=pl.lit(2024, pl.Int32), receiver_player_id=pl.lit(None, pl.String))
    meta = pl.DataFrame(
        {
            "pid": ["q0", "q1", "q2", "b0"],
            "season": [2024] * 4,
            "side": ["o"] * 4,
            "grp": ["QB"] * 3 + ["RB"],
            "n": [80] * 4,
        }
    ).with_columns(c("season").cast(pl.Int32))
    get = lambda r: split.split_rates(plays, meta, 0.5, r).sort("pid")  # noqa: E731
    assert get(None)["rate_split"].to_list() == [0.0, 0.0, 0.0]
    whole, half = get(1.0), get(0.5)
    assert whole["pid"].to_list() == ["q0", "q1", "q2"]
    assert np.ptp(whole["rate_split"].to_numpy()) == pytest.approx(2 * 20 / 80)
    assert np.ptp(half["rate_split"].to_numpy()) == pytest.approx(20 / 80)


def test_the_team_part_label_changes_no_value():
    from pcf.experts.war import team_part as TP

    board = pl.DataFrame({"grp": ["OL", "K", "WR"], "war_forward": [0.5, 0.1, 1.0]})
    got = TP.label(board)
    assert got.select(board.columns).equals(board)
    assert got["team_part_finding"].to_list() == ["F753", None, "F1143"]
    assert got["team_part_stat"][1] == TP.NOT_MEASURED and got["team_part_share"][1] is None
    heads = TP.table().filter("headline")
    assert sorted(heads["grp"].to_list()) == sorted(TP.GROUPS)


def _backs():
    """Two targets to a back, one to a receiver, two runs; `q` passes."""
    plays = pl.DataFrame(
        {
            "season": [2020] * 5, "week": [1] * 5, "game_id": ["g"] * 5, "play_id": list(range(5)),
            "qb_dropback": [1, 1, 1, 0, 0], "epa": [1.0, 0.4, 0.2, -0.2, 0.6], "aborted_play": [0] * 5,
            "passer_player_id": ["q", "q", "q", None, None],
            "receiver_player_id": ["rb", "rb", "wr", None, None],
            "rusher_player_id": [None, None, None, "rb", "rb"],
        }
    )  # fmt: skip
    meta = pl.DataFrame(
        {"pid": ["q", "rb", "wr"], "season": [2020] * 3, "side": ["o"] * 3, "grp": ["QB", "RB", "WR"], "n": [10] * 3}
    )
    return plays, meta


def test_the_values_count_a_backs_targets_at_the_share_and_the_two_shares_make_the_play():
    plays, meta = _backs()
    x = R.value_involvements(plays, meta, back_share=0.3)
    got = {(g, p, i): w for g, p, i, w in x.select("grp", "pid", "play_id", "w").iter_rows()}
    for play in (0, 1):
        assert got[("RB", "rb", play)] + got[("QB", "q", play)] == pytest.approx(1.0)
        assert got[("RB", "rb", play)] == pytest.approx(0.3)
    assert got[("QB", "q", 2)] == got[("WR", "wr", 2)] == got[("RB", "rb", 3)] == 1.0
    assert R.BACK_TARGET_SHARE == 0.5


def test_the_weekly_forecasts_touches_do_not_see_a_backs_targets():
    plays, meta = _backs()
    weekly = R.involvements(plays).filter(pl.col("grp") == "RB")
    assert sorted(weekly["play_id"].to_list()) == [3, 4] and "w" not in weekly.columns
    value = R.value_involvements(plays, meta).filter(pl.col("grp") == "RB")
    assert sorted(value["play_id"].to_list()) == [0, 1, 3, 4]


def test_a_backs_value_rate_is_the_share_weighted_mean_and_the_floor_counts_whole_touches():
    plays, meta = _backs()
    plays = pl.concat([plays.with_columns(play_id=pl.col("play_id") + 5 * i) for i in range(20)])
    one = R.touch(plays, meta, counted=R.value_involvements(plays, meta))
    rate = dict(zip(one["pid"], one["rate"], strict=True))
    # alone in his group, the back is his own replacement; 80 touches clear the floor
    assert rate["rb"] == pytest.approx(0.0)
    two = pl.concat([plays, plays.with_columns(play_id=pl.col("play_id") + 1000, rusher_player_id=pl.when(pl.col("rusher_player_id") == "rb").then(pl.lit("rb2")), receiver_player_id=pl.when(pl.col("receiver_player_id") == "rb").then(pl.lit("rb2")).otherwise("receiver_player_id"), epa=pl.col("epa") - 1)])
    meta2 = pl.concat([meta, meta.filter(pl.col("pid") == "rb").with_columns(pid=pl.lit("rb2"))])
    got = R.touch(two, meta2, counted=R.value_involvements(two, meta2))
    rate = dict(zip(got["pid"], got["rate"], strict=True))
    mine = (0.5 * (1.0 + 0.4) - 0.2 + 0.6) / 3.0  # two half targets and two runs
    theirs = mine - 1.0
    low = theirs  # the 25th percentile of two players is the lower one
    assert rate["rb"] == pytest.approx((mine - low) * 60 / 10)


def test_the_season_board_leaves_the_passer_what_the_back_does_not_take():
    plays, meta = _backs()
    plays = pl.concat([plays.with_columns(play_id=pl.col("play_id") + 5 * i) for i in range(20)])
    # a second passer, worse, so the first has a replacement below him
    worse = plays.filter(pl.col("qb_dropback") == 1).with_columns(
        play_id=pl.col("play_id") + 1000, passer_player_id=pl.lit("q2"), receiver_player_id=pl.lit(None, pl.String), epa=pl.lit(-1.0)
    )
    meta = pl.concat([meta, meta.filter(pl.col("pid") == "q").with_columns(pid=pl.lit("q2"))])
    got = split.split_rates(pl.concat([plays, worse]), meta, 0.5)
    rate = dict(zip(got["pid"], got["rate_split"], strict=True))
    # to the back: the passer keeps 1 - BACK_TARGET_SHARE of 1.0 and 0.4; to the receiver: a = 0.5 of 0.2
    mine = ((1.0 + 0.4) * (1 - R.BACK_TARGET_SHARE) + 0.2 * 0.5) / 3
    assert rate["q"] == pytest.approx((mine + 1.0) * 60 / 10)
