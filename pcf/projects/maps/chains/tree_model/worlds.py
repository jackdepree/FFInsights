"""Fake trees, fake difficulty and planted-effect worlds."""
import numpy as np

from features import structure

N_FAKES = 19


def fake_links(data, seed):
    """Every link's parent swapped for a random node of the parent's kind, first seen within 2 days of
    the real parent (wider only if there is none) and before the child's T."""
    rng = np.random.default_rng(1000 + seed)
    dup = np.array([i in data.duplicate for i in data.ids])
    out = []
    for k, parents in enumerate(data.links):
        chosen = []
        for j in parents:
            ok = (data.node_kind == data.node_kind[j]) & (data.node_first_ts < data.T[k]) & ~dup
            ok[[j, data.ri[k], *chosen]] = False
            if not ok.any():
                continue
            width = 2
            while not (ok & (np.abs(data.node_day - data.node_day[j]) <= width)).any():
                width += 2
            chosen.append(int(rng.choice(np.nonzero(ok & (np.abs(data.node_day - data.node_day[j]) <= width))[0])))
        out.append(chosen)
    return out


def fake_difficulty(data, D, seed):
    """The three scores, moved together between rows of one kind and first date."""
    rng = np.random.default_rng(2000 + seed)
    out = D.copy()
    for rows in data.rows.groupby(["kind", "first_date"]).indices.values():
        out[rows] = D[rng.permutation(rows)]
    return out


def planted(S, V, y_real, block, size, seed):
    """Outcomes redrawn in order of T. `block` moves the chance by +-size/2. Returns (V, y).
    y_real is the gated train and tune outcomes: they give the kind's rate and which rows are
    scorable there. Which final rows are scorable is drawn, so no final class is used."""
    data = S.data
    rng = np.random.default_rng([3000, seed, int(size * 100), block == "family"])
    part = data.rows.part.to_numpy()
    fit = np.isin(part, ["train", "tune"])
    scorable_share = (~np.isnan(y_real[fit])).sum() / (fit & data.usable()).sum()
    base = np.where(S.idea,
                    np.nanmean(y_real[(part == "train") & S.idea]),
                    np.nanmean(y_real[(part == "train") & ~S.idea]))
    verdict_ts = data.node_verdict_ts[data.ri]
    dup = data.rows.id.isin(data.duplicate).to_numpy()
    scorable = np.where(fit & data.usable(), ~np.isnan(y_real), rng.random(len(part)) < scorable_share)
    scorable &= (verdict_ts > 0) & ~dup

    composite = S.D.mean(1)
    parents, _, sib, _ = structure(data, data.links)
    rel = sib | parents[:, data.ri]

    drawn = np.full(len(part), -1, dtype=np.int8)
    for k in np.argsort(data.T, kind="stable"):
        if block == "family":
            known = rel[k] & (drawn >= 0) & (verdict_ts < data.T[k])
            share = drawn[known].mean() if known.any() else None
            s = 0.0 if share is None or share == base[k] else (0.5 if share > base[k] else -0.5)
        else:
            s = -0.5 if composite[k] > np.median(composite) else 0.5
        v = int(rng.random() < np.clip(base[k] + size * s, 0.01, 0.99))
        if scorable[k]:
            drawn[k] = v

    W = V.copy()
    W[:, data.ri] = np.where((drawn >= 0) & (verdict_ts < data.T[:, None]), drawn, -1)
    y = np.where((drawn >= 0) & data.usable(), drawn.astype(float), np.nan)
    return W, y
