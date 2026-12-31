"""Checks run after the score, because I892 came out many times its expected size. They change no
verdict. The coordinator's card carries several seasons and the team key only one, so: give the
team its own long history too, and cut the coordinator's history to other teams. Run from pcf/:

    python projects/play-caller/after_checks.py <build folder with cache/>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from pcf.experts.play_caller import blitz as B
from pcf.experts.play_caller import data as D
from pcf.experts.play_caller import ladder as L
from pcf.experts.play_caller.run import load

out = Path(sys.argv[1])
table = load(out)["tables"]["def"]
rows = B.table_rows(table)
j = table.ms.index("blitz")

long, away, seen, moved = [], [], [], []
taus = {}
dc_at = {(r["team"], r["season"]): r["coord"] for r in table.seasons}
for s, team in zip(rows["season"], rows["team"], strict=True):
    s = int(s)
    taus.setdefault(s, D.repeat(table.z, len(table.ms), s))
    tau = taus[s]
    k = (1 - tau[j]) / tau[j]
    mine = np.array([v[j] for (t, y), v in table.z.items() if t == team and y < s])
    mine = mine[~np.isnan(mine)]
    long.append(mine.sum() / (len(mine) + k) if len(mine) else 0.0)
    h, n = table.history(dc_at[(team, s)], team, None, tau, before=s)
    away.append(h[j] if n[j] > 0 else 0.0)
    seen.append(n[j] > 0)
rows["long"], rows["away"] = np.array(long), np.array(away)
seen = np.array(seen)

COLS = {
    "team": ["own"],
    "team_long": ["own", "long"],
    "dc": ["own", "dc"],
    "dc_away": ["own", "away"],
    "long_and_dc": ["own", "long", "dc"],
}
err = {k: [] for k in COLS}
at = []
for s in range(2019, 2025):
    a, b = rows["season"] < s, rows["season"] == s
    at.append(np.flatnonzero(b))
    for name, cols in COLS.items():
        X = np.column_stack([rows[x][a] for x in cols])
        w = L.solve(X, rows["z"][a], np.zeros(len(cols)), np.full(len(cols), L.W_MAX))
        err[name].append((rows["z"][b] - np.column_stack([rows[x][b] for x in cols]) @ w) ** 2)
i = np.concatenate(at)
err = {k: np.concatenate(v) for k, v in err.items()}
team, changed, seen = rows["team"][i], rows["changed"][i], seen[i]


def read(upper, lower, keep):
    g = L.gain_interval(err[upper][keep], err[lower][keep], team[keep])
    return {
        "gain": round(g[0], 2),
        "q05": round(g[1], 2),
        "q95": round(g[2], 2),
        "n": int(keep.sum()),
    }


every = np.ones(len(team), bool)
result = {
    f"{u} over {v}": {"all": read(u, v, every), "after_change": read(u, v, changed)}
    for u, v in (
        ("team_long", "team"),
        ("dc", "team_long"),
        ("long_and_dc", "team_long"),
        ("dc_away", "team"),
    )  # fmt: skip
}
result["dc_away over team, coordinator seen elsewhere"] = read("dc_away", "team", seen)
print(json.dumps(result, indent=1))
(out / "after_checks.json").write_text(json.dumps(result, indent=1), encoding="utf-8")

# The coordinator cards shuffled among units of the same season, 19 copies (as the ladder's copies).
rng = np.random.default_rng(892)
copies = []
for _ in range(19):
    card = rows["dc"].copy()
    for s in np.unique(rows["season"]):
        same = np.flatnonzero(rows["season"] == s)
        card[same] = rows["dc"][rng.permutation(same)]
    w = B.walk({**rows, "dc": card}, range(2019, 2025))
    copies.append(L.gain_interval(w["dc"], w["team"], w["club"])[0])
real = B.walk(rows, range(2019, 2025))
result["shuffled copies"] = {
    "real": round(L.gain_interval(real["dc"], real["team"], real["club"])[0], 2),
    "best_copy": round(float(max(copies)), 2),
    "worst_copy": round(float(min(copies)), 2),
}
print(json.dumps(result["shuffled copies"]))
(out / "after_checks.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
