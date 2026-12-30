# ruff: noqa: E501
"""Runs the second batch of rows. CC_NEW=old reproduces, 2024 is the dry run, 2025 the one read.

    python projects/retro/close_calls/run2.py rows_a [ids]
"""

from __future__ import annotations

import importlib
import math
import sys
import time
import traceback

import reader as R

mod = importlib.import_module(sys.argv[1])
for name, (fn, sign) in mod.ROWS.items():
    if sys.argv[2:] and name not in sys.argv[2:]:
        continue
    t = time.time()
    try:
        value, n, note = fn()
    except Exception:
        print(f"{name}: FAILED TO RUN")
        traceback.print_exc()
        continue
    if R.MODE == "old":
        print(f"{name}: old {value:+.4f} on {n} cases (first published {mod.OLDVAL[name]:+.4f}); {note}", flush=True)
    else:
        kept = "not scored" if math.isnan(value) else ("yes" if value * sign > 0 else "no")
        print(f"{name}: {R.NEW} alone {value:+.4f} on {n} cases; keeps its lean: {kept}; {note}", flush=True)
    print(f"   ({time.time() - t:.0f}s)", file=sys.stderr)
