# ruff: noqa: E501
"""dline-run, the seventh look (2026-12-03): H177, the seven cuts' front rates rebuilt net of the rusher. Pass rule:
BRIEF.md, "H177" (committed before this ran). The frame is the sixth look's, run here up to its tests (the fourth
look's frame plus the rusher's rating). Discovery only; the 2025 vault untouched.
Each run's net success = success over expected less the rusher's success rating; net yards = yards over expected less
the rusher's yards rating. The front's in-bin net rate to date is shrunk to zero by 60 runs. Base per run: the fourth
look's base + the cut's bins as plain categories + the rusher's rating.
Run from pcf/ (PCF_DATA_DIR set):  python projects/dline-run/explore/seventh_look.py > projects/dline-run/explore/seventh_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

text = open("projects/dline-run/explore/sixth_look.py", encoding="utf-8").read()
ns: dict = {}
exec(compile(text[: text.index("sw = r[\"sw\"].to_numpy()")], "sixth_look_head", "exec"), ns)
r, BASE, c, fmt, gain, loso_fit, halves, split_half = (ns[k] for k in ["r", "BASE", "c", "fmt", "gain", "loso_fit", "halves", "split_half"])
r =r.with_columns(net_s=c("soe") - c("rus_soe"), net_y=c("yoe") - c("rus_yoe"))
RUS = ["rus_yoe", "rus_soe"]
print(f"\n== H177: the cuts' front rates net of the rusher ({r.height:,} runs)")
results = []
cuts = [k for k in r.columns if k.startswith("cut")]
names = ["yards to go", "field position", "win probability", "the box", "formation", "personnel", "run direction"]
for key, cut in zip(sorted(cuts), names):
    bins = sorted(r[key].unique().to_list())
    rr = r.with_columns(*[(c(key) == b).cast(pl.Float64).alias(f"bin_{j}") for j, b in enumerate(bins[1:])])
    B2 = BASE + RUS + [f"bin_{j}" for j in range(len(bins) - 1)]
    sizes = rr.group_by(key).len().sort(key)
    for mname, val in [("net success", "net_s"), ("net yards", "net_y")]:
        reps, wts = [], []
        for b, n in sizes.iter_rows():
            pg = rr.filter(c(key) == b).group_by("defteam", "season", "week", "game_id").agg(n=pl.len(), v=c(val).mean())
            reps.append(split_half(pg, "defteam", "v"))
            wts.append(n)
        rep = float(np.average(reps, weights=wts))
        g = rr.group_by("defteam", "season", key, "game_id", "week").agg(n=pl.len(), s=c(val).sum()).sort("defteam", "season", key, "week")
        g = g.with_columns(rate=c("s").cum_sum().shift(1, fill_value=0).over("defteam", "season", key) / (c("n").cum_sum().shift(1, fill_value=0).over("defteam", "season", key) + 60))
        f = rr.join(g.select("defteam", "season", key, "game_id", "rate"), on=["defteam", "season", key, "game_id"], how="left").with_columns(c("rate").fill_null(0.0)).sort("game_id", "play_id")
        out = []
        for y in ["y", "succ"]:
            yv = f[y].to_numpy()
            a = (yv - loso_fit(f, B2, y)) ** 2
            b_ = (yv - loso_fit(f, B2 + ["rate"], y)) ** 2
            gg = gain(a, b_, f["sw"].to_numpy())
            h = halves(a, b_, f)
            out.append(f"{'yards' if y == 'y' else 'success'} {fmt(gg)} [halves {h[0][0]:+.3f}%, {h[1][0]:+.3f}%]")
            results.append((cut, mname, y, rep, gg[1] > 0, h[0][0] > 0 and h[1][0] > 0))
        print(f"  {cut:15} {mname:11}: repeats {rep:.2f} (bins " + ", ".join(f"{x:.2f}" for x in reps) + "); per run " + "; ".join(out))
strong = [x for x in results if x[3] >= 0.5 and x[4] and x[5]]
print("\n  strong by the rule: " + (", ".join(f"{a} / {b} / {y}" for a, b, y, *_ in strong) if strong else "none"))
print(f"  clear adds of any repeat: {sum(x[4] for x in results)} of {len(results)}; the best repeat: {max(x[3] for x in results):.2f}")
