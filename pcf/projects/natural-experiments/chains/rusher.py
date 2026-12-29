"""Test 1b (RULES.md, I1722): the defense's top hitter on the field or off, as a lever on hits."""

from collections import Counter

import numpy as np
import pandas as pd
from common import Z90, controls, demean, pbp, throws


def top_hitter() -> dict:
    """(game, defense) -> the man with most hits and sacks in that season's other games."""
    ids = ["qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id"]
    d = pbp((2022, 2023, 2024), ["defteam", *ids])
    long = d.melt(["season", "game_id", "defteam"], ids).dropna(subset=["value"])
    out = {}
    for _, x in long.groupby(["season", "defteam"]):
        whole = Counter(x.value)
        for game, y in x.groupby("game_id"):
            rest = whole - Counter(y.value)
            if rest:
                out[game, y.defteam.iloc[0]] = max(sorted(rest), key=rest.get)
    return out


def slope(x, y, clusters):
    """OLS of y on x (first column read), with a game-clustered standard error."""
    bread = np.linalg.pinv(x.T @ x)
    beta = bread @ (x.T @ y)
    u = y - x @ beta
    scores = np.zeros((clusters.max() + 1, x.shape[1]))
    np.add.at(scores, clusters, x * u[:, None])
    cov = bread @ (scores.T @ scores) @ bread
    return beta[0], np.sqrt(cov[0, 0])


def main():
    d = throws()
    top = top_hitter()
    man = pd.Series([top.get((g, t)) for g, t in zip(d.game_id, d.defteam, strict=True)])
    keep = man.notna() & d.defense_players.notna()
    d, man = d[keep].reset_index(drop=True), man[keep].reset_index(drop=True)
    z = np.array([m in s for m, s in zip(man, d.defense_players, strict=True)], float)
    groups = pd.factorize(d.game_id + d.defteam)[0]
    games = pd.factorize(d.game_id)[0]
    c = controls(d)
    x = demean(np.column_stack([z, c]), groups)
    hit = demean(d.qb_hit.to_numpy(float)[:, None], groups)[:, 0]
    pi, se = slope(x, hit, games)
    print(f"on the field {z.mean():.1%} of throws; hit rate on minus off {pi:+.4f} (SE {se:.4f})")
    rng = np.random.default_rng(5)
    base = np.argsort(groups, kind="stable")
    found = 0
    for _ in range(200):
        fake = np.empty(len(z))
        fake[np.lexsort((rng.random(len(z)), groups))] = z[base]
        y = d.epa.to_numpy() - 0.30 * pi * fake
        xf = demean(np.column_stack([fake, c]), groups)
        b, s = slope(xf, demean(y[:, None], groups)[:, 0], games)
        found += b < -Z90 * s
    print(f"planted -0.30 EPA a hit ({-0.30 * pi:+.4f} a throw): found {found / 200:.0%}")
    print(f"reduced-form standard error about {s:.4f} EPA a throw")
    if found / 200 >= 0.6:
        b, s = slope(x, demean(d.epa.to_numpy()[:, None], groups)[:, 0], games)
        print(f"OPENED: on minus off {b:+.4f} EPA (SE {s:.4f}), per hit {b / pi:+.2f}")
    else:
        print("can't see it: not opened")


if __name__ == "__main__":
    main()
