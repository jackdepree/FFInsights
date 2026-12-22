"""Time and memory of scores, alone and at once (`python measure.py`), written to proof/time.txt.

Writes to a throwaway log. Memory is the resident size of each score and its worker process,
sampled 20 times a second (needs psutil).
"""

from __future__ import annotations

import paths  # noqa: I001

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil


def main() -> None:
    lines = [f"{os.cpu_count()} logical cores, {psutil.virtual_memory().total / 1e9:.1f} GB; "
             f"{paths.THREADS} threads per score"]  # fmt: skip
    ex = paths.FUNNEL / "examples"
    runs = [
        ("one light try (e4_pie, sonnet)", ["e4_pie"], "sonnet"),
        ("one model-fitting try (e6_trees, sonnet)", ["e6_trees"], "sonnet"),
        ("two at once (e6_trees, e3_lookalikes, sonnet)", ["e6_trees", "e3_lookalikes"], "sonnet"),
        ("four at once (haiku)", ["e6_trees", "e3_lookalikes", "e2_compression", "e1_memory"], "haiku"),
    ]
    for label, tries, stage in runs:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.jsonl"
            env = {**os.environ, "FUNNEL_LOG": str(log)}
            free = psutil.virtual_memory().available / 1e9
            busy = psutil.cpu_percent(1.0)
            t0 = time.time()
            ps = [psutil.Popen([sys.executable, str(paths.FUNNEL / "score.py"), str(ex / f"{t}.py"), "--stage", stage],
                               env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for t in tries]  # fmt: skip
            peak = 0
            while any(p.poll() is None for p in ps):
                total = 0
                for p in ps:
                    try:
                        total += sum(q.memory_info().rss for q in [p, *p.children(recursive=True)])
                    except psutil.Error:
                        pass
                peak = max(peak, total)
                time.sleep(0.05)
            recs = [json.loads(x) for x in log.read_text().splitlines()]
            lines.append(
                f"{label}: wall {time.time() - t0:.1f} s, each {', '.join(str(r['seconds']) for r in recs)} s, "
                f"peak memory together {peak / 1e9:.2f} GB, statuses {[r['status'] for r in recs]} "
                f"(machine before: {busy:.0f}% busy, {free:.1f} GB free)"
            )
            print(lines[-1], flush=True)
    (paths.FUNNEL / "proof" / "time.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
