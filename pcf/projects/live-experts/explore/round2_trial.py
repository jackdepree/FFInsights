"""live-experts round 2: a full run at the Saturday noon moment of 2026 week 14, never sent. It's
`live.run` itself (jobs, watchdog, heartbeat), writing to the local trial folder, and it times the
whole thing and the PC's memory.

    --plant     a crash in one model and a hang in another (the "Nothing missed silently" test),
                with the heartbeat pushed to pcf-data's test heartbeats
    --no-refresh / --workers N

Run from pcf/: PYTHONPATH=src .venv/Scripts/python.exe projects/live-experts/explore/round2_trial.py
"""

# ruff: noqa: E501
from __future__ import annotations

import argparse
import ctypes
import json
import threading
import time
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from pcf.core.seal import seal
from pcf.validation import live

ET = ZoneInfo("America/New_York")
AT = datetime(2026, 12, 12, 12, 5, tzinfo=ET).astimezone(UTC)  # week 14's Saturday run


class _Memory(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_ulong),
        ("load", ctypes.c_ulong),
        *[(n, ctypes.c_ulonglong) for n in ("total", "free", "tp", "fp", "tv", "fv", "fe")],
    ]


def used_gb() -> float:
    m = _Memory(length=ctypes.sizeof(_Memory))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return (m.total - m.free) / 1e9


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--plant", action="store_true")
    p.add_argument("--no-refresh", action="store_true")
    p.add_argument("--workers", type=int, default=live.WORKERS)
    p.add_argument("--only", nargs="*", help="job names")
    p.add_argument("--day", type=int, help="another December day, 12:05 Eastern (5: week 13's run)")
    a = p.parse_args()
    seal()
    peak = [used_gb(), used_gb()]

    def watch() -> None:
        while True:
            peak[1] = max(peak[1], used_gb())
            time.sleep(2)

    threading.Thread(target=watch, daemon=True).start()
    models = [tuple(n.split("/")) if "/" in n else (n, "") for n in a.only] if a.only else None
    extra = {}
    if a.plant:
        extra = {"plant": {"elo/margin": "crash", "elo/total": "hang"}, "test_heartbeat": True}
    t = time.perf_counter()
    try:
        at = datetime(2026, 12, a.day, 12, 5, tzinfo=ET).astimezone(UTC) if a.day else AT
        out = live.run(
            now=at,
            send=False,
            refresh=not a.no_refresh,
            models=models,
            workers=a.workers,
            label="trial",
            **extra,
        )
    except RuntimeError as err:
        print("run raised:", str(err)[:600])
        out = None
    minutes = (time.perf_counter() - t) / 60
    folder = live.trial(False) / "ledger" / "2026"
    folder = out.folder if out else sorted(folder.iterdir())[-1]
    record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    print(f"{folder}\nwhole run: {minutes:.1f} minutes with {a.workers} workers")
    print(f"memory: {peak[0]:.1f} GB used before, {peak[1]:.1f} GB at the peak")
    print(f"models written: {len(record['models'])}; failed: {list(record['failed'])}")
    for name, s in record["job_seconds"].items():
        print(f"  {name:36s} {s:7.0f}s")


if __name__ == "__main__":
    main()
