"""Step 1 (METHOD.md): the backward fill of 2016-2018 against the truth, beside the shipped
forward map on 2019-2024 and the snap share alone. python step1.py > step1.txt"""

from __future__ import annotations

import common as k
import numpy as np
import polars as pl

from pcf.experts.participation_live import score

c = pl.col
FORWARD = f"{k.DATA}/interim/participation_live_build/scored_2019_2024.parquet"
B = 1000
SIDES = ("offense", "defense")


def per_game(t: pl.DataFrame, side: str, col: str) -> np.ndarray:
    """(hits, plays x 11) per game on scored play-sides."""
    g = (
        t.filter(c("full_truth") & (c("side") == side))
        .group_by("game_id", "play_id")
        .agg(hit=(c(col) & (c("on") == 1)).sum())
        .group_by("game_id")
        .agg(h=c("hit").sum(), n=pl.len() * 11)
        .sort("game_id")
    )
    return g.select("h", "n").to_numpy().astype(float)


def boot(a: np.ndarray, rng) -> np.ndarray:
    i = rng.integers(0, len(a), (B, len(a)))
    s = a[i].sum(1)
    return 100 * s[:, 0] / s[:, 1]


def point(a: np.ndarray) -> float:
    return 100 * a[:, 0].sum() / a[:, 1].sum()


forward = pl.read_parquet(
    FORWARD,
    columns=["game_id", "play_id", "side", "season", "on", "full_truth", "pinned", "group",
             "p_sequence", "p_share", "best_sequence", "best_share", "top_sequence"],
)  # fmt: skip
assert forward["season"].max() <= 2024
filled = {
    v: pl.concat([pl.read_parquet(k.OUT / "filled" / f"{v}_{s}.parquet") for s in k.PRACTICE])
    for v in ("H", "N")
}

print("Share of each play's true 11 named (%), play-sides with a complete true lineup.\n")
for v, t in filled.items():
    for kind, col in (("sequence", "best_sequence"), ("share", "best_share"),
                      ("sequence", "likeliest_sequence")):  # fmt: skip
        sc = score.per_play(t, kind, col)
        print(f"backward {v} 2016-18 {col:20s}" + "  ".join(
            f"{s}: of_11 {100 * sc[f'{s}_of_11']:.2f} open {100 * sc[f'{s}_open_right']:.2f} "
            f"log loss {sc[f'{s}_log_loss']:.4f}" for s in SIDES))  # fmt: skip
for kind, col in (("sequence", "best_sequence"), ("share", "best_share"),
                  ("sequence", "top_sequence")):  # fmt: skip
    sc = score.per_play(forward, kind, col)
    print(f"forward 2019-24 {col:22s}" + "  ".join(
        f"{s}: of_11 {100 * sc[f'{s}_of_11']:.2f} open {100 * sc[f'{s}_open_right']:.2f} "
        f"log loss {sc[f'{s}_log_loss']:.4f}" for s in SIDES))  # fmt: skip

print("\nBy season (of_11, best lineup): offense / defense")
for v, t in filled.items():
    for s in k.PRACTICE:
        d = t.filter(c("season") == s)
        a = score.per_play(d, "sequence", "best_sequence")
        b = score.per_play(d, "share", "best_share")
        print(f"  backward {v} {s}: {100 * a['offense_of_11']:.2f} / {100 * a['defense_of_11']:.2f}"
              f"   share {100 * b['offense_of_11']:.2f} / {100 * b['defense_of_11']:.2f}")  # fmt: skip
for s in k.TRAIN:
    a = score.per_play(forward.filter(c("season") == s), "sequence", "best_sequence")
    print(f"  forward {s}: {100 * a['offense_of_11']:.2f} / {100 * a['defense_of_11']:.2f}")

print("\nPass rule: backward >= forward - 2.0 and > snap share. 95% intervals, games resampled.")
rng = np.random.default_rng(k.SEED)
for v, t in filled.items():
    for side in SIDES:
        a, s = per_game(t, side, "best_sequence"), per_game(t, side, "best_share")
        f = per_game(forward, side, "best_sequence")
        d = boot(a, rng) - boot(f, rng)
        i = rng.integers(0, len(a), (B, len(a)))
        ds = 100 * (a[i].sum(1)[:, 0] - s[i].sum(1)[:, 0]) / a[i].sum(1)[:, 1]
        gap, over = point(a) - point(f), point(a) - point(s)
        ok = gap >= -2.0 and over > 0
        print(
            f"  {v} {side}: backward {point(a):.2f}, forward {point(f):.2f}, gap {gap:+.2f} "
            f"[{np.quantile(d, 0.025):+.2f}, {np.quantile(d, 0.975):+.2f}]; over snap share "
            f"{over:+.2f} [{np.quantile(ds, 0.025):+.2f}, {np.quantile(ds, 0.975):+.2f}] -> "
            f"{'PASS' if ok else 'FAIL'}"
        )

print("\nOpen spots right by position (best lineup): backward H / forward")
for name, col_b, col_f in (("by group", "best_sequence", "best_sequence"),):
    a = score.by_group(filled["H"], "sequence", col_b)
    b = score.by_group(forward, "sequence", col_f)
    j = a.join(b, on=["side", "group"], suffix="_fwd")
    for r in j.sort("side", "group").iter_rows(named=True):
        print(f"  {r['side']:8s}{r['group']:6s} {100 * r['open_right']:.1f} / "
              f"{100 * r['open_right_fwd']:.1f}  (open cells {r['open_cells']})")  # fmt: skip
