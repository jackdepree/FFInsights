"""Publish the corrected VOE table (job_values version 3): the normal build, logged as a new run, with
its report written beside this project so version 1's `voe/build/report.txt` stays as it was.

    python projects/player-or-team/run_voe_v3.py
"""

from pathlib import Path

from pcf.experts.voe import run

run.REPORT = Path(__file__).resolve().parent / "voe_v3" / "report.txt"
run.REPORT.parent.mkdir(parents=True, exist_ok=True)
run.main([])
