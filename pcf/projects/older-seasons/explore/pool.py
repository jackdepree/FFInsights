"""Run several single-process jobs at once, at most 3 workers of 2 threads (half the machine's
cores or fewer). python pool.py "fill.py season 2013 N" "fill.py season 2014 H" ..."""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

env = dict(os.environ)
for v in ("POLARS_MAX_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    env[v] = "2"


def run(job: str) -> int:
    code = subprocess.run([sys.executable, *job.split()], env=env).returncode
    print(f"EXIT {code}: {job}", flush=True)
    return code


with ThreadPoolExecutor(3) as ex:
    codes = list(ex.map(run, sys.argv[1:]))
print("ALL DONE", sum(x != 0 for x in codes), "failed", flush=True)
sys.exit(1 if any(codes) else 0)
