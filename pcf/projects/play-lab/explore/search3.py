"""Version 1.2 targets (../RULES_V3.md): ``python search3.py targets``. Tuning is added below them."""

from __future__ import annotations

import json
import sys

import numpy as np
import polars as pl
import real
from real import OUT


def four_man(seasons_frames: dict) -> dict:
    main = pl.concat([seasons_frames[s] for s in real.MAIN])
    a = real.arrays(main)
    w = np.ones(main.height)
    t = real.numbers(a, w)[:7]
    se = real.boot(a, main["game_id"].to_numpy(), w)[:, :7].std(0)
    by = {
        s: real.numbers(real.arrays(d), np.ones(d.height))[:7] for s, d in seasons_frames.items()
    }
    floor = np.array([0.015, 0.007] + [0.04] * 5)
    tol = np.maximum.reduce([2 * se, np.abs(by[2023] - by[2024]), floor])
    run = ~a["sack"].astype(bool) & ~main["throw"].to_numpy()
    hot = a["pressure"].astype(bool) & ~a["sack"].astype(bool)
    return dict(
        n=main.height,
        target=t.tolist(),
        tol=tol.tolist(),
        scramble=[float(run[hot].mean()), float(run[~a["pressure"].astype(bool)].mean())],
        throw_q=real.clock(main).tolist(),
    )


def targets() -> None:
    every = {s: real.dropbacks(s) for s in real.MAIN}
    behind = pl.col("throw") & (pl.col("air") < 0).fill_null(False)
    versions = dict(
        all_throws={s: d.filter(pl.col("rushers") == 4) for s, d in every.items()},
        no_screens={s: d.filter((pl.col("rushers") == 4) & ~behind) for s, d in every.items()},
    )
    res = {k: four_man(v) for k, v in versions.items()}
    for k, v in res.items():
        print(f"{k:11} n {v['n']}  " + " ".join(f"{100 * x:.1f}" for x in v["target"]),
              "| bars", np.round(100 * np.array(v["tol"]), 1).tolist())
    one = json.loads((OUT / "tune2.json").read_text())
    main = pl.concat(list(every.values())).filter(pl.col("rushers").is_between(3, 6))
    share = {str(n): float((main["rushers"] == n).mean()) for n in (3, 4, 5, 6)}
    new = dict(res["no_screens"], **{k: one[k] for k in ("times", "times_tol", "times_n", "mix")})
    new.update(share=share, other=res["all_throws"])
    (OUT / "tune3.json").write_text(json.dumps(new))
    print("league rush mix", {k: round(v, 3) for k, v in share.items()})


if __name__ == "__main__":
    if sys.argv[1] == "targets":
        targets()
