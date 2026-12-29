"""Walk-forward splits and the backtest runner, on the synthetic league."""

from dataclasses import replace
from datetime import UTC, datetime

import polars as pl
import pytest

from pcf.config import get_config
from pcf.core import vault
from pcf.validation import backtest
from pcf.validation.splits import assert_walk_forward, steps
from pcf.validation.toy import LastFour, RecentPoints

from ..core import vault_world
from . import world

c = pl.col
TEST = [2022, 2023]


@pytest.fixture(scope="module")
def gw():
    return world.gateway()


@pytest.fixture(scope="module")
def bt(gw):
    return backtest.run(RecentPoints(), gw, TEST)


def test_in_season_steps_are_weeks_in_time_order(gw):
    s = steps(gw.calendar, "in_season", world.SEASONS)
    assert len(s) == len(world.SEASONS) * (world.WEEKS + 1)
    assert [x.at for x in s] == sorted(x.at for x in s)
    for x in s:
        assert x.at == x.games["moment"].min()
        assert (x.games["moment"] < x.games["kickoff"]).all()


def test_retrospective_and_event_steps_are_one_per_season(gw):
    retro = steps(gw.calendar, "retrospective", world.SEASONS)
    draft = steps(gw.calendar, "offseason_events", world.SEASONS, event="draft")
    assert [x.season for x in retro] == world.SEASONS == [x.season for x in draft]
    assert all(x.at < x.games["kickoff"].min() for x in retro)


def test_the_history_is_standard_and_every_prediction_trained_on_its_past(bt):
    h = bt.history
    assert h.height and h.filter(c("y").is_not_null()).height
    assert h.filter(c("train_end") > c("as_of")).is_empty()
    assert set(h["model"]) == {"validation-harness"}
    seasons = bt.features.join(h.select("gsis_id", "game_id"), on=["gsis_id", "game_id"])
    assert set(seasons["step_season"]) == set(TEST)


def test_the_toy_learns_from_skill(bt):
    """The synthetic points follow each player's skill, so the toy should get close to the noise
    (pinball ≈ 0.8 for normal noise with sd 4, against about 3 for a constant guess)."""
    assert bt.scored["loss"].mean() < 1.4


def test_predictions_don_t_change_when_later_outcomes_are_removed(gw, bt):
    later = bt.targets.join(
        bt.features.filter(c("step_season") == 2023).select("gsis_id", "game_id"),
        on=["gsis_id", "game_id"],
        how="anti",
    )
    first = [s for s in bt.test if s < min(x for x in bt.test) + 3]
    a = backtest.walk(bt.expert, bt.features, bt.targets, bt.steps, first)
    b = backtest.walk(bt.expert, bt.features, later, bt.steps, first)
    assert a.sort("gsis_id", "game_id").equals(b.sort("gsis_id", "game_id"))


def test_a_training_row_from_the_future_stops_the_walk():
    at = datetime(2022, 10, 1, tzinfo=UTC)
    train = pl.DataFrame(
        {"as_of": [datetime(2022, 10, 2, tzinfo=UTC)], "known_at": [at]}
    ).with_columns(c("as_of", "known_at").cast(pl.Datetime("us", "UTC")))
    with pytest.raises(AssertionError):
        assert_walk_forward(train, at)


def test_the_vault_stays_closed_unless_opened(monkeypatch):
    vault_world.use(monkeypatch)
    vault = get_config().seasons.vault
    with pytest.raises(backtest.VaultClosed):
        backtest.check_seasons([vault - 1, vault], open_vault=False)
    backtest.check_seasons([vault], open_vault=True)
    with pytest.raises(ValueError, match="live"):
        backtest.check_seasons([get_config().seasons.live], open_vault=True)
    assert backtest.test_seasons()[-1] == vault - 1


def test_open_weeks_are_asked_for_and_the_default_seasons_don_t_move(monkeypatch):
    vault_world.use(monkeypatch)
    backtest.check_seasons([2025], open_vault=False, open_weeks=True)
    assert backtest.test_seasons()[-1] == 2024
    assert backtest.test_seasons(open_weeks=True)[-1] == 2025
    assert backtest.test_seasons(open_vault=True)[-1] == 2025
    with pytest.raises(ValueError, match="live"):
        backtest.check_seasons([2026], open_vault=False, open_weeks=True)

    vault_world.use(monkeypatch, vault_world.AFTER_SEASON)  # all of 2025 is open
    backtest.check_seasons([2025], open_vault=False)
    assert backtest.test_seasons()[-1] == 2024

    monkeypatch.setattr(vault, "_load", lambda: (None, None))
    assert backtest.test_seasons(open_weeks=True)[-1] == 2024
    with pytest.raises(backtest.VaultClosed):
        backtest.check_seasons([2025], open_vault=False, open_weeks=True)


def test_an_open_weeks_backtest_scores_nothing_sealed(gw, monkeypatch):
    """The synthetic league's 2023 plays the vault season, with three of its weeks open."""
    seasons = replace(get_config().seasons, vault=2023, live=2024)
    monkeypatch.setattr(backtest, "get_config", lambda: replace(get_config(), seasons=seasons))
    monkeypatch.setattr(vault, "window", lambda today, *a: vault.Window(2023, 3, False))

    with pytest.raises(backtest.VaultClosed):
        backtest.run(RecentPoints(), gw, [2022, 2023])

    part = backtest.run(RecentPoints(), gw, [2022, 2023], open_weeks=True)
    assert part.open_weeks
    steps_2023 = [s.week for s in part.steps if s.season == 2023]
    assert steps_2023 == [1, 2, 3]
    ids = part.history.filter(c("game_id").str.starts_with("2023"))["game_id"]
    assert set(ids.str.slice(5, 2)) == {"01", "02", "03"}
    assert not part.targets.filter(c("game_id").str.slice(0, 7) >= "2023_04").height


def test_refit_once_a_season_uses_one_model_per_season(gw, bt):
    seasonal = backtest.run(RecentPoints(), gw, TEST, refit="season")
    per_season = (
        seasonal.history.join(
            seasonal.features.select("gsis_id", "game_id", "step_season"),
            on=["gsis_id", "game_id"],
        )
        .group_by("step_season")
        .agg(c("train_end").n_unique())
    )
    assert per_season["train_end"].to_list() == [1, 1]


def test_a_baseline_with_the_same_features_walks_the_same_rows(bt):
    pred = backtest.walk(LastFour(), bt.features, bt.targets, bt.steps, bt.test)
    assert pred.height == bt.history.height
    assert (pred["mean"] == pred.join(bt.features, on=["gsis_id", "game_id"])["last4"]).all()


def test_write_history_saves_the_standard_schema(tmp_path, bt):
    path = backtest.write_history(bt, "run123", tmp_path)
    saved = pl.read_parquet(path)
    assert path == tmp_path / "validation-harness" / "run123" / "history.parquet"
    assert set(saved["run_id"]) == {"run123"}
    assert "y" not in saved.columns and "loss" not in saved.columns


def test_a_saved_feature_history_walks_to_the_same_forecasts(tmp_path, bt):
    folder = backtest.save_features(bt, tmp_path / "saved")
    feats, outcomes = backtest.load_features(folder)
    again = backtest.walk(bt.expert, feats, outcomes, bt.steps, bt.test, bt.refit, bt.half_life)
    keys = bt.expert.keys()
    assert again.sort(keys)["mean"].to_list() == bt.history.sort(keys)["mean"].to_list()
    backtest.write_history(bt, "older", tmp_path / "out")
    backtest.write_history(bt, "newer", tmp_path / "out")
    hist, run_id = backtest.latest_history(bt.expert.id, bt.expert.variant, tmp_path / "out")
    assert run_id == "newer" and hist.height == bt.history.height


def test_a_season_keyed_grain_gets_one_step_per_season():
    """player_season rows have no game_id: each joins its season's retrospective step (0029)."""
    from datetime import datetime

    at = [datetime(y, 9, 1, tzinfo=UTC) for y in (2021, 2021, 2022)]
    games = pl.DataFrame(
        {"game_id": ["a", "b", "c"], "step": [0, 0, 1], "step_season": [2021, 2021, 2022],
         "step_week": [1, 1, 1], "as_of": at}
    )  # fmt: skip
    rows = pl.DataFrame({"gsis_id": ["p", "p", "q"], "season": [2021, 2022, 2023], "x": [1, 2, 3]})
    out = backtest._with_steps(rows, games).sort("season")
    assert out["step"].to_list() == [0, 1]  # 2023 has no step: dropped
    assert out["as_of"].to_list() == [at[0], at[2]]
