"""qb-talent: the walk reads earlier seasons only, the resampled gain, the rating's no-leak inside
a game and its pull toward the data, the in-season choice, the market's fixed-effect slope and the
checks' code scan, on synthetic rows."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest

from pcf.experts.qb_talent import checks as Ch
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import inseason as I
from pcf.experts.qb_talent import rating as R
from pcf.experts.qb_talent import value as V

c = pl.col


def test_walk_ols_reads_earlier_seasons_only():
    rng = np.random.default_rng(0)
    tgt = np.repeat(np.arange(2010, 2016), 50)
    x = rng.normal(size=tgt.size)
    y = 2.0 * x + rng.normal(scale=0.1, size=tgt.size)
    w = np.ones(tgt.size)
    f = K.walk_ols(x, y, w, tgt)
    assert np.isnan(f[tgt == 2010]).all()  # no earlier season to fit on
    y2 = y.copy()
    y2[tgt == 2013] = rng.normal(size=50) * 100  # a season's own outcomes don't touch its forecasts
    f2 = K.walk_ols(x, y2, w, tgt)
    assert np.allclose(f[tgt <= 2013], f2[tgt <= 2013], equal_nan=True)
    assert not np.allclose(f[tgt == 2014], f2[tgt == 2014])
    assert f[tgt == 2015] == pytest.approx(2.0 * x[tgt == 2015], abs=0.05)
    b = K.walk_coefs(x, y, w, tgt)
    assert min(b) == 2011 and b[2015][0] == pytest.approx(2.0, abs=0.05)


def test_gain_and_its_interval_resample_qbs():
    rng = np.random.default_rng(1)
    ids = np.repeat(np.arange(80), 4)
    y = rng.normal(size=ids.size)
    w = np.ones(ids.size)
    base = np.zeros(ids.size)
    gd = K.gain(y, w, base, 0.5 * y, ids, draws=300)
    assert gd["gain"] == pytest.approx(0.75) and gd["lo"] <= gd["gain"] <= gd["hi"] and K.clear(gd)
    same = K.gain(y, w, base, base, ids, draws=50)
    assert same["gain"] == pytest.approx(0.0) and not K.clear(same)
    ps = K.per_season(y, w, base, 0.5 * y, np.repeat([2016, 2017], ids.size // 2))
    assert set(ps) == {2016, 2017} and all(v == pytest.approx(0.75) for v in ps.values())


def _games(rows):
    t0 = datetime(2016, 9, 11, 17, tzinfo=UTC)
    out = []
    for i, (game, q, d, n, e) in enumerate(rows):
        out.append({"season": 2016, "week": i + 1, "game_id": game, "id": q, "posteam": "A", "defteam": d,
                    "db": n, "epa_x": e, "kickoff": t0 + timedelta(days=7 * int(game[1:]))})  # fmt: skip
    return pl.DataFrame(out)


def test_rating_records_pre_game_values_before_any_update():
    g = _games([("g0", "q1", "D1", 30.0, 9.0), ("g0", "q2", "D2", 30.0, -9.0), ("g1", "q1", "D2", 30.0, 3.0)])
    a = R.arrays(g)
    _, pre, end = R.run(a, (0.0, 0.0, 0.0, 0.0), 0.01, 1.0, record=True)
    pre = pre.sort("game_id", "id")
    # both rows of the first game start at the prior, whatever the game's results
    assert pre.filter(c("game_id") == "g0")["pre_q"].to_list() == [0.0, 0.0]
    assert pre.filter(c("game_id") == "g0")["var_q"].to_list() == pytest.approx([0.01, 0.01])
    # the second game reads the first: q1 had +0.3 a dropback, so he is rated above 0, D2 allowed -0.3
    g1 = pre.filter(c("game_id") == "g1").row(0, named=True)
    assert g1["pre_q"] > 0 and g1["pre_d"] < 0 and g1["var_q"] < 0.01
    # changing the second game's result leaves its own pre-game values alone
    g2 = g.with_columns(epa_x=pl.when(c("game_id") == "g1").then(-30.0).otherwise(c("epa_x")))
    _, pre2, _ = R.run(R.arrays(g2), (0.0, 0.0, 0.0, 0.0), 0.01, 1.0, record=True)
    assert pre2.sort("game_id", "id")["pre_q"].to_list() == pytest.approx(pre["pre_q"].to_list())
    assert end[(2016, "q1")][0] != pytest.approx(g1["pre_q"])


def test_rating_drift_widens_the_talent_between_games():
    g = _games([("g0", "q1", "D1", 30.0, 3.0), ("g1", "q1", "D1", 30.0, 3.0)])
    _, a0, _ = R.run(R.arrays(g), (0.0, 0.0, 0.0, 0.0), 0.01, 1.0, record=True)
    _, a1, _ = R.run(R.arrays(g), (1e-3, 0.0, 0.0, 0.0), 0.01, 1.0, record=True)
    v0 = a0.filter(c("game_id") == "g1")["var_q"][0]
    v1 = a1.filter(c("game_id") == "g1")["var_q"][0]
    assert v1 == pytest.approx(v0 + 1e-3)


def test_choose_fits_on_earlier_seasons_and_keeps_the_simpler_on_ties():
    rng = np.random.default_rng(2)
    season = np.repeat(np.arange(2010, 2016), 60)
    a, b = rng.normal(size=season.size), rng.normal(size=season.size)
    y = a + rng.normal(scale=0.1, size=season.size)
    w = np.ones(season.size)
    fc, pick = I.choose({"a": a, "b": b, "a2": a}, y, w, season, ["a", "b", "a2"])
    assert set(pick.values()) == {"a"}  # "a2" ties with "a" and comes later
    assert np.isnan(fc[season == 2010]).all() and np.isfinite(fc[season == 2015]).all()


def test_market_slope_recovers_beta_beside_team_season_effects():
    rng = np.random.default_rng(3)
    teams = [f"T{i}" for i in range(16)]
    rows = []
    for season in (2018, 2019):
        strength = {t: rng.normal(scale=3) for t in teams}
        for g in range(120):
            h, a = rng.choice(teams, 2, replace=False)
            dh, da = rng.normal(scale=2), rng.normal(scale=2)
            exp_margin = 2.0 + strength[h] - strength[a] + 0.8 * (dh - da)
            gid = f"{season}_{g}"
            rows.append({"game_id": gid, "season": season, "team": h, "home": True, "delta": dh,
                         "spread": -exp_margin, "margin": exp_margin + rng.normal(scale=10)})  # fmt: skip
            rows.append({"game_id": gid, "season": season, "team": a, "home": False, "delta": da,
                         "spread": exp_margin, "margin": -exp_margin})  # fmt: skip
    tg = pl.DataFrame(rows)
    m = V.market(tg, "spread", (2018, 2019), draws=200)
    assert m["beta"] == pytest.approx(0.8, abs=1e-6) and m["lo"] <= 0.8 <= m["hi"] + 1e-9
    m2 = V.market(tg, "margin", (2018, 2019), draws=200)
    assert m2["lo"] < m2["beta"] < m2["hi"] and abs(m2["beta"] - 0.8) < 0.5


def test_code_scan_allows_only_named_reads():
    ok, msg = Ch.gateway_only()
    assert ok, msg


def test_backup_offset_and_replacement_read_earlier_seasons_only():
    # v2 (the CEO's spot-check, decision 0061, calls 43-44): season T's offset and replacement
    # level come from backup starts of seasons before T; season T's own rows never move them
    rows = []
    for season, miss, rate in ((2010, -0.10, -0.2), (2011, -0.05, -0.1), (2012, 9.0, 5.0)):
        for _ in range(25):
            for bstart, y, e in ((True, miss, rate * 30), (False, 1.0, 30.0)):
                rows.append(
                    {"season": season, "bstart": bstart, "y": y, "r2": 0.0, "epa_x": e, "db": 30.0}
                )
    sb = pl.DataFrame(rows)
    off = V.backup_offsets(sb, [2010, 2011, 2012, 2013], first=2010)
    assert off[2010] == 0.0  # nothing earlier: no offset
    assert off[2011] == pytest.approx(-0.10) and off[2012] == pytest.approx(-0.075)
    assert off[2013] == pytest.approx((-0.10 - 0.05 + 9.0) / 3)  # 2012 counts only from 2013
    rp = V.averaged_replacement(sb, [2010, 2012], first=2010)
    assert np.isnan(rp[2010])
    assert rp[2012] == pytest.approx(-0.15)  # backups only, dropback-weighted


def test_carry_share_reads_earlier_games_only():
    from pcf.experts.qb_talent import share as S

    n = 12
    g = pl.DataFrame({
        "id": ["a"] * n, "season": [2020] * n, "week": list(range(1, n + 1)),
        "carries": [5.0] * n, "chances": [40.0] * n,
    })
    r = S.carry_share_before(g)
    assert r["carry_share"][:4].is_null().all()  # under 4 games behind: no share
    assert r["carry_share"][4] == pytest.approx(5 / 40) and r["games_behind"][4] == 4
    g2 = g.with_columns(carries=pl.when(c("week") == 8).then(40.0).otherwise(c("carries")))
    r2 = S.carry_share_before(g2)
    assert r2["carry_share"][7] == pytest.approx(r["carry_share"][7])  # his own game doesn't count in his row
    assert r2["carry_share"][8] > r["carry_share"][8]  # but the next row sees it
    # a season boundary and a second QB do not mix
    g3 = pl.concat([g, g.with_columns(id=pl.lit("b"), carries=1.0)])
    r3 = S.carry_share_before(g3).filter(c("id") == "b")
    assert r3["carry_share"][6] == pytest.approx(1 / 40)
