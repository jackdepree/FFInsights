"""player-style: the sort (a trait that follows the player passes, a team trait does not), the shrunk
rate (pulls toward the mean by sample, interval brackets the truth), the shuffle, the walk."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.player_style import cells as C
from pcf.experts.player_style import ladder as L
from pcf.experts.player_style import shrink as S
from pcf.experts.player_style import target as T

c = pl.col
SEASONS = range(2012, 2022)
N = 150


def _world(seed: int = 0, follows: bool = True):
    """QBs with a true scramble rate that follows them (or is the team's); 8 teams; 20% move a year."""
    rng = np.random.default_rng(seed)
    true = np.clip(rng.normal(0.06, 0.03, N), 0.005, 0.3)
    team_eff = rng.normal(0, 0.03, 8)
    team = rng.integers(0, 8, N)
    rows, halves = [], []
    for s in SEASONS:
        team = np.where(rng.random(N) < 0.2, rng.integers(0, 8, N), team)
        for i in range(N):
            p = true[i] if follows else np.clip(0.06 + team_eff[team[i]], 0.005, 0.3)
            db = [int(rng.integers(150, 600)) // 2, int(rng.integers(150, 600)) // 2]
            sc = [rng.binomial(d, p) for d in db]
            for h, (d, k) in enumerate(zip(db, sc, strict=True)):
                halves.append({"gsis_id": f"p{i}", "season": s, "half": h, "scrambles": float(k), "dropbacks": float(d)})
            rows.append({"gsis_id": f"p{i}", "season": s, "team": f"T{team[i]}", "group": "QB", "role": "none",
                         "scrambles": float(sum(sc)), "dropbacks": float(sum(db))})
    return pl.DataFrame(rows).with_columns(c("season").cast(pl.Int32)), pl.DataFrame(halves).with_columns(c("season").cast(pl.Int32)), true


def test_follows_passes_for_a_player_trait_and_fails_for_a_team_trait(monkeypatch):
    for follow, want in ((True, True), (False, False)):
        s, _, _ = _world(1, follow)
        rows = s.select("gsis_id", "season", "team", "role", rate=c("scrambles") / c("dropbacks"), den="dropbacks")
        v = C.follows(C.pairs(rows))
        assert v["follows"] is want
        assert v["movers"] >= C.MIN_MOVERS


def test_pairs_centre_by_season_and_mark_movers():
    s, _, _ = _world(2)
    rows = s.select("gsis_id", "season", "team", "role", rate=c("scrambles") / c("dropbacks"), den="dropbacks")
    p = C.pairs(rows)
    assert abs(p.filter(c("season") == 2015)["rate"].mean()) < 1e-9
    assert p["moved"].sum() > 0


def test_shrunk_rate_pulls_toward_the_mean_and_the_interval_brackets_the_truth(monkeypatch):
    s, h, true = _world(3)
    monkeypatch.setitem(S.MEASURES, "qb_scramble", ("scrambles", "dropbacks", ["QB"], "dropbacks", 100, False))
    monkeypatch.setitem(C.MEASURES, "qb_scramble", S.MEASURES["qb_scramble"])
    t = S.cell_table(s, h, "qb_scramble", "QB", 0.5, range(2016, 2022))
    assert t["k"].min() > 0 and t["reliability"].is_between(0, 1).all()
    # shrunk is closer to the group mean than the raw rate, on average
    dev_raw = (t["rate"] - t["mu"]).abs().mean()
    dev_shr = (t["shrunk"] - t["mu"]).abs().mean()
    assert dev_shr < dev_raw
    # the 80% interval holds the true rate in most rows
    tt = t.with_columns(true=pl.Series([true[int(x[1:])] for x in t["gsis_id"]]))
    cover = ((tt["true"] >= tt["shrunk_lo"]) & (tt["true"] <= tt["shrunk_hi"])).mean()
    assert 0.6 < cover < 0.98
    # shrinking forecasts the true rate better than the raw rate
    assert ((tt["shrunk"] - tt["true"]) ** 2).mean() < ((tt["rate"] - tt["true"]) ** 2).mean()


def test_one_season_uses_only_the_current_season():
    s, h, _ = _world(4)
    one = S.cell_table(s, h, "qb_scramble", "QB", 0.0, range(2018, 2020))
    three = S.cell_table(s, h, "qb_scramble", "QB", 0.5, range(2018, 2020))
    j = one.join(three, on=["gsis_id", "season"], suffix="_3")
    assert (j["shrunk"] != j["shrunk_3"]).any()
    assert np.allclose(j["rate"], j["rate_3"])


def test_walk_rows_use_only_earlier_seasons():
    """Changing a later season's data leaves every earlier season's table row unchanged (rule e)."""
    s, h, _ = _world(5)
    a = S.cell_table(s, h, "qb_scramble", "QB", 0.5, range(2013, 2018))
    s2 = s.with_columns(scrambles=pl.when(c("season") >= 2018).then(c("scrambles") * 3).otherwise(c("scrambles")))
    h2 = h.with_columns(scrambles=pl.when(c("season") >= 2018).then(c("scrambles") * 3).otherwise(c("scrambles")))
    b = S.cell_table(s2, h2, "qb_scramble", "QB", 0.5, range(2013, 2018))
    assert np.allclose(a.sort("gsis_id", "season")["shrunk"], b.sort("gsis_id", "season")["shrunk"], atol=1e-12)


def test_shuffled_ids_keeps_each_players_rows_together_and_stays_within_group_season():
    t = pl.DataFrame({"gsis_id": [f"p{i}" for i in range(6)] * 2, "season": [2020] * 12, "group": ["WR"] * 12,
                      "measure": ["a"] * 6 + ["b"] * 6, "shrunk_c": list(range(12))}).with_columns(c("season").cast(pl.Int32))
    sh = L.shuffled_ids(t, 1)
    assert sh.height == t.height
    a = sh.filter(c("measure") == "a").sort("gsis_id")
    b = sh.filter(c("measure") == "b").sort("gsis_id")
    assert (a["shrunk_c"] + 6 == b["shrunk_c"]).all()  # a player's two measures stayed together
    assert sorted(sh["gsis_id"].unique().to_list()) == sorted(t["gsis_id"].unique().to_list())


def test_permutation_stays_within_season():
    seasons = np.array([1] * 5 + [2] * 5)
    o = T.permutation(seasons, 0)
    assert sorted(o[:5]) == list(range(5)) and sorted(o[5:]) == list(range(5, 10))


def test_walk_trains_only_on_earlier_pairs():
    rng = np.random.default_rng(0)
    n = 400
    p = pl.DataFrame({"gsis_id": [f"p{i}" for i in range(n)], "group": ["WR"] * n, "y_t": rng.integers(2018, 2024, n).astype(np.int32),
                      "moved": rng.random(n) < 0.3, "eff_c": rng.normal(size=n), **{k: rng.normal(size=n) for k in (*T.TCOLS, *T.ZCOLS)}})
    p = p.with_columns(y=0.5 * c("eff_c") + pl.Series(rng.normal(size=n)))
    out = T.walk(p, L.no_table_designs(p), [2021, 2022])
    assert set(out["y_t"].unique().to_list()) == {2021, 2022}
    assert out.height == p.filter(c("y_t").is_in([2021, 2022])).height
    g = T.gains(out, "base", "base", draws=50)
    assert abs(g["gain"]) < 1e-9
