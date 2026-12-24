"""Step 3 (METHOD.md): which patterns read from the filled 2016-2018 match the true ones.
python step3.py > step3.txt"""

from __future__ import annotations

import json

import common as k
import patterns as pt
import polars as pl

c = pl.col
kept: dict[str, dict] = {}
base = {
    v: pl.concat([pl.read_parquet(k.OUT / "filled" / f"{v}_{s}.parquet") for s in k.PRACTICE])
    for v in ("H", "N")
}
scored = {v: t.filter(c("full_truth")) for v, t in base.items()}
true = pt.read(scored["H"], "on")
for v in ("H", "N"):
    for label, col in (("filled", "best_sequence"), ("snap count only", "best_share")):
        got = pt.read(scored[v], col)
        print(f"\n=== {v} {label} against true, 2016-2018 ===")
        kept[f"{v} {label}"] = {}
        for (p, side), f in got.items():
            s = pt.compare(f, true[(p, side)])
            ok = pt.kept(p, s)
            kept[f"{v} {label}"][f"{p} {side}"] = bool(ok)
            print(pt.line(p, side, s) + f"  -> {'KEEP' if ok else 'drop'}")
(k.HERE / "step3_kept.json").write_text(json.dumps(kept, indent=1), encoding="utf-8")
