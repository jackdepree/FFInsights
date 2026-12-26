"""Freeze the forecasts (METHOD.md): refit the tuned settings on train + tune links and forecast
every other input row. Writes forecasts.parquet, one column per forecast:

zero, average, smart, smart_literal | ridge, lowrank, trees, network | <model>_shuffle01..19 |
<chosen>_share10_draw0..4, <chosen>_share30_..., smart_share10_..., smart_share30_..."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl
import torch

import link_models as M

c = pl.col
HERE = Path(__file__).resolve().parent
SHUFFLES = 19


def main() -> None:
    torch.set_num_threads(6)
    labelled, targets = M.load()
    chosen = json.loads((HERE / "chosen.json").read_text(encoding="utf-8"))
    variant = tuple(chosen["smart"])
    sp = M.spellings()
    coder = M.Coder(sp)

    out = {"zero": M.Zero(labelled).predict(targets),
           "average": M.Average(labelled).predict(targets),
           "smart": M.Smart(labelled, variant).predict(targets),
           "smart_literal": M.Smart(labelled, ("next", False)).predict(targets)}
    for name in M.LADDER:
        setting = chosen["settings"][name]
        for seed in range(SHUFFLES + 1):
            words = sp if seed == 0 else M.shuffled(sp, seed)
            key = name if seed == 0 else f"{name}_shuffle{seed:02d}"
            out[key] = M.CLASSES[name](labelled, words, coder, variant,
                                       **setting).predict(targets)
        print(name, "frozen", flush=True)
    best = chosen["chosen"]
    for share in (0.1, 0.3):
        for d in range(5):
            sub = labelled.sample(fraction=share, seed=d)
            tag = f"share{int(share * 100)}_draw{d}"
            out[f"{best}_{tag}"] = M.CLASSES[best](sub, sp, coder, variant,
                                                   **chosen["settings"][best]).predict(targets)
            out[f"smart_{tag}"] = M.Smart(sub, variant).predict(targets)

    assert all(np.isfinite(v).all() for v in out.values())
    keys = targets.select("position", "a", "b", "part", "ceo", "family_a", "family_b",
                          "excluded")
    frozen = keys.with_columns([pl.Series(k, v).round(5).cast(pl.Float32)
                                for k, v in out.items()])
    frozen.write_parquet(HERE / "forecasts.parquet", compression="zstd")
    print("forecast rows", frozen.height, "| forecast columns", len(out),
          "| trained on", labelled.height, "links")
    print(frozen.group_by("part", "ceo", "excluded").len().sort("part", "ceo", "excluded"))


if __name__ == "__main__":
    main()
