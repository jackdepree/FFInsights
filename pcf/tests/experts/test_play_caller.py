"""play-caller, on synthetic unit-seasons."""

import numpy as np
import polars as pl

from pcf.experts.play_caller import blitz as B
from pcf.experts.play_caller import data as D
from pcf.experts.play_caller import ladder as L
from pcf.experts.play_caller.rows import Table, fake_elsewhere


def _world(seed=0, seasons=range(2006, 2025), teams=20):
    """Defenses whose calls are all the coordinator's: coordinators move, head coaches too."""
    rng = np.random.default_rng(seed)
    m = len(D.MEASURES["def"])
    lean = {f"dc{i}": rng.normal(0, 1, m) for i in range(30)}
    staff, z = [], {}
    hc = [f"hc{i}" for i in range(teams)]
    dc = [f"dc{i}" for i in range(teams)]
    for s in seasons:
        order = rng.permutation(30)[:teams]
        heads = rng.permutation(30)
        for t in range(teams):
            if rng.random() < 0.4:
                dc[t] = next(f"dc{i}" for i in order if f"dc{i}" not in dc)
            if rng.random() < 0.3:
                hc[t] = next(f"hc{i}" for i in heads if f"hc{i}" not in hc)
            staff.append({"team": f"t{t}", "season": s, "hc": hc[t], "n_hc": 1, "oc": f"o{t}",
                          "dc": dc[t], "oc_changed": False, "dc_changed": False})  # fmt: skip
            z[(f"t{t}", s)] = lean[dc[t]] + rng.normal(0, 0.5, m)
    frame = pl.DataFrame(staff)
    return frame, z


def test_history_uses_only_earlier_seasons_when_walking():
    staff, z = _world()
    table = Table("def", staff, z, {})
    before = table.rows(True)
    later = {k: (v + 50 if k[1] >= 2015 else v) for k, v in z.items()}
    after = Table("def", staff, later, {}).rows(True)
    old = before.season < 2015
    assert old.any()
    np.testing.assert_allclose(before.hco[old], after.hco[old])
    np.testing.assert_allclose(before.hh[old], after.hh[old])


def test_the_coordinators_history_wins_when_the_calls_are_his():
    staff, z = _world()
    rows = Table("def", staff, z, {}).rows(False)
    rows = rows.take(rows.mask(own=False).any(1))
    share = L.shares(rows, "R1", draws=20, seed=1)
    assert share.side > 0.7


def test_a_forecast_ignores_the_season_being_forecast():
    staff, z = _world()
    rows = Table("def", staff, z, {}).rows(True)
    full = L.walk(rows, [2018], rungs=("R0", "R1"))
    scrambled = {k: (-v if k[1] == 2018 else v) for k, v in z.items()}
    other = L.walk(Table("def", staff, scrambled, {}).rows(True), [2018], rungs=("R0", "R1"))
    np.testing.assert_allclose(full.pred["R1"], other.pred["R1"])


def test_fake_men_never_bring_the_teams_own_seasons():
    staff, z = _world()
    table = Table("def", staff, z, {})
    rows = table.rows(False)
    drawn = fake_elsewhere(table, rows, walk=False)(rows, np.random.default_rng(3))
    mine = {k: v + 100 if k[0] == rows.team[0] else v for k, v in z.items()}
    other = Table("def", staff, mine, {})
    same = other.rows(False).replace(tau=rows.tau)  # the repeat is league-wide, so hold it still
    again = fake_elsewhere(other, same, walk=False)(same, np.random.default_rng(3))
    at = rows.team == rows.team[0]
    np.testing.assert_allclose(drawn.hco[at], again.hco[at])


def test_gain_interval_is_zero_for_equal_errors():
    err = np.arange(10, dtype=float) + 1
    gain, lo, hi = L.gain_interval(err, err, np.repeat(["a", "b"], 5), draws=50)
    assert (gain, lo, hi) == (0.0, 0.0, 0.0)


def test_blitz_card_keyed_to_the_coordinator_beats_the_team_when_he_owns_it():
    staff, z = _world()
    table = Table("def", staff, z, {})
    read = B.read(B.walk(B.table_rows(table), list(range(2015, 2025))))
    assert read["all"]["over_team"]["gain"] > 0
