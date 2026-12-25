"""Freeze every final cell's forecast (METHOD.md). Refits the tuned settings on train+tune.

Cold reads only the key columns of the sealed file, never a value. Warm then reads the sealed
within and next values as inputs (the rules' "easy answers are known"). Nothing about either is
printed. Writes forecasts.parquet; shuffle 0 is the true spellings, 1-19 are shuffled copies."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import polars as pl
import torch

import models as M

c = pl.col
HERE = Path(__file__).resolve().parent
SEALED = HERE / "sealed"
KEYS = ["stat", "family", "position", "era", "question", "never_logged"]
SHUFFLES = 19


def check_sealed() -> None:
    """The sealed files are the ones written at measuring time (hashes bytes, reads nothing)."""
    for line in (SEALED / "SHA256.txt").read_text().split("\n"):
        if line.strip():
            digest, name = line.split()
            got = hashlib.sha256((SEALED / Path(name.lstrip("*")).name).read_bytes()).hexdigest()
            assert got == digest, name


def forecasts(way: str, train, targets, sp, coder, chosen) -> pl.DataFrame:
    warm = way == "warm"
    keys = targets.select(KEYS)
    out = []

    def keep(model, shuffle, pred):
        out.append(keys.with_columns(way=pl.lit(way), model=pl.lit(model),
                                     shuffle=pl.lit(shuffle), forecast=pl.Series(pred)))

    keep("rival", 0, (M.Line(train) if warm else M.Mean(train)).predict(targets))
    for name in M.LADDER:
        setting = chosen["settings"][name]
        for seed in range(0, 1 if name == "mean" else SHUFFLES + 1):
            words = sp if seed == 0 else M.shuffled(sp, seed)
            keep(name, seed, M.build(name, train, targets, words, coder, warm,
                                     setting).predict(targets))
        print(way, name, "frozen", flush=True)
    return pl.concat(out).with_columns(chosen=c("model") == chosen["chosen"])


def main() -> None:
    torch.set_num_threads(6)
    check_sealed()
    chosen = json.loads((HERE / "chosen.json").read_text(encoding="utf-8"))
    opened = pl.read_csv(HERE / "cells_open.csv")
    sp = M.spellings()
    coder = M.Coder(sp)

    keys = pl.read_parquet(SEALED / "final_values.parquet", columns=KEYS)
    cold = forecasts("cold", opened, keys, sp, coder, chosen["cold"])

    train = M.with_easy(opened, opened).filter(c("question").is_in(M.HARD))
    targets = M.with_easy(keys.filter(c("question").is_in(M.HARD)),
                          pl.read_parquet(SEALED / "final_easy.parquet"))
    warm = forecasts("warm", train, targets, sp, coder, chosen["warm"])

    frozen = pl.concat([cold, warm])
    assert frozen["forecast"].is_finite().all()
    frozen.with_columns(c("forecast").round(5)).write_parquet(HERE / "forecasts.parquet",
                                                           compression="zstd")
    print("cold cells", keys.height, "| warm cells", targets.height,
          "| never-logged", int(keys["never_logged"].sum()), "| rows", frozen.height)


if __name__ == "__main__":
    main()
