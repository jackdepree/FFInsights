"""The causal use of the one-on-one lab: ``replay`` (one thing changed, same dice) and ``credit``
(hide the truth, see which method recovers a receiver's share). Facts about our rules, not the NFL.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import sim
from real import OUT
from search import target

CHANGES = dict(
    cushion=("1 yard more cushion", 1.0),
    rq=("receiver quicker", 1.0),
    rr=("receiver runs better routes", 1.0),
    rh=("receiver has better hands", 1.0),
    dq=("defender quicker", 1.0),
    dx=("defender reacts faster", 1.0),
)


def kept() -> list[dict]:
    return json.loads((OUT / "kept.json").read_text())


def spread_of(settings: list[dict], n: int = 40) -> list[dict]:
    """Up to n kept settings, evenly through the list."""
    return [settings[i] for i in np.unique(np.linspace(0, len(settings) - 1, n).astype(int))]


def replay(n: int = 20000) -> dict:
    """Per route and coverage: how much one change moves completion (points) and separation."""
    t = target()
    dr = sim.draws(n, 101)
    res: dict = {}
    for route in sim.ROUTES:
        for man in (True, False):
            rows = []
            for k in spread_of(kept()):
                base = sim.run(route, man, dr, t, t["cushion"], k)
                row = dict(base=100 * base["complete"].mean(), base_sep=base["sep"].mean())
                for name, (_, amount) in CHANGES.items():
                    o = sim.run(route, man, dr, t, t["cushion"], k, change={name: amount})
                    row[name] = 100 * (o["complete"].mean() - base["complete"].mean())
                    row[f"{name}_sep"] = o["sep"].mean() - base["sep"].mean()
                rows.append(row)
            res[f"{route}_{'man' if man else 'zone'}"] = {
                key: np.quantile([r[key] for r in rows], [0.1, 0.5, 0.9]).round(3).tolist()
                for key in rows[0]
            }
            print(route, man, {k: v[1] for k, v in res[f"{route}_{'man' if man else 'zone'}"].items()
                               if not k.endswith("_sep")}, flush=True)
    (OUT / "replay.json").write_text(json.dumps(res))
    return res


# ---- the credit exam ----
N_WR, N_DEF, N_CB = 96, 32, 3


def throw(knobs, t, route, man, traits, seed) -> dict:
    """Play a mixed bag of throws: route and coverage per play, traits given per play."""
    n = len(route)
    dr = sim.draws(n, seed)
    dr.update({k: v.astype(np.float32) for k, v in traits.items()})
    out = dict(complete=np.zeros(n, bool), sep=np.zeros(n))
    for ri, name in enumerate(sim.ROUTES):
        for m in (True, False):
            ids = np.flatnonzero((route == ri) & (man == m))
            if not len(ids):
                continue
            o = sim.run(name, m, {k: v[ids] for k, v in dr.items()}, t, t["cushion"], knobs)
            out["complete"][ids], out["sep"][ids] = o["complete"], o["sep"]
    return out


def mix_of(t, g, n):
    p = np.array([t["mix"][r] for r in sim.ROUTES])
    route = g.choice(len(sim.ROUTES), n, p=p / p.sum())
    man = g.random(n) < np.array([t["man_share"][r] for r in sim.ROUTES])[route]
    return route, man


def ridge(x: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    return np.linalg.solve(x.T @ x + lam * np.eye(x.shape[1]), x.T @ y)


def league(knobs, t, seed: int, targets: int, shadow: bool, truth_plays: int = 3000) -> dict:
    """Invented receivers and defenses play; each method guesses each receiver's share."""
    g = np.random.default_rng(seed)
    sd = sim.FIXED["trait_sd"]
    wr = {k: g.standard_normal(N_WR) * sd for k in ("rq", "rr", "rh")}
    cb = {k: g.standard_normal((N_DEF, N_CB)) * sd for k in ("dq", "dx")}
    n = N_WR * targets
    rec = np.repeat(np.arange(N_WR), targets)
    games = g.integers(0, N_DEF, (N_WR, 16))
    team = games[rec, np.tile(np.arange(targets) * 16 // targets, N_WR)]
    who = g.integers(0, N_CB, n)
    if shadow:  # the best corner follows the best third of receivers most of the time
        good = wr["rq"] + wr["rr"] + wr["rh"]
        best = (cb["dq"] + cb["dx"]).argmax(1)
        follow = (good > np.quantile(good, 2 / 3))[rec] & (g.random(n) < 0.8)
        who = np.where(follow, best[team], who)
    route, man = mix_of(t, g, n)
    traits = {k: v[rec] for k, v in wr.items()} | {k: v[team, who] for k, v in cb.items()}
    seen = throw(knobs, t, route, man, traits, seed + 1)
    y = seen["complete"].astype(float)

    # truth: every receiver on the same throws against the same spread of defenders
    r0, m0 = mix_of(t, g, truth_plays)
    pick = (g.integers(0, N_DEF, truth_plays), g.integers(0, N_CB, truth_plays))
    big = {k: np.tile(v[pick], N_WR) for k, v in cb.items()}
    big |= {k: np.repeat(v, truth_plays) for k, v in wr.items()}
    dr_seed = seed + 2
    # the same dice for every receiver: draw once, repeat
    one = sim.draws(truth_plays, dr_seed)
    all_dr = {k: np.tile(v, N_WR) for k, v in one.items()}
    all_dr.update({k: v.astype(np.float32) for k, v in big.items()})
    rt, mt = np.tile(r0, N_WR), np.tile(m0, N_WR)
    done = np.zeros(len(rt))
    for ri, name in enumerate(sim.ROUTES):
        for m in (True, False):
            ids = np.flatnonzero((rt == ri) & (mt == m))
            o = sim.run(name, m, {k: v[ids] for k, v in all_dr.items()}, t, t["cushion"], knobs)
            done[ids] = o["complete"]
    truth = done.reshape(N_WR, truth_plays).mean(1)

    cell = route * 2 + man
    base = np.bincount(cell, y, 10) / np.maximum(np.bincount(cell, minlength=10), 1)
    res = y - base[cell]
    plain = np.bincount(rec, res, N_WR) / targets
    sep = np.bincount(rec, seen["sep"], N_WR) / targets

    x_wr = np.zeros((n, N_WR))
    x_wr[np.arange(n), rec] = 1
    x_on = np.zeros((n, N_DEF * N_CB))  # who was on the field: all three of that defense
    for c in range(N_CB):
        x_on[np.arange(n), team * N_CB + c] = 1 / N_CB
    x_true = np.zeros((n, N_DEF * N_CB))  # who covered: free data never says
    x_true[np.arange(n), team * N_CB + who] = 1

    def best_ridge(x_def):
        """The penalty that does best against the truth: generous to the method."""
        fits = [ridge(np.hstack([x_wr, x_def]), res, lam)[:N_WR] for lam in (10, 30, 100, 300, 1000)]
        return max(np.corrcoef(f, truth)[0, 1] for f in fits)

    def r(a):
        return float(np.corrcoef(a, truth)[0, 1])

    return dict(
        plain=r(plain),
        on_field=best_ridge(x_on),
        coverer=best_ridge(x_true),
        separation=r(sep),
        true_spread=float(100 * truth.std()),
        plain_spread=float(100 * plain.std()),
    )


def credit(reps: int = 8) -> None:
    t = target()
    settings = spread_of(kept(), reps)
    res: dict = {}
    for targets in (100, 800):
        for shadow in (False, True):
            rows = [league(k, t, 500 + 10 * i, targets, shadow) for i, k in enumerate(settings)]
            key = f"{targets}{'_shadow' if shadow else ''}"
            res[key] = {
                c: float(np.mean([row[c] for row in rows]))
                for c in ("plain", "on_field", "coverer", "separation", "true_spread", "plain_spread")
            }
            res[key]["gain_on_field"] = [row["on_field"] - row["plain"] for row in rows]
            print(key, {a: np.round(b, 3).tolist() for a, b in res[key].items()}, flush=True)
    # does a receiver's separation repeat? two seasons, new defenders each time
    reps_r = []
    for i, k in enumerate(settings):
        reps_r.append(season_repeat(k, t, 900 + i))
    res["sep_repeat"] = float(np.mean(reps_r))
    print("separation season to season", res["sep_repeat"])
    (OUT / "credit.json").write_text(json.dumps(res))


def season_repeat(knobs, t, seed: int, targets: int = 100) -> float:
    """Correlation of a receiver's average separation across two seasons."""
    g = np.random.default_rng(seed)
    sd = sim.FIXED["trait_sd"]
    wr = {k: g.standard_normal(N_WR) * sd for k in ("rq", "rr", "rh")}
    seps = []
    for season in (0, 1):
        n = N_WR * targets
        rec = np.repeat(np.arange(N_WR), targets)
        route, man = mix_of(t, g, n)
        traits = {k: v[rec] for k, v in wr.items()}
        traits |= {k: g.standard_normal(n) * sd for k in ("dq", "dx")}
        o = throw(knobs, t, route, man, traits, seed * 7 + season)
        seps.append(np.bincount(rec, o["sep"], N_WR) / targets)
    return float(np.corrcoef(*seps)[0, 1])


if __name__ == "__main__":
    {"replay": replay, "credit": credit}[sys.argv[1]]()
