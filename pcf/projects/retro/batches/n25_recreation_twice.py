"""N25 item 0: the fixed VOE recreation on the real 2016-2024 plays, one process per call; the two
outputs are then compared (`compare`). Reads through 2024; the 2025 vault stays closed.

    PYTHONPATH=src <python> projects/retro/batches/n25_recreation_twice.py <out.parquet>
    PYTHONPATH=src <python> projects/retro/batches/n25_recreation_twice.py compare <a> <b>
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

from pcf.core.seal import seal

seal()
c = pl.col
KEYS = ["game_id", "play_id", "side", "position_label"]

if sys.argv[1] == "compare":
    a, b = (pl.read_parquet(p).sort(KEYS) for p in sys.argv[2:4])
    print(f"rows {a.height:,} and {b.height:,}; same players in the same slots: {a['gsis_id'].equals(b['gsis_id'])}")
    for col in ("rating", "exp_voe", "real_voe", "y1"):
        print(f"  {col}: largest difference {float((a[col] - b[col]).abs().max()):.3g}")
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "voe" / "explore"))
    import first_look as fl

    r = fl.recreation(fl.on_field(fl.plays()))
    r.select(*KEYS, "gsis_id", "rating", "exp_voe", "real_voe", "y1").write_parquet(sys.argv[1])
