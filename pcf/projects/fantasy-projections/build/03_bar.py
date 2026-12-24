"""The exploration's R1 against the ECR bar, reproduced, and the amended bar: every model and the
bar with ranges from the method (tiers or smooth lines) that scored better on earlier weeks."""

import polars as pl

from common import TEST, load, save
from pcf.products.fantasy_projections import bar, evaluate, ranges

RANGE_SEASONS = [2020, 2021, 2022, 2023, 2024]
c = pl.col
f = load("frame")
rows = bar.yardstick(f)
print("yardstick rows", rows.height)


def mine(pred):
    return {k: evaluate.on_rows(v, rows) for k, v in ranges.with_both(pred, f, RANGE_SEASONS).items()}


bars = {}
for fit in bar.FITS:
    p = bar.walk_fit(f, fit)
    save(p, f"bar_{fit}")
    old = ranges.scored(ranges.prepared(p, f).join(p.drop("mean"), on=["gsis_id", "game_id"]))
    bars[fit] = {"bands": evaluate.on_rows(old, rows), **mine(p)}
    for k, d in bars[fit].items():
        print(f"bar {fit} {k}: {evaluate.summary(d)}", flush=True)

models = {}
for name in ("r1_elo", "r1_nofix", "r1"):
    models[name] = mine(f.select("gsis_id", "game_id", mean=c(name)))
    for k, d in models[name].items():
        print(f"{name} {k}: {evaluate.summary(d)}", flush=True)


def strongest(method):
    return min(bar.FITS, key=lambda x: evaluate.summary(bars[x][method])["score"])


old, new = strongest("bands"), strongest("chosen")
print(f"old bar: {old} with band ranges; amended bar: {new} with the chosen ranges")
save(bars[new]["chosen"], "bar")
save(bars[old]["bands"], "bar_old")
for name, m in models.items():
    for k, d in m.items():
        save(d, f"scored_{name}_{k}")
    print(f"{name} vs old bar ({old}), tiers: {evaluate.fmt(evaluate.gain(m['tiers'], bars[old]['bands']))}")
    print(f"{name} vs amended bar ({new}), chosen: {evaluate.fmt(evaluate.gain(m['chosen'], bars[new]['chosen']))}"
          f" | smooth on both: {evaluate.fmt(evaluate.gain(m['smooth'], bars[new]['smooth']))}")
    for col in ("season", "position"):
        print(f"   by {col}: {evaluate.by(m['chosen'], bars[new]['chosen'], col)}")
print(bars[new]["chosen"].group_by("season", "method").len().sort("season"))
