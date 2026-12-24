"""Step 4 (METHOD.md): 2013-2015 filled against 2016-2018 filled the same way, for the patterns
step 3 kept. All play-sides in both. python step4.py > step4.txt"""

from __future__ import annotations

import json

import common as k
import numpy as np
import patterns as pt
import polars as pl
from fill import base_grid

c = pl.col
BLOCKS = {"old": k.OLD, "new": k.PRACTICE}
kept = json.loads((k.HERE / "step3_kept.json").read_text())["H filled"]
ONLY = {tuple(x.split()) for x, ok in kept.items() if ok}


def filled(v: str, seasons) -> pl.DataFrame:
    return pl.concat([pl.read_parquet(k.OUT / "filled" / f"{v}_{s}.parquet") for s in seasons])


def true_read(seasons) -> dict:
    t = pl.concat([base_grid(s).filter(c("full_truth")) for s in seasons], how="vertical_relaxed")
    return pt.read(t, "on", ONLY)


def stat(f: pl.DataFrame, pattern: str, which: str) -> float:
    x = f["value"].to_numpy()
    return float(x.std(ddof=1)) if which == "sd" else float(x.mean())


def ratio(old: pl.DataFrame, new: pl.DataFrame, which: str) -> tuple[float, np.ndarray]:
    """old / new of the spread or mean, with a 95% interval from team-seasons resampled within
    each block."""
    rng = np.random.default_rng(k.SEED)
    parts = []
    for f in (old, new):
        groups = [g["value"].to_numpy() for _, g in f.group_by("team", "season", maintain_order=True)]
        fn = (lambda a: a.std(ddof=1)) if which == "sd" else np.mean
        boots = np.array([
            fn(np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]))
            for _ in range(pt.B)
        ])  # fmt: skip
        parts.append((stat(f, "", which), boots))
    return parts[0][0] / parts[1][0], np.quantile(parts[0][1] / parts[1][1], [0.025, 0.975])


def repeat(f: pl.DataFrame, seasons) -> tuple[float, int]:
    """Correlation of a unit's number one season with its number the next, within the block."""
    nxt = f.select("team", "unit", season=c("season") - 1, later=c("value"))
    j = f.join(nxt, on=["team", "unit", "season"]).sort(pt.UNIT)
    if j.height < 10:
        return float("nan"), j.height
    return float(np.corrcoef(j["value"], j["later"])[0, 1]), j.height


if not ONLY:
    print("No pattern was kept at step 3: nothing to compare.")
else:
    result: dict = {}
    for v in ("H", "N"):
        got = {b: pt.read(filled(v, s), "best_sequence", ONLY) for b, s in BLOCKS.items()}
        print(f"\n=== version {v}: 2013-15 filled / 2016-18 filled ===")
        for key in sorted(ONLY):
            o, n = got["old"][key], got["new"][key]
            sd, sd_q = ratio(o, n, "sd")
            mean, mean_q = ratio(o, n, "mean")
            ro, no = repeat(o, k.OLD)
            rn, nn = repeat(n, k.PRACTICE)
            signed = key[0] in pt.SIGNED
            size = 0.9 <= sd <= 1.1 and (signed or 0.9 <= mean <= 1.1)
            rep = not (ro < rn - 0.10) and not (rn < ro - 0.10)
            same = size and rep
            result.setdefault(f"{key[0]} {key[1]}", {})[v] = bool(same)
            print(
                f"{key[0]} {key[1]:8s} old mean {stat(o, '', 'mean'):+.3f} SD {stat(o, '', 'sd'):.3f}"
                f" | new {stat(n, '', 'mean'):+.3f} SD {stat(n, '', 'sd'):.3f} | spread x{sd:.2f} "
                f"[{sd_q[0]:.2f},{sd_q[1]:.2f}]"
                + ("" if signed else f" mean x{mean:.2f} [{mean_q[0]:.2f},{mean_q[1]:.2f}]")
                + f" | repeat {ro:.2f} (n {no}) vs {rn:.2f} (n {nn}) -> "
                + ("same" if same else "differs") + ("" if size else " [size]")
                + ("" if rep else " [repeat]")
            )  # fmt: skip
    print("\nThe league's own drift, true lineups: 2016-18 / 2019-21")
    a, b = true_read(k.PRACTICE), true_read((2019, 2020, 2021))
    for key in sorted(ONLY):
        print(
            f"{key[0]} {key[1]:8s} mean {stat(a[key], '', 'mean'):+.3f} / "
            f"{stat(b[key], '', 'mean'):+.3f}  SD {stat(a[key], '', 'sd'):.3f} / "
            f"{stat(b[key], '', 'sd'):.3f}  repeat {repeat(a[key], k.PRACTICE)[0]:.2f} / "
            f"{repeat(b[key], (2019, 2020, 2021))[0]:.2f}"
        )
    print("\nVerdict (same under H and N):")
    for key, d in sorted(result.items()):
        word = "looks the same" if d["H"] and d["N"] else (
            "differs" if not d["H"] and not d["N"] else "unclear: depends on the habits")  # fmt: skip
        print(f"  {key}: {word}")
    (k.HERE / "step4_result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
