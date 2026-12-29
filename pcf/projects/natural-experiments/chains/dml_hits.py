"""Test 1c (RULES.md, I1721): the chances without a hit from boosted trees, cross-fitted by game,
combined by the efficient score (after Farbmacher, Huber, Lafférs, Langen and Spindler, 2022)."""

import numpy as np
import pandas as pd
from common import STATES, Z90, Chain, controls, split, throws
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor


def elsewhere(d, who: str, col: pd.Series) -> pd.Series:
    """A player's or defense's rate in the same season's other games."""
    keys = [d.season_x, d[who]]
    total, n = col.groupby(keys).transform("sum"), col.groupby(keys).transform("count")
    here = [*keys, d.game_id]
    return (total - col.groupby(here).transform("sum")) / (n - col.groupby(here).transform("count"))


def main():
    d = throws()
    d["season_x"] = d.game_id.str[:4].astype(int)
    hit = d.qb_hit.to_numpy(float)
    state, y = d.state.to_numpy(), d.epa.to_numpy()
    feats = d[
        [
            "down", "ydstogo", "yardline_100", "qtr", "score_differential", "shotgun",
            "number_of_pass_rushers", "n_blitzers", "defenders_in_box", "time_to_throw",
            "half_seconds_remaining", "season_x",
        ]
    ].astype(float)
    bad = 1 - d.is_catchable_ball.astype(float)
    worthy = d.is_interception_worthy.astype(float)
    for who, col, name in (
        ("passer_player_id", d.qb_hit, "qb_hit_rate"),
        ("defteam", d.qb_hit, "def_hit_rate"),
        ("passer_player_id", bad, "qb_bad"),
        ("passer_player_id", worthy, "qb_worthy"),
        ("defteam", worthy, "def_worthy"),
    ):
        feats[name] = elsewhere(d, who, col.astype(float))
    fold = pd.factorize(d.game_id)[0] % 5
    n, ns = len(d), len(STATES)
    e, m_y, m_s = np.zeros(n), np.zeros(n), np.zeros((n, ns))
    args = {"max_iter": 80, "learning_rate": 0.05, "max_leaf_nodes": 15, "min_samples_leaf": 200,
            "early_stopping": False, "random_state": 0}
    for f in range(5):
        train, test = fold != f, fold == f
        clean = train & (hit == 0)
        model = HistGradientBoostingClassifier(**args).fit(feats[train], hit[train])
        e[test] = model.predict_proba(feats[test])[:, 1]
        states = HistGradientBoostingClassifier(**args).fit(feats[clean], state[clean])
        m_s[np.ix_(test, states.classes_)] = states.predict_proba(feats[test])
        reg = HistGradientBoostingRegressor(**args).fit(feats[clean], y[clean])
        m_y[test] = reg.predict(feats[test])
        print("fold", f, "done", flush=True)
    e = np.clip(e, 0.005, 0.5)
    odds = (1 - hit) * e / (1 - e)
    s = np.eye(ns)[state]
    score_s = hit[:, None] * m_s + odds[:, None] * (s - m_s)
    score_y = hit * m_y + odds * (y - m_y)
    game = pd.factorize(d.game_id)[0]
    # state values from the within-game regression (main reading)
    chain = Chain(d, hit, controls(d), state, y)
    g = chain.gram.sum(0)
    idx = [*range(chain.nx), *range(chain.nx + 1, chain.nx + ns)]
    beta = np.linalg.lstsq(g[np.ix_(idx, idx)], g[idx, chain.nx + ns], rcond=None)[0]
    v = np.concatenate([[0.0], beta[chain.nx :]])

    def read(w):
        wr = w[game]
        n1 = wr @ hit
        p1 = wr @ (hit[:, None] * s) / n1
        p0 = wr @ score_s / n1
        out = split(p1, p0, v)
        out["total"] = wr @ (hit * y) / n1 - wr @ score_y / n1
        out["rest"] = out["total"] - sum(out[k] for k in ("away", "depth", "decision", "throw"))
        return out

    ng = game.max() + 1
    point = read(np.ones(ng))
    rng = np.random.default_rng(1)
    b = pd.DataFrame(
        [read(np.bincount(rng.integers(0, ng, ng), minlength=ng).astype(float)) for _ in range(400)]
    )
    print(f"hit chance: {e[hit == 1].mean():.3f} on hit throws, {e[hit == 0].mean():.3f} on others")
    for k in ("total", "away", "depth", "decision", "throw", "rest"):
        print(f"{k:9s} {point[k]:+.4f} (+/- {Z90 * b[k].std():.4f})")
    pd.DataFrame([point]).to_csv("dml.csv", index=False)


if __name__ == "__main__":
    main()
