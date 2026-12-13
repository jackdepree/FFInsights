"""coaching-choices, on synthetic calls."""

import numpy as np
import polars as pl

from pcf.experts.coaching_choices import data as D
from pcf.experts.coaching_choices import gate, ladder, matchups, sim
from pcf.experts.coaching_choices import situation as S


def test_person_keys_match_across_sources():
    assert D.person("Todd Monken") == D.person("todd  monken")
    assert D.person("Mike Smith Jr.") == "mike smith"
    assert D.person(None) is None


def test_a_coach_who_follows_the_situation_is_readable():
    rng = np.random.default_rng(0)
    p = rng.uniform(0.2, 0.8, 4000)
    extreme = (p > 0.5).astype(float)  # the situation decides every call
    noisy = (rng.random(4000) < 0.5).astype(float)  # a coin whatever the situation
    d = pl.DataFrame({"unit": ["a"] * 2000 + ["b"] * 2000, "season": [2020] * 4000,
                      "p": p, "y": np.concatenate([extreme[:2000], noisy[2000:]])})  # fmt: skip
    t = dict(zip(*S.profile(d, "unit").select("unit", "surprise").to_dict(as_series=False).values(),
                 strict=True))  # fmt: skip
    assert t["a"] < 0 < t["b"]


def test_a_signal_free_copy_keeps_the_average():
    rng = np.random.default_rng(1)
    d = pl.DataFrame({"hc": ["a"] * 20000, "season": [2020] * 20000, "p": [0.4] * 20000,
                      "y": (rng.random(20000) < 0.6).astype(float)})  # fmt: skip
    assert abs(S.draw(d, "hc", rng).mean() - 0.6) < 0.02
    assert abs(S.draw(d, None, rng).mean() - 0.4) < 0.02


def test_fit_effects_recovers_each_units_lean():
    rng = np.random.default_rng(2)
    g = rng.integers(0, 2, 20000)
    y = (rng.random(20000) < S.expit(np.array([0.5, -0.5])[g])).astype(float)
    beta = ladder.fit_effects(np.ones((20000, 1)), np.zeros(20000), y, g, 2, np.array([1.0]),
                              np.ones(20000))  # fmt: skip
    assert np.allclose(beta[:, 0], [0.5, -0.5], atol=0.06)


def test_a_change_of_possession_flips_the_state():
    start = {"diff": 3.0, "seconds": 100.0, "half_seconds": 100.0, "yardline": 40.0, "down": 4.0,
             "togo": 2.0, "to_off": 1.0, "to_def": 3.0}  # fmt: skip
    st = {k: np.array([v]) for k, v in start.items()}
    s = sim._after(st, keep=False, yardline=60.0, points=3.0)
    assert s["diff"][0] == -6.0
    assert (s["to_off"][0], s["to_def"][0]) == (3.0, 1.0)
    assert (s["down"][0], s["togo"][0], s["yardline"][0]) == (1.0, 10.0, 60.0)


def test_gate_events_name_the_newcomer():
    key = pl.DataFrame({"team": ["x"] * 3, "season": [2005, 2006, 2007],
                        "hc": ["a", "b", "b"], "oc": ["c", "c", "d"]})  # fmt: skip
    ev = gate._events(key).sort("season")
    assert ev["kind"].to_list() == ["hc", "oc"]
    assert ev["newcomer"].to_list() == ["b", "d"]


def test_the_matchup_combo_flips_with_the_sides():
    g = pl.DataFrame({"season": [2010, 2010], "game_id": ["1", "2"],
                      "home_coach": ["A", "B"], "away_coach": ["B", "A"]})  # fmt: skip
    hist = pl.DataFrame(
        [{"season": 2010, "unit": u, "measure": m, "mean": v, "seen": True, "league": 0.0}
         for u, v in (("a", 1.0), ("b", -1.0)) for m in matchups.CARD]
    )  # fmt: skip
    out = matchups.with_cards(g, hist, D.person)
    assert out["combo"][0] > 0
    assert np.isclose(out["combo"][0], -out["combo"][1])
