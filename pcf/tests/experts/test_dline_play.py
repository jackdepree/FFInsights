"""dline-play: the habits and windows read only games known before the kickoff, the defense's
adjustment takes the opponent's habit out, the expert's bar shuffles only the defense's columns
(and finds signal only where there is some), and the checks' code scan, on synthetic rows."""

# ruff: noqa: E501

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl

from pcf.experts.dline_play import checks as Ch
from pcf.experts.dline_play import common as K
from pcf.experts.dline_play import frame as F

c = pl.col


def _league(weeks: int = 10, lag_days: float = 1.0) -> pl.DataFrame:
    """Four teams in a round robin; each row is one offense against one defense."""
    t0 = datetime(2019, 9, 8, 17, tzinfo=UTC)
    rows = []
    pairs = [(("A", "B"), ("C", "D")), (("A", "C"), ("B", "D")), (("A", "D"), ("B", "C"))]
    for wk in range(weeks):
        k = t0 + timedelta(days=7 * wk)
        for a, b in pairs[wk % 3]:
            gid = f"g{wk}{a}{b}"
            for off, dft in ((a, b), (b, a)):
                rows.append(
                    {
                        "game_id": gid,
                        "team": off,
                        "dft": dft,
                        "kickoff": k,
                        "known": k + timedelta(days=lag_days),
                        "res": 0.0,
                        "n": 10.0,
                    }
                )
    return pl.DataFrame(rows)


def test_habit_and_window_read_only_known_earlier_games():
    g = _league().with_columns(res=pl.when(c("team") == "A").then(5.0).otherwise(0.0))
    h = F._habit(g, "team", "res", "n", "known", 1e-9, "hab")
    first = h.filter(c("game_id").str.starts_with("g0"))
    assert (first["hab"] == 0).all()  # nothing known before the first week
    later = h.filter(c("team") == "A", ~c("game_id").str.starts_with("g0"))
    assert np.allclose(later["hab"].to_numpy(), 0.5)  # 5 a game over 10 dropbacks
    # changing the last week's results never moves its own or earlier windows
    last = h["kickoff"].max()
    g2 = g.with_columns(res=pl.when(c("kickoff") == last).then(999.0).otherwise(c("res")))
    w1 = F._window(g, "dft", "res", "n", "known", "d").sort("game_id", "team")
    w2 = F._window(g2, "dft", "res", "n", "known", "d").sort("game_id", "team")
    assert np.allclose(w1["d_x8"].fill_null(0).to_numpy(), w2["d_x8"].fill_null(0).to_numpy())
    assert (w1.drop_nulls("d_known_max").select(c("d_known_max") < c("kickoff")).to_series()).all()


def test_defense_adjustment_takes_the_offense_out():
    # offense A gives up 5 sacks and hits a game, every defense is average: A's opponents' raw windows
    # carry A's leak, the adjusted ones (less A's habit known before each game) carry much less
    g = _league(weeks=12).with_columns(res=pl.when(c("team") == "A").then(5.0).otherwise(0.0))
    g = F._habit(g, "team", "res", "n", "known", 1e-9, "oh")
    g = g.with_columns(da=c("res") - c("n") * c("oh"))
    raw = F._window(g, "dft", "res", "n", "known", "r")
    adj = F._window(g, "dft", "da", "n", "known", "a")
    last = g["kickoff"].max()
    rr = raw.filter(c("kickoff") == last, c("dft") != "A")["r_x8"].abs().sum()
    aa = adj.filter(c("kickoff") == last, c("dft") != "A")["a_x8"].abs().sum()
    assert rr > 0 and aa < 0.2 * rr


def test_bar_shuffles_only_the_defense_and_finds_signal_only_where_there_is_some():
    rng = np.random.default_rng(3)
    n_s, per = 6, 400
    season = np.repeat(np.arange(2015, 2015 + n_s), per)
    wk = np.array([f"{s}-{i % 16}" for s, i in zip(season, np.arange(season.size), strict=True)])
    off, dft, noise = (
        rng.normal(size=season.size),
        rng.normal(size=season.size),
        rng.normal(size=season.size),
    )
    ts = np.array([f"T{i % 32}{s}" for s, i in zip(season, np.arange(season.size), strict=True)])
    base = pl.DataFrame(
        {
            "season": season,
            "wk": wk,
            "ts_id": ts,
            "w": np.ones(season.size),
            "off": off,
            "dft": dft,
            "junk": noise,
        }
    )
    out = K.Report("test_bar")
    real = base.with_columns(y=pl.Series(1.0 * off + 0.5 * dft + rng.normal(size=season.size)))
    r = K.bar(
        out,
        real,
        ["off"],
        ["dft"],
        "y",
        "w",
        "defense",
        tuple(range(2017, 2015 + n_s)),
        "t",
        "h",
        n=5,
    )
    assert r["counts"] and r["gain"] > 0.05
    null = base.with_columns(y=pl.Series(1.0 * off + rng.normal(size=season.size)))
    r0 = K.bar(
        out,
        null,
        ["off"],
        ["junk"],
        "y",
        "w",
        "junk",
        tuple(range(2017, 2015 + n_s)),
        "t",
        "h",
        n=5,
    )
    assert not r0["counts"]
    K.GAINS.clear()


def test_code_scan_passes():
    ok, msg = Ch.gateway_only()
    assert ok, msg


def test_ceo_window_leaves_out_the_games_against_this_front():
    # front B stuffs everyone (+5 a game against it); offense A leaks +3 a game against anyone. The
    # CEO's form: A's allowed rate from its games not against B is 0.3 a play, so B's effect is 0.5
    # a play whoever it played, and a neutral front's effect is 0 even after playing A
    from pcf.experts.dline_play import ceo as CE

    g = _league(weeks=12).with_columns(
        res=pl.when(c("dft") == "B").then(5.0).otherwise(0.0)
        + pl.when(c("team") == "A").then(3.0).otherwise(0.0)
    )
    out = CE.ceo_window(g, "res", "n", "known", "x")
    last = out.filter(c("kickoff") == out["kickoff"].max())
    b = last.filter(c("dft") == "B")
    assert np.allclose(b["d_ceo_x"].to_numpy(), 0.5)
    # (the other fronts' opponents carry B's +5 in their allowed rates: one step, as the CEO's form)
    # with A's leak alone, a front that played A has a raw window above 0 but an effect of 0
    g2 = _league(weeks=12).with_columns(res=pl.when(c("team") == "A").then(3.0).otherwise(0.0))
    o2 = CE.ceo_window(g2, "res", "n", "known", "x")
    assert np.allclose(o2.filter(c("kickoff") == o2["kickoff"].max())["d_ceo_x"].to_numpy(), 0.0)
    # the next opponent's allowed rate leaves out its games against this front
    l2 = o2.filter(c("kickoff") == o2["kickoff"].max())
    assert np.allclose(l2.filter(c("team") == "A")["o_ceo_x"].to_numpy(), 0.3)
    # in the first league A's games against B count for any other front (A plays D last: B's +5 and C's 0)
    assert np.allclose(last.filter(c("team") == "A")["o_ceo_x"].to_numpy(), 0.55)
    # nothing known before the first week
    first = out.filter(c("kickoff") == out["kickoff"].min())
    assert (first["d_ceo_n_x"] == 0).all()
