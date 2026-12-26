"""The ECR track: the blend of the bar with the best ECR-free rung (I992) and R4 (that rung with
ECR's columns), each against the bar; and H269's pays test (ranges by the experts' disagreement,
thirds cut only on rows that have `ecr_sd`)."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import polars as pl

from common import CACHE, SEASONS, TEST, load, save, scored, views
from pcf.products.fantasy_projections import blend, evaluate, inputs, ranges, walk

c = pl.col
KEYS = ["gsis_id", "game_id"]
# the final ECR-free rung: the lasso (the net only ties it, and ties go simpler). R4 builds on it.
# The blend's base is its own choice (`blend.BASE`).
BASE, KIND = "expert_lasso", "lasso"


def main() -> None:
    f = load("frame")
    V = views(f)
    bar_mean = load("bar_ridge").select(*KEYS, "mean")
    bar = pl.read_parquet(CACHE / "bar.parquet")
    means, ks = blend.blend(bar_mean, load(f"mean_expert_{blend.BASE}"), f, SEASONS)
    save(means, "mean_blend")
    save(ks, "blend_k")
    with ProcessPoolExecutor(max_workers=3) as pool:
        ranked = f.filter(c("ecr_rank").is_not_null())
        save(walk.walk(ranked, [*inputs.EXPERT, *inputs.ECR], KIND, first=202101, pool=pool), "mean_r4")
    out = {}
    S = {"blend": scored("blend", f), "r4": scored("r4", f), "bar": bar, BASE: scored(BASE, f)}
    for name in ("blend", "r4"):
        d = S[name]
        res = {"summary": evaluate.summary(evaluate.on_rows(d, V["yardstick"]))}
        for view in ("yardstick", "QB", "ECR top 36", "departure"):
            res[view] = evaluate.gain(evaluate.on_rows(d, V[view]), evaluate.on_rows(bar, V[view]))
        a, b = evaluate.on_rows(d, V["yardstick"]), evaluate.on_rows(bar, V["yardstick"])
        res["by season"], res["by position"] = evaluate.by(a, b, "season"), evaluate.by(a, b, "position")
        out[name] = res
        print(name, json.dumps(res), flush=True)
    a, b = (evaluate.on_rows(S[n], V["yardstick"]) for n in ("r4", "blend"))
    out["r4 vs blend"] = evaluate.gain(a, b)
    print("r4 against blend", evaluate.fmt(out["r4 vs blend"]))
    k = load("blend_k").filter(c("week_id") >= 202201)
    out["k"] = {p: round(float(k.filter(c("position") == p)["k"].mean()), 2) for p in ("QB", "RB", "WR", "TE")}
    print("mean k 2022-24", out["k"])

    # H269 pays: thirds of ecr_sd within week, position and rank band, rows with ecr_sd only
    band = pl.when(c("ecr_rank") <= 12).then(1).when(c("ecr_rank") <= 24).then(2).when(
        c("ecr_rank") <= 36).then(3).otherwise(4)
    by = ["week_id", "position", "band"]
    x = f.filter(c("ecr_sd").is_not_null()).with_columns(band=band)
    x = x.with_columns(sdt=((c("ecr_sd").rank("ordinal").over(by) - 1) * 3 // c("ecr_sd").count().over(by)).cast(pl.Int32))
    thirds = x.select(*KEYS, "sdt")
    out["H269"] = {"rows by third": thirds.group_by("sdt").len().sort("sdt").to_dicts()}
    for name, mean in (("blend", "blend"), ("r4", "r4")):
        p = ranges.prepared(load(f"mean_{mean}"), f).join(thirds, on=KEYS, how="left")
        p = p.with_columns(c("sdt").fill_null(-1))
        fine = ranges.scored(ranges.tier_ranges(p, SEASONS, ("position", "tier", "sdt")))
        plain = ranges.scored(ranges.tier_ranges(p, SEASONS))
        a, b = (evaluate.on_rows(d, V["yardstick"]) for d in (fine, plain))
        res = {**evaluate.gain(a, b), "by season": evaluate.by(a, b, "season"),
               "by position": evaluate.by(a, b, "position")}
        out["H269"][name] = res
        print(f"H269 pays on {name}: {evaluate.fmt(res)} {res['by season']}", flush=True)
    print(out["H269"]["rows by third"])
    (CACHE / "ecr.json").write_text(json.dumps(out, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
