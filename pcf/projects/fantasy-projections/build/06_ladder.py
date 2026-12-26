"""The ladder: every rung against the rung below, the box baselines and the ECR bar, on each view
of the rows, with gains per season and position (W13), coverage, and the 2019-2021 check (W14)."""

import json

import polars as pl

from common import CACHE, load, scored, views
from pcf.products.fantasy_projections import evaluate

c = pl.col
f = load("frame")
V = views(f)
bar_ = pl.read_parquet(CACHE / "bar.parquet")
MODELS = ["box_lasso", "rolling4", "season_avg", "last_season", "r1_elo", "r1_elofix", "r1_nofix",
          "r1", "expert_lasso", "expert_net", "vacated_lasso", "vacated_net", "takeover_lasso",
          "takeover_net"]
PAIRS = [
    ("r1", "r1_nofix"), ("r1", "r1_elofix"), ("r1_nofix", "r1_elo"), ("r1", "box_lasso"),
    ("expert_lasso", "r1"), ("expert_net", "expert_lasso"), ("expert_net", "r1"),
    ("vacated_lasso", "expert_lasso"), ("vacated_net", "expert_net"), ("vacated_net", "r1"),
    ("vacated_lasso", "r1"), ("vacated_net", "vacated_lasso"),
    ("takeover_lasso", "vacated_lasso"), ("takeover_net", "vacated_net"),
]
S = {m: scored(m, f) for m in MODELS}
out = {"models": {}, "vs_bar": {}, "pairs": {}}
for m, d in S.items():
    main = evaluate.on_rows(d, V["yardstick"])
    out["models"][m] = {
        **evaluate.summary(main),
        "cover_by_position": {
            p: round(float(main.filter(c("position") == p)["cover"].mean()), 3)
            for p in ("QB", "RB", "WR", "TE")
        },
    }
    print(m, out["models"][m], flush=True)


def versus(a, b, views_=V):
    res = {}
    for name, rows in views_.items():
        x, y = evaluate.on_rows(a, rows), evaluate.on_rows(b, rows)
        if evaluate.paired(x, y).height == 0:
            continue
        res[name] = evaluate.gain(x, y)
    x, y = evaluate.on_rows(a, V["yardstick"]), evaluate.on_rows(b, V["yardstick"])
    res["by season"] = evaluate.by(x, y, "season")
    res["by position"] = evaluate.by(x, y, "position")
    old = evaluate.on_rows(a, V["earlier 2019-21"]), evaluate.on_rows(b, V["earlier 2019-21"])
    res["earlier by season"] = evaluate.by(*old, "season")
    return res


def show(label, res):
    print(f"\n{label}")
    for k, v in res.items():
        print(f"   {k}: {evaluate.fmt(v) if isinstance(v, dict) and 'gain' in v else v}", flush=True)


bar_views = {k: v for k, v in V.items() if k != "earlier 2019-21"}
for m in MODELS:
    res = {
        k: evaluate.gain(evaluate.on_rows(S[m], v), evaluate.on_rows(bar_, v))
        for k, v in bar_views.items() if k != "with Thu-Sat games"
    }
    main = evaluate.on_rows(S[m], V["yardstick"]), evaluate.on_rows(bar_, V["yardstick"])
    res["by season"], res["by position"] = evaluate.by(*main, "season"), evaluate.by(*main, "position")
    out["vs_bar"][m] = res
    show(f"{m} against the ECR bar", res)
for a, b in PAIRS:
    out["pairs"][f"{a} vs {b}"] = res = versus(S[a], S[b])
    show(f"{a} against {b}", res)
(CACHE / "ladder.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
