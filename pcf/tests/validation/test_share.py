"""Shared features (decision 0088): one computation per moment, games and declared inputs, and the
same answer as the function alone."""

from datetime import UTC, datetime
from types import SimpleNamespace

import polars as pl

from pcf.validation import job
from pcf.validation.share import SHARED, remembering


def view(day: int = 1, parts=("snaps",), extra=None):
    inputs = {"player_game": parts, **(extra or {})}
    return SimpleNamespace(
        at=datetime(2026, 12, day, tzinfo=UTC), cadence="in_season", inputs=inputs
    )


def test_it_computes_once_for_the_same_moment_games_and_inputs():
    calls = []

    def features(v, games, keys):
        calls.append(keys)
        return games.with_columns(n=pl.lit(len(calls)))

    cached = remembering(features, ("player_game",))
    games = pl.DataFrame({"game_id": ["a", "b"]})
    first = cached(view(), games, ["game_id"])
    # another table the function doesn't read changes nothing
    assert cached(view(extra={"game": ("schedule",)}), games, ["game_id"]).equals(first)
    assert len(calls) == 1
    cached(view(2), games, ["game_id"])  # another moment
    cached(view(), games.reverse(), ["game_id"])  # the games in another order
    cached(view(parts=("snaps", "stats")), games, ["game_id"])  # more of a table it reads
    cached(view(), games, ["team"])  # other keys
    assert len(calls) == 5


def test_every_shared_function_exists():
    for functions in SHARED.values():
        for module, name, _ in functions:
            assert callable(getattr(__import__(module, fromlist=[name]), name))


def test_one_variants_crash_leaves_the_others_in_a_shared_job(tmp_path, monkeypatch):
    def forecast(expert, gateway, now, run_id):
        if expert == "b":
            raise ValueError("b is broken")
        return [SimpleNamespace(model=f"toy/{expert}")]

    made = []
    monkeypatch.setattr(job, "find", lambda project, variant: lambda: variant)
    monkeypatch.setattr(job.live, "expert_forecast", forecast)
    monkeypatch.setattr(job.live, "save_output", lambda folder, out: made.append(out.model))
    spec = {
        "name": "toy",
        "models": ["toy/a", "toy/b", "toy/c"],
        "plant": {},
        "mode": "forecast",
        "now": "2026-12-12T17:00:00+00:00",
        "run_id": "r",
        "out": str(tmp_path),
    }
    errors = job.run_experts(spec, gateway=None)
    assert made == ["toy/a", "toy/c"]
    assert list(errors) == ["toy/b"] and "b is broken" in errors["toy/b"]
