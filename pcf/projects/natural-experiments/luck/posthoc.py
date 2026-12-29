"""NOT pre-registered: is I1710's lost share the coach, or the score the lost ball changed?"""

import json
from pathlib import Path

import build
import common as c
import numpy as np

HERE = Path(__file__).parent

items, _ = build.coach()
it = items["later"]
p = c.plays()
ev = c.fumbles(p)
ev = ev[ev.kind.isin(["run", "catch"]) & ev.fumbled_1_player_id.notna()]
off = p[p.play_type.isin(["run", "pass"])]
games = {k: g for k, g in off.groupby(["game_id", "posteam"], sort=False)}
later = np.full((len(ev), 2), np.nan)
for i, e in enumerate(ev.itertuples()):
    g = games[(e.game_id, e.posteam)]
    g = g[g.fixed_drive > e.fixed_drive]
    if len(g):
        later[i] = g.score_differential.mean(), (g.qb_dropback == 1).mean()
kind = ev.kind.to_numpy()


def one(mask, x):
    y = np.where(mask, it["y"], np.nan)
    b = c.gap(y, x, it["t"])
    se = c.cluster_se(y, x, it["t"], it["game"])
    m = np.isfinite(y)
    return [round(float(v), 2) for v in (b, b - 1.96 * se, b + 1.96 * se)] + [int(m.sum())]


every = np.ones(len(ev), bool)
score = np.nan_to_num(later)
held = np.column_stack([it["x"], score[:, 0], score[:, 0] ** 2, (score[:, 0] < -8)])
out = {
    "as_registered": one(every, it["x"]),
    "run_fumbles": one(kind == "run", it["x"]),
    "catch_fumbles": one(kind == "catch", it["x"]),
    "later_score_held": one(every, held),
    "run_fumbles_later_score_held": one(kind == "run", held),
    "catch_fumbles_later_score_held": one(kind == "catch", held),
}
ok = np.isfinite(later[:, 0])
for name, col in [("later_score", 0), ("later_pass_share", 1)]:
    y = np.where(ok, later[:, col], np.nan)
    out[name + "_lost_minus_kept"] = round(float(c.gap(y, it["x"], it["t"])), 3)
(HERE / "posthoc.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
