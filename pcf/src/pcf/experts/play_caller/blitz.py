"""I892: does a defense's blitz rate over expected belong to its coordinator? Next season's z,
walk-forward, from the team's own last season alone (`team`), with the coordinator's earlier
seasons anywhere (`dc`), or with the head coach's (`hc`). A man with no earlier season adds
nothing (the league's average)."""

from __future__ import annotations

import numpy as np

from pcf.experts.play_caller import data as D
from pcf.experts.play_caller import ladder as L

KEYS = ("team", "dc", "hc")
TRAIN_MIN = 10


def table_rows(table) -> dict:
    """Arrays over clean defensive team-seasons with a named coordinator and a season before."""
    j = table.ms.index("blitz")
    cache, out = {}, {k: [] for k in ("season", "team", "z", "own", "dc", "hc", "changed")}
    dc_at = {(r["team"], r["season"]): r["coord"] for r in table.seasons}
    for r in table.seasons:
        s, team, hc, dc = r["season"], r["team"], r["hc"], r["coord"]
        prev = table.z.get((team, s - 1))
        z = table.z[(team, s)][j]
        if dc is None or prev is None or np.isnan(z) or np.isnan(prev[j]):
            continue
        if s not in cache:
            cache[s] = D.repeat(table.z, len(table.ms), s)
        tau = cache[s]
        cards = {}
        for name, man in (("dc", dc), ("hc", hc)):
            h, n = table.history(man, "", None, tau, before=s)
            cards[name] = h[j] if n[j] > 0 else 0.0
        out["season"].append(s)
        out["team"].append(team)
        out["z"].append(z)
        out["own"].append(prev[j] * tau[j])
        out["dc"].append(cards["dc"])
        out["hc"].append(cards["hc"])
        out["changed"].append((team, s - 1) in dc_at and dc_at[(team, s - 1)] != dc)
    return {k: np.array(v) for k, v in out.items()}


def walk(rows: dict, seasons) -> dict:
    """Squared errors per key over the unit-seasons of `seasons`, with their team and change."""
    err = {k: [] for k in KEYS}
    idx = []
    for s in seasons:
        a, b = rows["season"] < s, rows["season"] == s
        if a.sum() < TRAIN_MIN or not b.any():
            continue
        idx.append(np.flatnonzero(b))
        for k in KEYS:
            cols = ["own"] if k == "team" else ["own", k]
            X = np.column_stack([rows[x][a] for x in cols])
            w = L.solve(X, rows["z"][a], np.zeros(len(cols)), np.full(len(cols), L.W_MAX))
            err[k].append((rows["z"][b] - np.column_stack([rows[x][b] for x in cols]) @ w) ** 2)
    i = np.concatenate(idx)
    out = {k: np.concatenate(v) for k, v in err.items()}
    out.update(team=rows["team"][i], changed=rows["changed"][i], season=rows["season"][i])
    return out


def read(w: dict) -> dict:
    """The `dc` card's gain over the team's past and over the `hc` card, all and after a change."""
    out = {}
    for name, keep in (("all", np.ones(len(w["team"]), bool)), ("after_change", w["changed"])):
        out[name] = {"n": int(keep.sum())}
        for base in ("team", "hc"):
            g = L.gain_interval(w["dc"][keep], w[base][keep], w["team"][keep])
            out[name][f"over_{base}"] = {"gain": g[0], "q05": g[1], "q95": g[2]}
    return out


def planted(rows: dict, seasons, strength: float, draws: int = 40, seed: int = 892) -> dict:
    """Another same-season unit's coordinator card planted into the calls at `strength`: the mean
    gain over the team key and how often its interval clears zero."""
    rng = np.random.default_rng(seed)
    gains, above = [], []
    for _ in range(draws):
        card = rows["dc"].copy()
        for s in np.unique(rows["season"]):
            at = np.flatnonzero(rows["season"] == s)
            card[at] = rows["dc"][rng.permutation(at)]
        fake = {**rows, "dc": card, "z": rows["z"] + strength * card}
        w = walk(fake, seasons)
        g = L.gain_interval(w["dc"], w["team"], w["team"], 500)
        gains.append(g[0])
        above.append(g[1] > 0)
    return {"strength": strength, "gain": float(np.mean(gains)), "found": float(np.mean(above))}
