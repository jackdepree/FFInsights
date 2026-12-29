"""Test 1's plants (RULES.md): the hit flag is shuffled, then a known effect is put in.

Nothing here reads how real hits go with any outcome.
"""

import numpy as np
import pandas as pd
from common import Chain, Z90, boot, controls, throws

DRAWS = 200
WORLDS = {"throw world": (-0.15, -0.05), "decision world": (-0.08, -0.15), "nothing": (0.0, 0.0)}
# (throw, decision) in EPA per hit


def donors(d):
    """EPA and states of real throws by (depth, decision, throw), to redraw changed throws."""
    return {s: g.index.to_numpy() for s, g in d.groupby("state")}


def main():
    d = throws()
    ctrl = controls(d)
    epa, state = d.epa.to_numpy(), d.state.to_numpy()
    hit = d.qb_hit.to_numpy(float)
    groups = pd.factorize(d.game_id + "|" + d.passer_player_id)[0]
    pool = donors(d)
    means = d.groupby("state").epa.mean()
    real = state > 0
    depth, dec, bad = (state - 1) // 4, ((state - 1) // 2) % 2, (state - 1) % 2
    # what one flip is worth, weighted over the throws that can be flipped
    ok = real & (dec == 0) & (bad == 0)
    free = real & (dec == 0)
    n_depth = np.bincount(depth[free], minlength=4)
    w = n_depth / n_depth.sum()
    worth_c = sum(w[a] * (means[1 + a * 4 + 1] - means[1 + a * 4]) for a in range(4))
    # a bad decision against a sound one at the same depth, catchable or not
    worth_d = sum(
        w[a] * (epa[real & (dec == 1) & (depth == a)].mean() - epa[free & (depth == a)].mean())
        for a in range(4)
    )
    print(f"one more bad throw costs {worth_c:.2f} EPA, one more bad decision {worth_d:.2f}")
    rows = []
    for name, (t_c, t_d) in WORLDS.items():
        rng = np.random.default_rng(7)
        for i in range(DRAWS):
            key = rng.random(len(d))
            order = np.lexsort((key, groups))
            src = np.lexsort((np.arange(len(d)), groups))
            fake = np.empty(len(d))
            fake[order] = hit[src]
            s, y = state.copy(), epa.copy()
            # decisions change any sound decision (so catch rates given the decision stay),
            # then throws change catchable ones among the rest
            r_d = t_d / worth_d / free[fake == 1].mean()
            flip_d = (fake == 1) & free & (rng.random(len(d)) < r_d)
            r_c = t_c / worth_c / (ok & ~flip_d)[fake == 1].mean()
            flip_c = (fake == 1) & ok & ~flip_d & (rng.random(len(d)) < r_c)
            for a in range(4):
                for mask, cells in (
                    (flip_c & (depth == a), [1 + a * 4 + 1]),
                    (flip_d & (depth == a), [1 + a * 4 + 2, 1 + a * 4 + 3]),
                ):
                    if mask.any():
                        take = rng.choice(np.concatenate([pool[c] for c in cells]), mask.sum())
                        s[mask], y[mask] = state[take], epa[take]
            model = Chain(d, fake, ctrl, s, y)
            point = model.fit()
            b = boot(model, draws=80, seed=i)
            diff = point["throw"] - point["decision"]  # parts in EPA; harm is minus
            half = Z90 * (b["throw"] - b["decision"]).std()
            rows.append(
                {
                    "world": name,
                    "total": point["total"],
                    "throw": point["throw"],
                    "decision": point["decision"],
                    "depth": point["depth"],
                    "throw_harm_bigger": diff + half < 0,
                    "decision_harm_bigger": diff - half > 0,
                    "total_seen": abs(point["total"]) > Z90 * b["total"].std(),
                }
            )
        print(name, "done", flush=True)
    out = pd.DataFrame(rows).groupby("world", sort=False).mean().round(3)
    print(out.T.to_string())
    out.to_csv("plant_hits.csv")


if __name__ == "__main__":
    main()
