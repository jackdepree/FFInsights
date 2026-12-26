"""game-simulator: the engine's bookkeeping on made-up plays, the leakage rules, and (with the local
data) the point-in-time checks on the built inputs."""

from pathlib import Path

import numpy as np
import polars as pl
import pytest

import pcf.composites.game_simulator as package
from pcf.composites.game_simulator import harness, ratings
from pcf.composites.game_simulator.engine import Options, Pool, simulate
from pcf.composites.game_simulator.measures import epa_home, game_stats, give_back
from pcf.composites.game_simulator.records import (
    FG,
    KICKOFF,
    PASS,
    PEN,
    PUNT,
    RUN,
    SCRIM,
    TWO,
    XP,
    ep_seasons,
    ep_table,
)
from pcf.validation.leakage import scan_code

c = pl.col


def made_up_records(n: int = 40_000, seed: int = 0) -> pl.DataFrame:
    """Random plays of every kind, in the records' columns: nonsense football, legal states."""
    rng = np.random.default_rng(seed)
    kind = rng.choice(
        [RUN, PASS, FG, PUNT, PEN, KICKOFF, XP, TWO],
        n,
        p=[0.3, 0.35, 0.04, 0.07, 0.07, 0.1, 0.06, 0.01],
    )
    scrim = np.isin(kind, SCRIM)
    down = np.where(scrim, rng.integers(1, 5, n), 0)
    yl = rng.integers(1, 100, n)
    togo = np.minimum(rng.integers(1, 15, n), yl)
    tov = scrim & (rng.random(n) < 0.03)
    change = tov | np.isin(kind, [PUNT, FG])
    y1 = rng.integers(1, 100, n)
    pts_off = np.where((kind == XP) & (rng.random(n) < 0.95), 1, 0)
    pts_off = np.where((kind == TWO) & (rng.random(n) < 0.5), 2, pts_off)
    pts_off = np.where((kind == FG) & (rng.random(n) < 0.8), 3, pts_off)
    pts_off = np.where(np.isin(kind, [RUN, PASS]) & ~tov & (rng.random(n) < 0.05), 6, pts_off)
    pts_def = np.where(tov & (rng.random(n) < 0.1), 6, 0)
    return pl.DataFrame(
        {
            "game_id": [f"g{i // 150}" for i in range(n)],
            "season": rng.integers(2006, 2015, n),
            "kind": kind,
            "half": rng.choice([1, 2], n),
            "clock": rng.integers(1, 1801, n),
            "off": rng.integers(0, 2, n),
            "down": down,
            "togo": np.where(scrim, togo, 0),
            "yl": np.where(kind == KICKOFF, 65, yl),
            "sd": rng.integers(-20, 21, n),
            "to_off": rng.integers(0, 4, n),
            "to_def": rng.integers(0, 4, n),
            "yards": np.where(np.isin(kind, [RUN, PASS]), rng.integers(-5, 30, n), 0),
            "tov": tov,
            "no_huddle": rng.random(n) < 0.1,
            "dt": rng.integers(0, 45, n),
            "pts_off": pts_off,
            "pts_def": pts_def,
            "flip": change | (kind == KICKOFF),
            "end": rng.random(n) < 0.02,
            "y1": y1,
            "d1": rng.integers(1, 5, n),
            "new": rng.random(n) < 0.3,
            "used_off": rng.random(n) < 0.02,
            "used_def": rng.random(n) < 0.02,
            "touchback": rng.random(n) < 0.3,
            "safety_kick": np.zeros(n, dtype=int),
            "ko_line": np.full(n, 35),
        }
    )


@pytest.fixture(scope="module")
def played():
    r = made_up_records()
    ep = ep_table(r, 2006, 2011)
    pool = Pool(r, 2015, ep, decay=0.4, late=True)
    tilt = np.random.default_rng(1).uniform(-0.2, 0.2, 500)
    return pool, ep, simulate(pool, tilt, seed=2, opts=Options(late_min=10))


def following(ev: pl.DataFrame) -> pl.DataFrame:
    k = ["sim", "half"]
    return ev.with_columns(
        **{f"n{x}": c(x).shift(-1).over(k) for x in ("clock", "off", "down", "kind")}
    )


def test_the_clock_and_halves(played):
    pool, _, ev = played
    e = following(ev)
    assert e.filter(c("nclock") > c("clock")).height == 0
    assert e.filter(c("nclock") != c("clock") - c("dt")).height == 0
    first = ev.group_by(["sim", "half"], maintain_order=True).first()
    assert first.filter(c("kind") != KICKOFF).height == 0
    start = pl.when(c("half") < 3).then(1800).otherwise(pool.ot_len)
    assert first.filter(c("clock") != start).height == 0
    both = first.filter(c("half") <= 2).group_by("sim").agg(c("off").n_unique())
    assert both.filter(c("off") != 2).height == 0


def test_score_and_possession(played):
    _, ep, ev = played
    e = following(ev)
    home = pl.when(c("off") == 0).then(c("pts_off")).otherwise(c("pts_def")).cast(pl.Int32)
    away = pl.when(c("off") == 0).then(c("pts_def")).otherwise(c("pts_off")).cast(pl.Int32)
    x = ev.with_columns(before=(home - away).cum_sum().over("sim") - (home - away))
    assert x.filter(c("sd") != c("before") * (1 - 2 * c("off").cast(pl.Int32))).height == 0
    scrim = c("kind").is_in(SCRIM) & (c("down") >= 1)
    plain = e.filter(scrim, c("noff").is_not_null(), c("pts_off") == 0, c("pts_def") == 0)
    assert plain.filter((c("noff") != c("off")) != (c("flip") == 1)).height == 0
    assert plain.filter(c("flip") == 1, c("ndown") != 1).height == 0
    assert ev.filter(scrim, (c("down") > 4) | (c("yl") < 1) | (c("yl") > 99)).height == 0
    assert ev.filter(scrim, c("togo") > c("yl")).height == 0
    points = (
        pl.DataFrame({"sim": ev["sim"], "v": epa_home(ev, ep)}).group_by("sim").agg(c("v").sum())
    )
    margins = game_stats(ev)["margin"].to_numpy()
    assert np.allclose(points.sort("sim")["v"].to_numpy(), margins, atol=1e-6)


def test_overtime_exactly_when_tied(played):
    _, _, ev = played
    home = pl.when(c("off") == 0).then(c("pts_off")).otherwise(c("pts_def")).cast(pl.Int32)
    away = pl.when(c("off") == 0).then(c("pts_def")).otherwise(c("pts_off")).cast(pl.Int32)
    reg = ev.filter(c("half") <= 2).group_by("sim").agg((home - away).sum().alias("m"))
    ot = ev.filter(c("half") == 3)["sim"].unique()
    assert reg.filter((c("m") == 0) != c("sim").is_in(ot.implode())).height == 0


def test_same_seed_same_games_and_the_tilt_helps_the_home_side(played):
    pool, _, _ = played
    a = simulate(pool, np.zeros(200), seed=5)
    assert a.equals(simulate(pool, np.zeros(200), seed=5))
    up = game_stats(simulate(pool, np.full(2000, 0.4), seed=6))["margin"].mean()
    down = game_stats(simulate(pool, np.full(2000, -0.4), seed=6))["margin"].mean()
    assert up > down


def test_from_a_given_state(played):
    pool, _, _ = played
    start = {
        "half": 2, "clock": 100, "off": 0, "down": 4, "togo": 3, "yl": 20,
        "score": (21, 24), "timeouts": (1, 0),
    }  # fmt: skip
    ev = simulate(pool, np.zeros(50), seed=3, start=start)
    first = ev.group_by("sim", maintain_order=True).first()
    assert first.filter((c("half") != 2) | (c("clock") != 100) | (c("down") != 4)).height == 0
    assert first.filter(c("sd") != -3).height == 0


def test_the_pool_reads_only_earlier_seasons():
    r = made_up_records()
    ep = ep_table(r, 2006, 2011)
    later = r.with_columns(
        yards=pl.when(c("season") >= 2015).then(99).otherwise(c("yards")),
        dt=pl.when(c("season") >= 2015).then(1).otherwise(c("dt")),
    )
    a = simulate(Pool(r, 2015, ep), np.zeros(100), seed=4)
    assert a.equals(simulate(Pool(later, 2015, ep), np.zeros(100), seed=4))
    for season in range(2006, 2026):
        assert ep_seasons(season)[1] < season


def test_ratings_read_earlier_weeks_only():
    teams = ["A", "B", "C", "D"]
    games = pl.DataFrame(
        [
            (f"{s}_{w}_{h}", s, w, w, h, a)
            for s in (2014, 2015)
            for w, pairs in enumerate([[("A", "B"), ("C", "D")], [("A", "C"), ("B", "D")]], 1)
            for h, a in pairs
        ],
        schema=["game_id", "season", "week", "kickoff", "home_team", "away_team"],
        orient="row",
    )
    r = made_up_records(4000).with_columns(
        season=pl.when(c("game_id") < "g13").then(2014).otherwise(2015)
    )
    ids = games["game_id"].to_list()
    r = r.with_columns(game_id=pl.Series([ids[i % len(ids)] for i in range(r.height)]))
    r = r.with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int64))
    ep = ep_table(r, 2014, 2015)
    table = ratings.team_games(r, games, ep)
    assert set(table["team"]) == set(teams)
    before = ratings.surplus(table, games, 2015)
    spoiled = table.with_columns(
        **{
            x: pl.when((c("season") == 2015) & (c("week") == 2)).then(c(x) + 100).otherwise(c(x))
            for x, t in table.schema.items()
            if t.is_float()
        }
    )
    assert np.array_equal(before, ratings.surplus(spoiled, games, 2015))


def test_no_module_reads_files_but_store():
    folder = Path(package.__file__).parent
    for path in folder.glob("*.py"):
        if path.name == "store.py":
            continue
        assert scan_code(path.read_text(encoding="utf-8")) == ([], []), path.name


def test_specs_parse_and_the_keep_rule():
    cfg = harness.parse("late=10,decay=0.4,rate=shared:1,strip=elo:0.5,h1=240,deep=1,soft=1")
    assert (cfg.late, cfg.decay, cfg.rate, cfg.strip, cfg.h1, cfg.deep, cfg.soft) == (
        10, 0.4, 1.0, ("elo", 0.5), 240, True, True,
    )  # fmt: skip
    assert not harness.parse("A").tilt

    def result(clear, avg, scores=0.0):
        checks = {k: {"clear": 0.0, "avg": 1.0} for k in harness.CHECKS}
        checks["Scores"] = {"clear": scores, "avg": 1.0}
        return {"clear": clear, "avg": avg, "checks": checks}

    assert harness.keep(result(6, 2.0), result(7, 2.0))[0]
    assert harness.keep(result(7, 1.8), result(7, 2.0))[0]
    assert not harness.keep(result(7, 1.95), result(7, 2.0))[0]
    assert not harness.keep(result(5, 1.5, scores=1.0), result(7, 2.0))[0]


def test_give_back_is_zero_for_unrelated_halves():
    rng = np.random.default_rng(0)
    col = {k: rng.normal(size=40_000) for k in ("gap", "half_margin", "h2_home", "h2_away")}
    assert abs(give_back(col)["total"]) < 0.05
