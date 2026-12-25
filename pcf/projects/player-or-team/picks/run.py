"""The real numbers for H343 to H346 (PICKS_RULES.md, METHOD.md), run once.

Run from pcf/ like build.py: `python projects/player-or-team/picks/run.py`. Writes
results_stats.csv, results_gaps.csv and results_positions.csv beside itself. `--dry` scrambles
each row's next season first (to try the code on made-up outcomes) and writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

import analyze as A
import build as B

c = pl.col
HERE = Path(__file__).resolve().parent
NEAR = {"receiver": ("target_share", "yard_share"), "rusher": ("pressure_rate", "qb_hit_rate")}


def scramble(p: pl.DataFrame, seed: int = 1) -> pl.DataFrame:
    ys = [x for x in p.columns if x.startswith("y_")]
    take = np.random.default_rng(seed).permutation(p.height)
    return p.drop(ys).hstack(p.select(ys)[take])


def stat_rows(mv: pl.DataFrame, st: pl.DataFrame, stats: list[str]) -> tuple[list[dict], dict]:
    """Per stat: mover r and its interval, stayer r, share kept; and the paired draws of both
    (over every player) for the share-kept gaps."""
    xm, ym, pm = A.arrays(mv, stats)
    xs, ys, ps = A.arrays(st, stats)
    movers = np.unique(pm)
    s_mv = A.sums(xm, ym, pm, movers)
    point_mv = A.corr(s_mv.sum(0))
    boot_mv = A.boot(A.draws(len(movers)), s_mv)

    everyone = np.unique(np.concatenate([pm, ps]))
    w = A.draws(len(everyone), seed=A.SEED + 1)
    s_all_mv, s_all_st = A.sums(xm, ym, pm, everyone), A.sums(xs, ys, ps, everyone)
    point_st = A.corr(s_all_st.sum(0))
    both = {"point_mv": point_mv, "point_st": point_st, "boot_mv": boot_mv,
            "all_mv": A.boot(w, s_all_mv), "all_st": A.boot(w, s_all_st)}  # fmt: skip
    rows = []
    for j, s in enumerate(stats):
        lo, hi = A.interval(boot_mv[:, j])
        m, t = B.both(mv, s), B.both(st, s)
        rows.append({
            "stat": s, "name": B.NAMES[s], "mover_r": point_mv[j], "lo": lo, "hi": hi,
            "stayer_r": point_st[j],
            "share_kept": point_mv[j] / point_st[j] if point_st[j] >= A.STAYER_BAR else None,
            "movers": m.height, "mover_players": m["gsis_id"].n_unique(), "stayers": t.height,
            "first_season": m["season"].min(), "last_pair_season": m["season"].max() + 1,
        })  # fmt: skip
    return rows, both


def gap_row(point: np.ndarray, boot: np.ndarray, stats: list[str], picks: list[str], way: str) -> dict:
    mine = np.array([s in picks for s in stats])
    g = float(A.gap(point, mine, way))
    lo, hi = A.interval(A.gap(boot, mine, way))
    return {"gap": g, "lo": lo, "hi": hi, "call": A.call(g, lo, hi),
            "picks_avg": float(point[mine].mean()), "rest_avg": float(point[~mine].mean())}  # fmt: skip


def gaps(hunch: str, stats: list[str], got: dict) -> list[dict]:
    """The deciding gap, the same on the share kept, and with near twins (and the stand-in) out."""
    kind, picks, way = B.PICKS[hunch]
    index = {s: j for j, s in enumerate(stats)}

    def on(reading: str, keep: list[str], point: np.ndarray, boot: np.ndarray, left: list[str]) -> dict:
        j = [index[s] for s in keep]
        return {"test": hunch, "reading": reading, "left_out": ", ".join(left),
                **gap_row(point[j], boot[:, j], keep, picks, way)}  # fmt: skip

    out = [on("mover correlation (decides)", stats, got["point_mv"], got["boot_mv"], [])]
    with np.errstate(invalid="ignore", divide="ignore"):
        kept = got["point_mv"] / got["point_st"]
        kept_boot = got["all_mv"] / got["all_st"]
    ok = [s for s in stats if got["point_st"][index[s]] >= A.STAYER_BAR]
    low = [s for s in stats if s not in ok]
    if set(ok) & set(picks) and set(ok) - set(picks):
        out.append(on("share kept", ok, kept, kept_boot, low))
    drop = [*NEAR[kind], *(["rush_share"] if kind == "rusher" else [])]
    for s in drop:
        keep = [x for x in stats if x != s]
        out.append(on(f"without {B.NAMES[s]}", keep, got["point_mv"], got["boot_mv"], [s]))
    return out


def ranks(rows: list[dict]) -> list[dict]:
    order = sorted(rows, key=lambda r: -r["mover_r"])
    return [{**r, "rank": i + 1} for i, r in enumerate(order)]


def results(seasons: dict, dry: bool = False) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    stat_out, gap_out, pos_out = [], [], []
    for kind, stats in (("receiver", B.RECEIVER_STATS), ("rusher", B.RUSHER_STATS)):
        p = B.pairs(seasons[kind], kind, [*stats, *B.SIDE[kind]])
        if dry:
            p = scramble(p)
        mv, st, shared = A.samples(p, stats)
        rows, got = stat_rows(mv, st, stats)
        side, _ = stat_rows(mv, st, B.SIDE[kind])
        for r in [*ranks(rows), *side]:
            stat_out.append({"list": kind, "shared_sample": shared, "rank": r.get("rank"),
                             **{k: v for k, v in r.items() if k != "rank"}})  # fmt: skip
        hunches = [h for h, v in B.PICKS.items() if v[0] == kind]
        for h in hunches:
            gap_out += gaps(h, stats, got)
        # each position on its own, the same rules
        for group in sorted(p["group"].unique()):
            gm, gs = mv.filter(c("group") == group), st.filter(c("group") == group)
            rows, got = stat_rows(gm, gs, stats)
            for r in ranks(rows):
                pos_out.append({"list": kind, "group": group, "what": r["stat"], "value": r["mover_r"],
                                "lo": r["lo"], "hi": r["hi"], "stayer_r": r["stayer_r"],
                                "movers": r["movers"], "call": None})  # fmt: skip
            for h in hunches:
                g = gaps(h, stats, got)[0]
                pos_out.append({"list": kind, "group": group, "what": f"gap {h}", "value": g["gap"],
                                "lo": g["lo"], "hi": g["hi"], "stayer_r": None,
                                "movers": gm.height, "call": g["call"]})  # fmt: skip
    return (pl.DataFrame(stat_out, infer_schema_length=None), pl.DataFrame(gap_out),
            pl.DataFrame(pos_out, infer_schema_length=None))  # fmt: skip


def main() -> None:
    dry = "--dry" in sys.argv
    pl.Config.set_tbl_rows(100)
    pl.Config.set_tbl_cols(16)
    pl.Config.set_tbl_width_chars(220)
    pl.Config.set_float_precision(3)
    pl.Config.set_fmt_str_lengths(45)
    stats, gap, pos = results(B.build_all(), dry)
    for name, frame in (("stats", stats), ("gaps", gap), ("positions", pos)):
        if not dry:
            frame.write_csv(HERE / f"results_{name}.csv", float_precision=4)
        print(f"\n== {name}{' (DRY: scrambled)' if dry else ''}")
        print(frame.drop("name", strict=False))


if __name__ == "__main__":
    main()
