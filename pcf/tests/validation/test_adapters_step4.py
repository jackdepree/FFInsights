"""live-experts round 2, step 4 (decisions 0089-0092): the line, vacated and game-replay adapters.
A game not yet played never trains its own forecast, ranges don't need its result, and each job
finds what it reads."""

from datetime import UTC, datetime

import numpy as np
import polars as pl
from polars.testing import assert_frame_equal

from pcf.experts.dline_play import history as DH
from pcf.experts.vacated_opportunity.live import fill_pair
from pcf.validation import live
from pcf.validation.adapters import dline_play as DP
from pcf.validation.adapters import game_replay as GR
from pcf.validation.adapters import line_play as LP
from pcf.validation.adapters import lines as N
from pcf.validation.adapters import vacated_live as VL
from pcf.validation.adapters.truth import PIPELINES

c = pl.col
NOW = datetime(2026, 12, 12, 17, tzinfo=UTC)
DUE_ID = "due"


def team_games(columns: list[str], seed: int = 0) -> pl.DataFrame:
    """300 team-games a season, 2016-2020, with random inputs; the last two are the game due."""
    rng = np.random.default_rng(seed)
    n = 1500
    ids = [f"g{i}" for i in range(n - 2)] + [DUE_ID] * 2
    out = {
        "game_id": ids,
        "team": [f"T{i % 2}" for i in range(n)],
        "season": np.repeat(np.arange(2016, 2021), 300),
    }
    for col in columns:
        out[col] = rng.normal(size=n)
    return pl.DataFrame(out)


def with_result(g: pl.DataFrame, targets: list[str], value: float) -> pl.DataFrame:
    due = c("game_id") == DUE_ID
    return g.with_columns(pl.when(due).then(value).otherwise(c(t)).alias(t) for t in targets)


def test_a_game_due_has_no_target_and_an_expected_size():
    g = pl.DataFrame({"game_id": ["old", DUE_ID], "y": [1.0, 2.0], "n": [30, 0], "p8": [0, 280]})
    out = N.ahead(g, pl.Series([DUE_ID]), "n", c("p8") / 8, "y")
    assert out["n"].to_list() == [30.0, 35.0]
    assert out["y"][0] == 1.0 and np.isnan(out["y"][1])


def test_games_left_counts_down_the_regular_season():
    class Source:
        def part(self, table, part):
            return pl.DataFrame(
                {
                    "game_id": ["2026_01_A_B", "2026_02_A_B", "2026_19_A_B"],
                    "team": ["A"] * 3,
                    "kickoff": [1, 2, 3],
                    "game_type": ["REG", "REG", "WC"],
                }
            )

    gateway = type("G", (), {"source": Source()})()
    assert N.games_left(gateway, 2026)["left"].to_list() == [2, 1]


def due_frame() -> pl.DataFrame:
    return pl.DataFrame({"game_id": [DUE_ID], "season": [2020]})


def left_frame(team: str = "team") -> pl.DataFrame:
    return pl.DataFrame({"game_id": [DUE_ID] * 2, team: ["T0", "T1"], "left": [4, 4]})


def test_dline_forecasts_the_game_due_without_its_result():
    inputs = sorted({x.removeprefix("fade:") for q in DH.IN_SEASON.values() for x in q[2]})
    inputs.remove("fp")  # the fading prior's columns are fp_1, fp_2, ...
    targets = sorted({q[0] for q in DH.IN_SEASON.values()})
    halves = [f"fp_{h}" for h in (1, 2, 4, 8, 16)]
    sizes = ["o_sh_n8", "o_sh_games", "o_st_n8", "o_st_games", "d_st_n8", "d_st_games"]
    g = team_games([*inputs, *targets, *halves])
    g = g.with_columns(
        [pl.lit(30.0).alias(w) for w in ("pn", "n", "r", "rr")]
        + [pl.lit(240.0 if s.endswith("n8") else 8.0).alias(s) for s in sizes]
        + [c("team").alias("dft")]
    )
    run = lambda frame: DP.forecasts(frame, due_frame(), left_frame())  # noqa: E731
    a, b = run(with_result(g, targets, 0.0)), run(with_result(g, targets, 1000.0))
    assert_frame_equal(a, b)
    assert a.height == 2 * len(DH.IN_SEASON)
    assert (a["q10"] < a["mean"]).all() and (a["mean"] < a["q90"]).all()


def test_line_forecasts_the_game_due_without_its_result():
    targets = ["poe_q", "poe_rest_q", "poe", "yb_oe", "yb_rest"]
    halves = [f"fpq_{h}" for h in (1, 2, 4, 8, 16)]
    g = team_games(["m_sh", "m_yb", "prior_yb", "qb_pm", "five_pm", *halves, *targets])
    g = g.with_columns(season=c("season") + 2).with_columns(
        [pl.lit(30.0).alias(w) for w in ("pn", "rpn", "car", "rcar")]
        + [pl.lit(240.0).alias(s) for s in ("n_p8", "car_p8")]
        + [pl.lit(8.0).alias(s) for s in ("sh_games", "yb_games")]
    )
    run = lambda frame: LP.forecasts(frame, due_frame(), left_frame())  # noqa: E731
    a, b = run(with_result(g, targets, 0.0)), run(with_result(g, targets, 1000.0))
    assert_frame_equal(a, b)
    assert a.height == 2 * 5
    assert (a["q10"] < a["mean"]).all() and (a["mean"] < a["q90"]).all()


def test_dline_takes_this_runs_line_forecast_over_the_saved_one(monkeypatch):
    saved = pl.DataFrame(
        {"game_id": ["a", "b"], "team": ["T", "T"], "quantity": ["p", "p"], "mean": [1.0, 2.0]}
    )
    monkeypatch.setattr(DP, "stored_outputs", lambda *a: saved)
    now = saved.filter(c("game_id") == "b").with_columns(mean=pl.lit(9.0))
    assert DP.line_rows(now).sort("game_id")["mean"].to_list() == [1.0, 9.0]


def test_vacated_reads_this_runs_chance_he_plays():
    rows = pl.DataFrame(
        {
            "gsis_id": ["x", "x"],
            "game_id": [DUE_ID] * 2,
            "as_of": [NOW] * 2,
            "quantity": ["p_health_absent", "p_other"],
            "mean": [0.25, 0.9],
        }
    )
    assert VL.chances_now(rows)["p_play"].to_list() == [0.75]


def test_vacateds_live_season_takes_last_seasons_typical_swing():
    past = pl.DataFrame({"season": [2024] * 3, "group": ["WR"] * 3, "sd": [0.1, 0.2, 0.3]})
    live_rows = pl.DataFrame({"season": [2026] * 2, "group": ["WR"] * 2, "sd": [0.0, 0.0]})
    both = pl.concat([past, live_rows])
    assert both.select(VL.typical_swing(past, 2026)).to_series().to_list() == [0.2] * 5


def test_vacateds_pair_part_is_zero_before_anyone_has_missed_a_game():
    rows = fill_pair(pl.DataFrame({"gsis_id": ["x"]}), (1.0, 4.0))
    assert rows.drop("gsis_id").row(0) == (0.0,) * 4
    assert fill_pair(rows.with_columns(pl.lit(None, pl.Float64).alias("d_pair_1.0")), (1.0, 4.0))[
        "d_pair_1.0"
    ].to_list() == [0.0]


def games_frame(seed: int = 0) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    n = 1000
    season = np.repeat(np.arange(2022, 2027), 200)
    margin, total = rng.normal(2, 13, n), rng.normal(45, 10, n)
    margin[-1] = total[-1] = np.nan
    return pl.DataFrame(
        {
            "game_id": [f"g{i}" for i in range(n - 1)] + [DUE_ID],
            "season": season,
            "margin": margin,
            "total": total,
            "c0_margin": np.full(n, 3.0),
            "c0_total": np.full(n, 44.0),
        }
    )


def test_game_replays_four_ranges_agree_with_each_other():
    out = GR.cones(games_frame(), pl.Series([DUE_ID]), 2024)
    mean = dict(zip(out["quantity"], out["mean"], strict=True))
    assert mean["home_points"] + mean["away_points"] == mean["total_points"] == 44.0
    assert mean["home_points"] - mean["away_points"] == mean["home_margin"] == 3.0
    assert (out["q10"] < out["mean"]).all() and (out["mean"] < out["q90"]).all()


def test_game_replays_margin_width_stops_with_elos_history():
    f = games_frame()
    wild = f.with_columns(
        margin=pl.when(c("season") == 2025).then(c("margin") * 10).otherwise(c("margin"))
    )
    width = lambda x: GR.cones(x, pl.Series([DUE_ID]), 2024).filter(  # noqa: E731
        c("quantity") == "home_margin"
    )["q90"][0]
    assert width(f) == width(wild)


def test_step_fours_jobs_are_planned_and_scored():
    plan = live.job_plan()
    for job in ("vacated-live/live", "line-play/live", "dline-play/live", "game-replay/live"):
        assert job in plan
        assert all(live.job_of(m, plan) for m in live.NEEDS.get(job, ()))
        assert live.limit_seconds(job) >= live.MIN_LIMIT
    assert live.job_of("line-play/pressure_next_game", plan) == "line-play/live"
    new = ("vacated-live", "line-play", "dline-play", "game-replay")
    assert sum(name.split("/")[0] in new for name in PIPELINES) == 3 + 5 + len(DH.IN_SEASON) + 4
    assert "context-live" not in {name.split("/")[0] for name in plan}
