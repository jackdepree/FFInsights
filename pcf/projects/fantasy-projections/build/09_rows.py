"""I995 (composing pays most where volume just changed) and I1004 (ECR's edge is early season and
new faces): no fitting, only cuts of the scored rows."""

import json

import numpy as np
import polars as pl

from common import CACHE, READ, SEASONS, load, scored, views
from pcf.products.fantasy_projections import evaluate, sources
from pcf.products.fantasy_projections.history import before
from pcf.validation.compare import block_interval

c = pl.col
KEYS = ["gsis_id", "game_id"]
f = load("frame")
V = views(f)
out = {}

# --- I995: changed rows (new team, the man ahead out, snap share moved 15 points) -------------
gw = sources.gateway(READ)
view = sources.view(gw)
past = list(range(2017, 2025))
pg = view.table("player_game", seasons=past)
sched = view.table("team_game", seasons=past).select("game_id", "team", "kickoff").unique()
played = pg.filter(c("offense_snaps") > 0).join(sched, on=["game_id", "team"]).sort("gsis_id", "kickoff")
state = played.select(
    "gsis_id",
    at="kickoff",
    snap_l2=c("offense_pct").rolling_mean(2, min_samples=1).over("gsis_id"),
    snap_p4=c("offense_pct").shift(2).rolling_mean(4, min_samples=1).over("gsis_id"),
    prev_team="team",
)
x = before(f.select(*KEYS, "team", "position", "kickoff", "p_active"), state, "gsis_id")
ahead = x.filter(c("p_active") < 0.2).group_by("game_id", "team", "position").agg(out_snap=c("snap_l2").max())
x = x.join(ahead, on=["game_id", "team", "position"], how="left").with_columns(
    new_team=c("prev_team").is_not_null() & (c("prev_team") != c("team")),
    ahead_out=(c("out_snap") > c("snap_l2").fill_null(0)).fill_null(False),
    role_move=((c("snap_l2") - c("snap_p4")).abs() > 0.15).fill_null(False),
)
x = x.with_columns(changed=c("new_team") | c("ahead_out") | c("role_move"))
r1, box = scored("r1", f), scored("box_lasso", f)
everyone = f.filter(c("y").is_not_null() & c("season").is_in(SEASONS)).select(KEYS)
a, b = evaluate.on_rows(r1, everyone), evaluate.on_rows(box, everyone)
res = {"all": evaluate.gain(a, b)}
for col in ("changed", "new_team", "ahead_out", "role_move"):
    part = evaluate.gain(evaluate.on_rows(a, x.filter(c(col))), b)
    res[col] = {**part, "times": part["gain"] / res["all"]["gain"]}
res["unchanged"] = evaluate.gain(evaluate.on_rows(a, x.filter(~c("changed"))), b)
# the difference in gain, changed less unchanged, with whole weeks resampled
j = evaluate.paired(a, b).join(x.select(*KEYS, "changed"), on=KEYS)
per = j.group_by("week_id").agg(
    d1=((c("other") - c("loss")) * c("changed")).sum(), b1=(c("other") * c("changed")).sum(),
    d0=((c("other") - c("loss")) * ~c("changed")).sum(), b0=(c("other") * ~c("changed")).sum(),
).sort("week_id")
rng = np.random.default_rng(0)
m = per.select("d1", "b1", "d0", "b0").to_numpy()
draws = m[rng.integers(0, len(m), (4000, len(m)))].sum(axis=1)
diff = 100 * (draws[:, 0] / draws[:, 1] - draws[:, 2] / draws[:, 3])
res["changed less unchanged"] = [float(np.nanquantile(diff, q)) for q in (0.05, 0.5, 0.95)]
res["by season"] = {s: round(evaluate.gain(evaluate.on_rows(a, x.filter(c("changed"))).filter(c("season") == s), b)["gain"], 2) for s in SEASONS if a.filter(c("season") == s).height}
out["I995"] = res
print("I995", json.dumps(res, indent=1))

# --- I1004: the gap to the bar (model loss less the bar's), its share by lens -----------------
bar = pl.read_parquet(CACHE / "bar.parquet")
rows = V["yardstick"]
lens = f.select(*KEYS, early=c("week") <= 4, rookie="rookie", mover="mover", qb=c("position") == "QB")
out["I1004"] = {}
for name in ("r1", "expert_lasso"):
    j = evaluate.paired(evaluate.on_rows(scored(name, f), rows), bar).join(lens, on=KEYS)
    j = j.with_columns(gap=c("loss") - c("other"))  # positive: ECR ahead
    res = {"gap per row": float(j["gap"].mean()), "rows": j.height}
    for col in ("early", "rookie", "mover"):
        for label, part in ((col, j), (f"{col}, QB", j.filter(c("qb")))):
            inside = part.filter(c(col).fill_null(False))
            share_rows = inside.height / part.height
            share_gap = float(inside["gap"].sum() / part["gap"].sum())
            per = part.group_by("week_id").agg(
                g1=(c("gap") * c(col).fill_null(False)).sum(), n1=c(col).fill_null(False).sum(),
                g0=(c("gap") * ~c(col).fill_null(False)).sum(), n0=(~c(col).fill_null(False)).sum(),
            ).sort("week_id")
            m = per.select("g1", "n1", "g0", "n0").to_numpy().astype(float)
            d = m[rng.integers(0, len(m), (4000, len(m)))].sum(axis=1)
            diff = d[:, 0] / d[:, 1] - d[:, 2] / d[:, 3]
            res[label] = {
                "rows share": share_rows, "gap share": share_gap, "times": share_gap / share_rows,
                "per row diff": [float(np.nanquantile(diff, q)) for q in (0.05, 0.5, 0.95)],
            }
    out["I1004"][name] = res
    print("I1004", name, json.dumps(res, indent=1))
(CACHE / "rows.json").write_text(json.dumps(out, default=str), encoding="utf-8")
