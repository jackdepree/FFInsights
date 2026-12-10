"""roles-archetypes v2: the gate, the ladder's contract, the whose-is-it recovery, and the pre-registered rule."""

# ruff: noqa: E501, E702, E731, I001, UP037
import numpy as np
import polars as pl

from pcf.experts.roles_archetypes_v2 import data as D
from pcf.experts.roles_archetypes_v2 import embed as E
from pcf.experts.roles_archetypes_v2 import evaluate as V
from pcf.experts.roles_archetypes_v2 import whose as W


def _rates(n=600, seed=0):
    rng = np.random.default_rng(seed)
    z = rng.gamma(2.0, 1.0, size=(n, 3))
    load = np.abs(rng.normal(size=(3, 10)))
    X = z @ load + rng.gamma(1.0, 0.1, size=(n, 10))
    return X


def test_scale_never_centres_and_caps():
    X = _rates()
    sc = E.Scale(X)
    Y = sc(X)
    assert (Y >= 0).all() and Y.min() == 0 or Y.min() >= 0
    assert Y.mean() > 0.5  # not centred: zero stays zero


def test_rungs_give_k_codes_and_nmf_is_non_negative():
    X = E.Scale(_rates()).__call__(_rates())
    for r in (E.fit_pca(X, k=3), E.fit_nmf(X, k=3), E.fit_ae(X, k=3, epochs=200)):
        assert r.f(X).shape == (len(X), 3)
    assert (E.fit_nmf(X, k=3).f(X) >= 0).all()
    assert (E.fit_ae(X, k=3, epochs=200).f(X) >= 0).all()  # the ReLU gate


def test_gate_zero_when_nothing_a_code_reads_can_happen():
    X = E.Scale(_rates()).__call__(_rates())
    r = E.fit_pca(X, k=3)
    Z = r.f(X)
    W_ = E.gate_weights(X, Z)
    expo = np.ones_like(X)
    assert np.allclose(E.applies(expo, W_)[:, W_.sum(0) > 0], 1.0)
    assert np.allclose(E.applies(np.zeros_like(X), W_), 0.0)


def test_value_is_zero_below_the_gate_and_centred_above():
    X = E.Scale(_rates()).__call__(_rates())
    sc = E.Scale(_rates())
    expo = np.ones_like(X)
    expo[:100, :] = 0.0  # nothing can happen to the first 100 players
    p = E.freeze(E.fit_pca(X, k=3), sc, X, expo)
    Z, A, Vv = p.place(_rates(), expo)
    assert (Vv[:100] == 0).all() and (A[:100] == 0).all()
    on = A[:, 0] >= E.APPLIES_AT
    assert abs(Vv[on, 0].mean()) < 1e-6  # centred on the players it applies to


def test_exposure_shrinks_toward_zero():
    df = pl.DataFrame({k: [0.0] for k in ("snaps", "db_snaps", "run_snaps", "third_snaps", "heavy_snaps", "sub_snaps", "dropbacks", "scrambles", "sacks", "q_air",
                                          "q_deep", "ints", "targets", "r_air", "rec_yds", "carries", "short", "goal", "rush_yds", "run_tk", "run_stop", "pass_tk",
                                          "pass_tk_yds", "pressure", "pds", "pfr_tgt", "picks", "tackles", "snaps2", "xp_pos", "xp_neg", "sub_pos", "sub_neg")})
    big = df.with_columns(snaps=pl.lit(1000.0), db_snaps=pl.lit(600.0), run_snaps=pl.lit(400.0), targets=pl.lit(100.0), r_air=pl.lit(800.0), snaps2=pl.lit(1000.0))
    small = df.with_columns(snaps=pl.lit(1000.0), db_snaps=pl.lit(600.0), run_snaps=pl.lit(400.0), targets=pl.lit(2.0), r_air=pl.lit(16.0), snaps2=pl.lit(1000.0))
    a, b = D._rates(big), D._rates(small)
    assert a["air yards caught at"][0] > b["air yards caught at"][0] > 0  # the same 8 yards a target, fewer events
    assert a["e_targets"][0] > b["e_targets"][0]
    assert b["dropbacks"][0] == 0.0  # no exposure, zero


def test_akm_recovers_player_and_team_shares():
    rng = np.random.default_rng(1)
    n_p, n_t = 400, 20
    a = rng.normal(0, 1, n_p)
    b = rng.normal(0, 0.5, n_t * 4)
    rows = []
    for i in range(n_p):
        t0 = rng.integers(0, n_t)
        for s in range(4):
            t = t0 if rng.random() < 0.6 else rng.integers(0, n_t)  # movers identify the team's part
            rows.append((i, f"T{t}_{s}", a[i] + b[t * 4 + s] + rng.normal(0, 0.7), a[i] + b[t * 4 + s] + rng.normal(0, 1.0), a[i] + b[t * 4 + s] + rng.normal(0, 1.0)))
    pid = np.array([r[0] for r in rows]); ts = np.array([r[1] for r in rows])
    y = np.array([r[2] for r in rows]); ya = np.array([r[3] for r in rows]); yb = np.array([r[4] for r in rows])
    sh = W.shares(pid, ts, y, ya, yb)
    assert 0.5 < sh["player"] < 1.2
    assert -0.1 < sh["team"] < 0.5


def test_eb_parts_shrink_thin_players_more():
    rng = np.random.default_rng(2)
    pid = np.array([0] * 1 + [1] * 8)
    ts = np.array([f"T{i}" for i in range(9)])
    y = np.array([2.0] + [2.0] * 8) + rng.normal(0, 0.01, 9)
    eb = W.eb_parts(pid, ts, y - y.mean() + 0.0, 1.0, 0.01, 1.0)
    assert eb["player_sd"][0] > eb["player_sd"][1]  # one row: a wider interval


def test_match_share_is_stayers_minus_movers():
    rng = np.random.default_rng(3)
    x = rng.normal(size=400)
    moved = np.arange(400) < 100
    nxt = np.where(moved, 0.3 * x + rng.normal(size=400), 0.9 * x + 0.2 * rng.normal(size=400))
    m = W.match_share(pl.DataFrame({"x": x, "x_next": nxt, "moved": moved}))
    assert m["stayers"] > m["movers"] and m["match"] > 0.4


def test_pre_registered_ladder_rule_and_tie_goes_to_the_simpler():
    lo = {"active": 8, "H": 0.50, "F": 0.62}
    assert not V.beats({"active": 8, "H": 0.52, "F": 0.62}, lo)  # a tie in halves repeat
    assert not V.beats({"active": 8, "H": 0.60, "F": 0.37}, lo)  # better repeat, many fewer follow movers
    assert V.beats({"active": 8, "H": 0.54, "F": 0.62}, lo)
