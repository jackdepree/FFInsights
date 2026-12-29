# ruff: noqa: E501
"""Planted checks of the three-owner fit (RULES.md). `python plant.py <job>`; appends draws to
`<data>/interim/sack_share/plant_<job>.json` and stops at 200, so it can be run again."""

from __future__ import annotations

import json
import sys
import time

import common as C
import numpy as np

TOTAL, SEASON = 2.0, 0.5
# job: (outcome, planted shares, total, season)
JOBS = {
    "all": ("all", (0.50, 0.35, 0.15), TOTAL, SEASON),
    "all_null": ("all", (0.50, 0.35, 0.15), 0.0, 0.0),
    "all_half": ("all", (0.50, 0.35, 0.15), TOTAL / 2, SEASON),
    "all_double": ("all", (0.50, 0.35, 0.15), TOTAL * 2, SEASON),
    "gun": ("gun", (0.40, 0.45, 0.15), TOTAL, SEASON),
    "gun_ceo": ("gun", (0.30, 0.60, 0.10), TOTAL, SEASON),
    "gun_null": ("gun", (0.425, 0.425, 0.15), TOTAL, SEASON),
    "outside": ("outside", (0.75, 0.17, 0.08), TOTAL * 1.4 / 6.2, SEASON * 1.4 / 6.2),
    "outside_null": ("outside", (0.46, 0.46, 0.08), TOTAL * 1.4 / 6.2, SEASON * 1.4 / 6.2),
    # formations together: (gun shares, under shares)
    "form": (None, ((0.40, 0.45, 0.15), (0.35, 0.50, 0.15)), TOTAL, SEASON),
    "form_ceo": (None, ((0.30, 0.60, 0.10), (0.10, 0.80, 0.10)), TOTAL, SEASON),
    "form_null": (None, ((0.40, 0.45, 0.15), (0.40, 0.45, 0.15)), TOTAL, SEASON),
}


def terms_z(rng, *cellsets):
    """One normal per man, unit, caller and team-season, matched by name across the cell sets."""
    names = [{k: cs.names[k] for k in C.TERMS} for cs in cellsets]
    out = [{} for _ in cellsets]
    for k in C.TERMS:
        all_names = np.unique(np.concatenate([n[k] for n in names]))
        z = rng.standard_normal(len(all_names))
        for o, n in zip(out, names, strict=True):
            o[k] = z[np.searchsorted(all_names, n[k])]
    return out


def build(outcome):
    d = C.outcome(outcome)
    cs = C.Cells(d)
    cols = {"q": d["qb"], "l": d["line"].cast(str), "c": d["caller"], "ts": d["team"] + "|" + d["season"].cast(str)}
    cs.names = {k: np.unique(v.to_numpy().astype(str)) for k, v in cols.items()}
    return cs, C.Noise(d)


def main(job: str, n: int = 200, budget: float = 540.0):
    outcome, share, total, season = JOBS[job]
    path = C.OUT / f"plant_{job}.json"
    draws = json.loads(path.read_text()) if path.exists() else []
    sets = [build(o) for o in (["gun", "under"] if outcome is None else [outcome])]
    shares = share if outcome is None else (share,)
    start = time.time()
    for i in range(len(draws), n):
        rng = np.random.default_rng([2026, i])
        zs = terms_z(rng, *[s[0] for s in sets])
        row = []
        for (cs, noise), z, sh in zip(sets, zs, shares, strict=True):
            var = cs.fit(C.planted(cs, noise, rng, z, sh, total, season))
            row.append(var)
        draws.append(row)
        if time.time() - start > budget or i % 20 == 19:
            path.write_text(json.dumps(draws))
            if time.time() - start > budget:
                break
    path.write_text(json.dumps(draws))
    print(job, len(draws), "draws", round(time.time() - start), "s", flush=True)


if __name__ == "__main__":
    for j in sys.argv[1:]:
        main(j, budget=1e9)
