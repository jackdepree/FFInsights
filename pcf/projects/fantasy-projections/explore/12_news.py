"""H273 and its plain twin I1006: R1 plus the role table (last completed season) plus vacated-live,
walked as a lasso. H273 scores a position group's rows in return and departure weeks against the
ECR bar; I1006 scores every row.

A return week: a regular (40%+ snaps over his last four games) of the group plays after 3+ team
games out. A departure week: a regular who played the team's last game doesn't play this one. Both
are only settled at the inactive list, so they choose rows and are never model inputs.

    uv run python projects/fantasy-projections/explore/12_news.py
"""

from __future__ import annotations

import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from common import CACHE, KEYS, POSITIONS, compare, fmt, load, save, season_gains
from engine import on_rows, ranges, walk
from round2 import COPIES, bar_rows, flags, fr, shuffled

warnings.filterwarnings("ignore")
c = pl.col
D = fr.D
ROLE = ["t0_snap_share", "t1_tgt_per_pass", "t2_car_per_run", "t3_adot", "t4_adj_run",
        "t5_adj_p11", "role_missing"]
VAC = [f"vac_{k}_{q}" for k in ("mean", "change")
       for q in ("target_share", "carry_share", "snap_share")]


def frame() -> pl.DataFrame:
    f = load("model_frame")
    r = pl.read_parquet(f"{D}/outputs/roles-archetypes/696a3f0b827f48549dfc9e3393655df1/history.parquet")
    r = r.filter(c("side") == "offense").sort("snaps").group_by("gsis_id", "season").last()
    r = r.select("gsis_id", season=(c("season") + 1).cast(f["season"].dtype), *ROLE[:-1])
    f = f.join(r, on=["gsis_id", "season"], how="left", maintain_order="left").with_columns(
        role_missing=c("t0_snap_share").is_null().cast(pl.Float64))
    (path,) = __import__("glob").glob(f"{D}/outputs/vacated-live/*/history.parquet")
    v = pl.read_parquet(path).filter(c("quantity").is_in(["target_share", "carry_share", "snap_share"]))
    assert v.filter(c("train_end") > c("as_of")).height == 0
    late = v.join(f.select(*KEYS, "kickoff"), on=KEYS).filter(c("as_of") > c("kickoff")).height
    assert late == 0, f"{late} vacated-live rows after kickoff"
    w = v.pivot("quantity", index=KEYS, values=["mean", "change"])
    w = w.rename({n: f"vac_{n}" for n in w.columns if n not in KEYS})
    return f.join(w, on=KEYS, how="left", maintain_order="left")


def scored(f: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    return on_rows(ranges(walk(f, cols), f), f)


_F = None


def _copy(job):
    seed, added = job
    global _F
    if _F is None:
        _F = pl.read_parquet(CACHE / "news_frame.parquet")
    d = scored(shuffled(_F, added, seed), ["r1", *added])
    return d.select(*KEYS, "week_id", "loss")


def main():
    f = frame()
    save(f, "news_frame")
    missing = [x for x in ROLE + VAC if x not in f.columns]
    assert not missing, missing
    fl = load("flags") if (CACHE / "flags.parquet").exists() else flags()
    bar = bar_rows()
    cover = f.filter(c("season") >= 2022).group_by("position").agg(
        role=(1 - c("role_missing")).mean().round(2), vac=c("vac_mean_snap_share").is_not_null().mean().round(2))
    print("share of rows with a role table and a vacated-live row:", cover.sort("position").to_dicts())
    groups = {
        "all rows (I1006)": fl,
        "return or departure weeks (H273)": fl.filter(c("g_return") | c("g_depart")),
        "  return weeks": fl.filter(c("g_return")),
        "  departure weeks": fl.filter(c("g_depart")),
        "  other weeks": fl.filter(~(c("g_return") | c("g_depart"))),
    }
    added = ROLE + VAC
    base = scored(f, ["r1"])
    full = scored(f, ["r1", *added])
    r1 = load("rungs").filter(c("rung") == "R1_half")
    fixed = f.join(load("r1_fix"), on=KEYS, how="left", maintain_order="left")
    base_fix, full_fix = scored(fixed, ["r1_fix"]), scored(fixed, ["r1_fix", *added])
    with ProcessPoolExecutor(max_workers=6) as pool:
        nulls = list(pool.map(_copy, [(s, added) for s in range(1, COPIES + 1)]))
        vac_nulls = list(pool.map(_copy, [(s, VAC) for s in range(1, COPIES + 1)]))
    only_vac = scored(f, ["r1", *VAC])
    only_role = scored(f, ["r1", *ROLE])
    for name, rows in groups.items():
        sub = lambda d: d.join(rows.select(KEYS), on=KEYS, how="semi")  # noqa: E731
        b, w, e = sub(base), sub(full), sub(bar)
        got = compare(w, b)
        null = [compare(sub(n), b)["gain"] for n in nulls]
        gvac = compare(sub(only_vac), b)
        vnull = [compare(sub(n), b)["gain"] for n in vac_nulls]
        print(f"\n== {name}: rows {w.height} ({w.height / full.height:.0%}), group-weeks "
              f"{rows.join(f.select(*KEYS, 'team', 'position'), on=KEYS).join(full.select(KEYS), on=KEYS, how='semi').unique(['game_id', 'team', 'position']).height}")
        print(f"   columns add to the lasso on R1: {fmt(got)}, largest of {COPIES} shuffled "
              f"{max(null):+.2f}%, beaten {sum(got['gain'] > x for x in null)}/{COPIES}; by season "
              f"{ {k: float(v) for k, v in season_gains(w, b).items()} }")
        print(f"   vacated-live alone {fmt(gvac)}, largest shuffled {max(vnull):+.2f}%, beaten "
              f"{sum(gvac['gain'] > x for x in vnull)}/{COPIES}; role table alone "
              f"{fmt(compare(sub(only_role), b))}")
        for label, d in (("R1 as committed", sub(r1)), ("lasso on R1", b), ("R1 + columns", w),
                         ("fixed lasso", sub(base_fix)), ("fixed + columns", sub(full_fix))):
            pos = {p: round(compare(d.filter(c("position") == p), e)["gain"], 2) for p in POSITIONS}
            print(f"   {label:16s} vs ECR bar {fmt(compare(d, e))}  by season "
                  f"{ {k: float(v) for k, v in season_gains(d, e).items()} }  {pos}")
    plant(f, groups["return or departure weeks (H273)"].select(KEYS))


def plant(f: pl.DataFrame, rows: pl.DataFrame) -> None:
    """Would a 1-point-per-sd effect of the vacated snap share be found, on the return and
    departure rows and on every row (W37)?"""
    added = ROLE + VAC
    x = c("vac_change_snap_share").fill_null(0)
    sd = f.select(x.std()).item()
    g = f.with_columns(y=c("y") + 1.0 * x / sd)
    base, full = scored(g, ["r1"]), scored(g, ["r1", *added])
    copies = [scored(shuffled(g, added, s), ["r1", *added]) for s in range(1, COPIES + 1)]
    for name, keys in (("return or departure weeks", rows), ("all rows", None)):
        sub = (lambda d: d) if keys is None else (lambda d: d.join(keys, on=KEYS, how="semi"))
        b = sub(base)
        null = [compare(sub(d), b)["gain"] for d in copies]
        print(f"planted +1.0 pt per sd of vacated snap-share change, {name}: "
              f"{fmt(compare(sub(full), b))}, largest shuffled {max(null):+.2f}%")


if __name__ == "__main__":
    main()
