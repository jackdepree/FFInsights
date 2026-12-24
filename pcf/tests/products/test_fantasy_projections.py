from datetime import UTC, datetime

import numpy as np
import polars as pl
import pytest
from polars.testing import assert_frame_equal

from pcf.products.fantasy_projections import blend, checks, evaluate, frame, line, ranges, walk
from pcf.products.fantasy_projections.scoring import FORMATS, STATS, preset

c = pl.col


def test_scoring_presets_match_nflverse_points():
    stat = dict(zip(STATS, [5, 60.0, 20.0, 250.0, 1, 2, 1, 1, 1], strict=True))
    f = pl.DataFrame({f"m_{k}": [v] for k, v in stat.items()})
    # 8 yards, 6 for the TD, 10 passing yards' points, 8 passing TDs, -2 int, -2 fumble, +2
    standard = 8 + 6 + 10 + 8 - 2 - 2 + 2
    got = {fmt: line.points(f, fmt, "m_")[0] for fmt in FORMATS}
    assert got == pytest.approx({"standard": standard, "half": standard + 2.5, "ppr": standard + 5})
    assert preset("half").rec == 0.5


def players(seasons=range(2018, 2024), teams=8, weeks=10) -> pl.DataFrame:
    """Two QBs and three receivers a team; team TDs and yards rise with implied points."""
    rng = np.random.default_rng(0)
    rows = []
    for s in seasons:
        for w in range(1, weeks + 1):
            for t in range(teams):
                imp = float(rng.uniform(17, 30))
                for i, pos in enumerate(["QB", "QB", "WR", "WR", "WR"]):
                    qb = pos == "QB"
                    rows.append(
                        {
                            "gsis_id": f"p{t}{i}",
                            "game_id": f"{s}_{w}_{t}",
                            "team": f"T{t}",
                            "season": s,
                            "position": pos,
                            "imp": imp,
                            "a_td": 0 if qb else int(imp // 10),
                            "a_pass_td": int(imp // 9) if i == 0 else 0,
                            "a_rec_yds": 0.0 if qb else imp * 3,
                            "a_rush_yds": imp if qb else 0.0,
                            "l_rec": 0.0 if qb else 4.0,
                            "l_rec_yds": 0.0 if qb else 50.0,
                            "l_rush_yds": 5.0 if qb else 0.0,
                            "l_pass_yds": 200.0 if qb else 0.0,
                            "l_td": 0.1 if qb else 0.4,
                            "l_pass_td": (1.0 if i == 0 else 0.6) if qb else 0.0,
                            "l_int": 0.5 if qb else 0.0,
                            "l_fum": 0.1,
                            "l_two": 0.0,
                            "td_skill": 0.1 if qb else 0.4,
                            "td_thrown": (1.0 if i == 0 else 0.6) if qb else 0.0,
                            "p_active": 1.0,
                            "part_share": (0.9 if i == 0 else 0.1) if qb else 0.8,
                        }
                    )
    return pl.DataFrame(rows)


def test_anchor_gives_teams_their_implied_touchdowns_and_the_starter_his_passing():
    f = players()
    out = line.anchor(f, "imp", fix_starter=True)
    fits = line.team_fits(f, "imp", [2023])
    row = fits.row(0, named=True)
    team = out.filter((c("season") == 2023) & (c("game_id") == "2023_1_0"))
    imp = team["imp"][0]
    assert team["m_td"].sum() == pytest.approx(row["icpt_td"] + row["slope_td"] * imp)
    qbs = team.filter(c("position") == "QB")
    ptd = row["icpt_ptd"] + row["slope_ptd"] * imp
    assert qbs["m_pass_td"][0] == pytest.approx(ptd * 0.9)  # the starter: snap share x team's
    assert qbs["m_pass_td"][1] == pytest.approx(ptd * 0.6 / 1.6)  # the backup keeps his split
    plain = line.anchor(f, "imp", fix_starter=False)
    assert plain.filter(c("game_id") == "2023_1_0")["m_pass_td"][0] == pytest.approx(ptd / 1.6)
    # the first season has no history: left unanchored
    first = out.filter(c("season") == 2018)
    assert_frame_equal(
        first.select("m_td", "m_rec_yds"), first.select(m_td="l_td", m_rec_yds="l_rec_yds")
    )


def test_anchor_fits_on_earlier_seasons_only():
    f = players()
    changed = f.with_columns(
        a_td=pl.when(c("season") >= 2022).then(c("a_td") * 3).otherwise(c("a_td"))
    )
    a, b = (line.anchor(x, "imp").filter(c("season") <= 2022)["m_td"] for x in (f, changed))
    assert a.to_list() == pytest.approx(b.to_list())


def test_anchor_refuses_a_fit_column_named_like_a_frame_column():
    f = players().with_columns(slope_td=pl.lit(1.0))
    with pytest.raises(AssertionError, match="collide"):
        line.anchor(f, "imp")


def weekly(n_weeks=40, per_pos=30) -> pl.DataFrame:
    rng = np.random.default_rng(1)
    rows = []
    for k in range(n_weeks):
        season, week = 2020 + k // 20, k % 20 + 1
        for pos in ("QB", "RB", "WR", "TE"):
            for i in range(per_pos):
                x = float(rng.uniform(0, 20))
                rows.append(
                    {
                        "gsis_id": f"{pos}{i}",
                        "game_id": f"g{k}",
                        "position": pos,
                        "season": season,
                        "week_id": season * 100 + week,
                        "x": x,
                        "y": x + float(rng.normal(0, 1 + x / 4)),
                    }
                )
    return pl.DataFrame(rows)


@pytest.mark.parametrize("method", ["tiers", "smooth", "chosen"])
def test_ranges_read_earlier_weeks_only(method):
    f = weekly()
    pred = f.select("gsis_id", "game_id", mean="x")
    cut = 202110
    later = f.with_columns(y=pl.when(c("week_id") >= cut).then(c("y") + 50).otherwise(c("y")))
    a, b = (ranges.with_both(pred, g, [2020, 2021])[method] for g in (f, later))
    q = ["gsis_id", "game_id", "q10", "q50", "q90"]
    assert_frame_equal(
        a.filter(c("week_id") <= cut).select(q).sort(q[:2]),
        b.filter(c("week_id") <= cut).select(q).sort(q[:2]),
    )
    assert (a["q10"] <= a["q50"]).all() and (a["q50"] <= a["q90"]).all()


def test_smooth_lines_win_a_spread_that_grows_with_the_projection():
    f = weekly(60, 40)
    pred = f.select("gsis_id", "game_id", mean="x")
    got = ranges.with_both(pred, f, [2021, 2022])
    last = got["chosen"].filter(c("season") == 2022)
    assert last["method"].unique().to_list() == ["smooth"]
    assert got["smooth"]["loss"].mean() < got["tiers"]["loss"].mean()


def test_walk_trains_on_earlier_weeks_only():
    f = weekly(30, 10)
    cut = 202105
    later = f.with_columns(y=pl.when(c("week_id") >= cut).then(c("y") * 7).otherwise(c("y")))
    a, b = (walk.walk(g, ["x"], first=202101) for g in (f, later))
    keys = f.filter(c("week_id") <= cut).select("gsis_id", "game_id")
    a, b = (
        p.join(keys, on=["gsis_id", "game_id"], how="semi").sort("game_id", "gsis_id")
        for p in (a, b)
    )
    assert a.height > 0
    assert_frame_equal(a, b)


def test_attach_refuses_a_row_made_after_the_games_moment():
    at = datetime(2024, 9, 7, 16, tzinfo=UTC)
    base = pl.DataFrame({"game_id": ["g"], "moment": [at]})
    rows = pl.DataFrame({"game_id": ["g"], "as_of": [at.replace(day=8)], "mean": [1.0]})
    with pytest.raises(AssertionError, match="made after"):
        frame.attach(base, rows, ["game_id"], "x")


def test_scramble_difference_report():
    a = pl.DataFrame({"gsis_id": ["a", "b"], "game_id": ["g", "g"], "v": [1.0, None]})
    assert checks.differing(a, a) == {}
    assert checks.differing(a, a.with_columns(v=pl.Series([1.0, 2.0]))) == {"v": 1}


def test_shuffled_copies_keep_the_values_within_a_week_and_position():
    f = weekly(4, 10)
    s = evaluate.shuffled(f, ["x"], 1)
    assert s["x"].to_list() != f["x"].to_list()
    groups = ["week_id", "position"]
    assert_frame_equal(
        f.group_by(groups).agg(c("x").sort()).sort(groups),
        s.group_by(groups).agg(c("x").sort()).sort(groups),
    )
    team = f.with_columns(team=c("position"), t=c("week_id").cast(pl.Float64))
    assert evaluate.shuffled(team, ["t"], 1, team=True)["t"].to_list() == team["t"].to_list()


def test_a_planted_effect_is_found_and_nothing_is_without_it():
    f = weekly(40, 30).with_columns(z=pl.Series(np.random.default_rng(3).normal(size=4800)))
    real = evaluate.planted(f, "z", 3.0)

    def gain(g):
        out = []
        for cols in (["x", "z"], ["x"]):
            pred = walk.walk(g, cols, first=202101)
            out.append(ranges.with_both(pred, g, [2021])["tiers"])
        return evaluate.gain(*out)

    assert gain(real)["lo"] > 5
    assert abs(gain(f)["gain"]) < 1


def test_the_blend_moves_towards_the_better_forecast_only_from_earlier_weeks():
    f = weekly(30, 40)
    bar = f.select("gsis_id", "game_id", mean=pl.lit(10.0))
    ours = f.select("gsis_id", "game_id", mean="x")
    means, ks = blend.blend(bar, ours, f, [2020, 2021])
    assert ks.filter(c("week_id") >= 202101)["k"].min() > 0.7
    assert ks.filter(c("week_id") == f["week_id"].min())["k"].to_list() == [0.0] * 4
    later = f.with_columns(y=pl.when(c("week_id") >= 202105).then(10.0).otherwise(c("y")))
    _, again = blend.blend(bar, ours, later, [2020, 2021])
    early = c("week_id") <= 202105
    assert_frame_equal(
        ks.filter(early).sort("position", "week_id"),
        again.filter(early).sort("position", "week_id"),
    )
