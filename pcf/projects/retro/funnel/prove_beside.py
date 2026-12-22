"""Proofs for `score.py --beside winners_base.py` (written to proof/beside_*.txt and .json).

    python prove_beside.py plant <haiku|sonnet>        planted signal at 0, 0.5, 1%, through score.py end to end
    python prove_beside.py fakes <first> <last>        random columns beside the base, seeds first..last-1 (json)
    python prove_beside.py fakes_report                adds the chunks up

The plants change copies of the data in a temporary folder; the frozen files and the shared log are never written.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import polars as pl

import core
from prove import keys_frame, noise

c = pl.col
KEYS = core.KEYS
BASE = paths.FUNNEL / "winners_base.py"
PROOF = paths.FUNNEL / "proof"


def base_mse(data: dict, base_out: pl.DataFrame) -> tuple[float, float]:
    """The baseline-with-the-base's squared error per game played (both targets, targets alone)."""
    b, buse = core.split_base(base_out)
    se_o, se_t = [], []
    for t in core.fold_tables(data, keys_frame(data).with_columns(x=pl.lit(0.0)), b):
        s = int(t["s"][0])
        d = core.designs(t, s, "extras", {}, buse)
        test = t["played"].to_numpy() & (t["season"].to_numpy() == s)
        yt, yc = (t[y].to_numpy().astype(float) for y in core.TARGETS)
        se_o.append(((d["targets"]["base"] + d["carries"]["base"] - yt - yc)[test]) ** 2)
        se_t.append(((d["targets"]["base"] - yt)[test]) ** 2)
    return float(np.concatenate(se_o).mean()), float(np.concatenate(se_t).mean())


def plant(stage: str) -> None:
    data = core.load_stage(stage)
    base_out = core.base_output(BASE, data)
    mse, mse_t = base_mse(data, base_out)
    lines = [f"A planted true signal beside winners_base.py, end to end through score.py --beside ({stage}). "
             "z is added to the targets that happened and handed to the try as a column (t_z), or as part "
             "of a whole forecast (targets_pred = shipped targets + the part of z the base can't see). "
             f"Base error per game played, both targets {mse:.4f}."]  # fmt: skip
    for want in (0.0, 0.5, 1.0):
        beta = float(np.sqrt(mse * (want / 100) / (1 - want / 100)))
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            d = tmp / stage
            d.mkdir()
            rows = data["rows"].with_columns(planted_z=pl.Series(noise(data["rows"].select(KEYS), 7)))
            add = rows.select(*KEYS, add=c("planted_z") * beta)
            out = data["outcomes"].join(add, on=KEYS, how="left", maintain_order="left")
            out = out.with_columns(targets=c("targets") + c("add")).drop("add")
            rows.write_parquet(d / "rows.parquet")
            out.write_parquet(d / "outcomes.parquet")
            data["folds"].write_parquet(d / "folds.parquet")
            man = json.loads((data["dir"] / "manifest.json").read_text())
            man["files"] = {f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in man["files"]}
            (d / "manifest.json").write_text(json.dumps(man))
            whole = tmp / "planted_whole.py"
            whole.write_text('"""The planted column inside a whole forecast."""\nimport polars as pl\n\n\n'
                             'def forecast(past, now):\n    return now.select("gsis_id", "game_id", '
                             f'targets_pred=pl.col("shipped_targets") + {beta} * pl.col("planted_z"))\n')
            colf = tmp / "planted.py"
            colf.write_text('"""The planted column."""\n\n\ndef forecast(past, now):\n'
                            '    return now.select("gsis_id", "game_id", t_z="planted_z")\n')
            env = {**os.environ, "FUNNEL_HOME": str(tmp), "FUNNEL_LOG": str(tmp / "log.jsonl")}
            for label, f, level in (("column, 90%", colf, "0.90"), ("column, 98%", colf, "0.98"),
                                    ("whole forecast, 90%", whole, "0.90")):  # fmt: skip
                p = subprocess.run([sys.executable, str(paths.FUNNEL / "score.py"), str(f), "--stage", stage,
                                    "--beside", str(BASE), "--level", level], env=env, capture_output=True, text=True)  # fmt: skip
                r = json.loads((tmp / "log.jsonl").read_text().splitlines()[-1])
                if r["status"] != "ok":
                    raise RuntimeError(p.stdout + p.stderr)
                g = r["result"]["gains"]["opps"]
                lines.append(f"  {stage:6s} planted {want:.1f}%  {label:20s}: expected +{want:.2f}%, found {g[0]:+.2f}% "
                             f"({g[1]:+.2f} to {g[2]:+.2f}), copies beaten {r['result']['copies_beaten']['opps']}/19"
                             )
                print(lines[-1], flush=True)
    (PROOF / f"beside_plant_{stage}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def fakes(first: int, last: int) -> None:
    from score import low_bar

    got = []
    stages = {s: core.load_stage(s) for s in ("haiku", "sonnet")}
    keys = {s: keys_frame(d) for s, d in stages.items()}
    bases = {s: core.base_output(BASE, d) for s, d in stages.items()}
    for seed in range(first, last):
        row = {"seed": seed}
        for s, d in stages.items():
            res = core.score(d, keys[s].with_columns(t_fake=pl.Series(noise(keys[s], 1000 + seed))),
                             base_out=bases[s], level=0.98)  # fmt: skip
            g = res["gains"]["opps"]
            row[s] = {"gain": g[0], "lo98": g[1], "copies": res["copies_beaten"]["opps"], "low_bar": low_bar(res),
                      "gate98": g[1] > 0 and res["copies_beaten"]["opps"] == 19}  # fmt: skip
        got.append(row)
        print(seed, row["haiku"]["gain"], row["sonnet"]["gain"], flush=True)
    (PROOF / f"beside_fakes_{first}_{last}.json").write_text(json.dumps(got), encoding="utf-8")


def fakes_report() -> None:
    rows = []
    for f in sorted(PROOF.glob("beside_fakes_*_*.json")):
        rows += json.loads(f.read_text())
    n = len(rows)
    hk = sum(r["haiku"]["low_bar"] for r in rows)
    g_h = sum(r["haiku"]["gate98"] for r in rows)
    g_s = sum(r["sonnet"]["gate98"] for r in rows)
    both = sum(r["haiku"]["low_bar"] and r["sonnet"]["gate98"] for r in rows)
    pos_s = sum(r["sonnet"]["lo98"] > 0 for r in rows)
    lines = [f"{n} random columns (no information), each scored beside winners_base.py like any try",
             f"  the low bar on 2019-2020 (gain above 0, beats 10+ of 19): {hk} of {n} pass ({100 * hk / n:.1f}%)",
             f"  98% interval above 0 and all 19 copies, 2019-2020: {g_h} of {n}",
             f"  98% interval above 0 and all 19 copies, 2021-2022: {g_s} of {n} (interval alone: {pos_s})",
             f"  low bar on 2019-2020 and then the 98% gate on 2021-2022: {both} of {n}"]
    (PROOF / "beside_fakes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"plant": lambda: plant(sys.argv[2]), "fakes": lambda: fakes(int(sys.argv[2]), int(sys.argv[3])),
     "fakes_report": fakes_report}[sys.argv[1]]()
