"""The whole pipeline for one world: pick the rival's strength, tune each rung, pick the full
model, and fit its versions. Only train and tune outcomes are ever looked at here."""
import numpy as np

from features import M_GRID, Features
from models import GRIDS, RUNGS, World, rival, rung4_path

VERSIONS = {"neither": (False, False), "family": (True, False), "diff": (False, True), "both": (True, True)}


def boot(diff, groups, n=2000, seed=0):
    """95% interval of the mean of `diff`, resampling whole groups."""
    _, g = np.unique(groups, return_inverse=True)
    total, count = np.bincount(g, diff), np.bincount(g)
    pick = np.random.default_rng(seed).integers(len(total), size=(n, len(total)))
    return tuple(np.percentile(total[pick].sum(1) / count[pick].sum(1), [2.5, 97.5]))


def run(S, V, links, D, y, rungs=(1, 2, 3, 4)):
    """y: outcomes to fit and tune on (NaN elsewhere, and on every final row)."""
    data = S.data
    feats = Features(S, V, links, D)
    base = S.D
    S.D = D                                                  # a fake world's scores
    part = data.rows.part.to_numpy()
    tune = (part == "tune") & ~np.isnan(y)
    days = data.rows.verdict_date.to_numpy()

    def err(p):
        return float(np.mean((p[tune] - y[tune]) ** 2))

    m = min(M_GRID, key=lambda k: err(rival(feats, k)))
    w = World(feats, y, part == "train", m)
    preds, settings = {0: w.base_rate}, {0: (m,)}
    for r in rungs:
        if r == 4:                                           # one training path serves every stop
            tried = {}
            for h, wd in sorted({(s[0], s[1]) for s in GRIDS[4]}):
                stops = sorted({s[2] for s in GRIDS[4]})
                for e, p in rung4_path(w, h, wd, stops, True, True, False).items():
                    tried[h, wd, e] = p
        else:
            tried = {s: RUNGS[r](w, s, True, True, False) for s in GRIDS[r]}
        settings[r] = min(tried, key=lambda s: err(tried[s]))
        preds[r] = tried[settings[r]]

    pick = rungs[0]
    for r in rungs[1:]:
        lo, _ = boot(((preds[pick] - y) ** 2 - (preds[r] - y) ** 2)[tune], days[tune])
        if lo > 0:
            pick = r
    out = {"w": w, "m": m, "pick": pick, "setting": settings[pick], "settings": settings,
           "tune": {r: err(p) for r, p in preds.items()}, "preds": preds}
    out["versions"] = {name: preds[pick] if name == "both" else RUNGS[pick](w, settings[pick], fam, dif, False)
                       for name, (fam, dif) in VERSIONS.items()}
    S.D = base
    return out


def fifth(S, D, result):
    base = S.D
    S.D = D
    p = RUNGS[result["pick"]](result["w"], result["setting"], True, True, True)
    S.D = base
    return p
