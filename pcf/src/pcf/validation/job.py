"""One model's forecast in its own process (`python -m pcf.validation.job spec.json`), started and
watched by the live run (`pcf.validation.live.run_jobs`, decision 0084).

The spec names the job, the mode (`forecast` or `replay`), the moment, the run's name and where to
leave the rows. A job never writes to the ledger: it saves each model's rows and details, and the
run writes them. An expert job is one `project/variant`; an adapter job (`live.ADAPTERS`) runs an
expert's own pipeline and may leave several models, and may read the rows of the jobs it needs
(`live.NEEDS`).
"""

from __future__ import annotations

import importlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from pcf.core.contract import find
from pcf.core.jobs import peak_memory
from pcf.data.gateway import Gateway
from pcf.validation import live

PEAK = live.PEAK


def outputs(spec: dict) -> list[live.Output]:
    name, run_id = spec["name"], spec["run_id"]
    now = datetime.fromisoformat(spec["now"])
    gateway = Gateway()
    if name in live.ADAPTERS:
        adapter = importlib.import_module(live.ADAPTERS[name])
        needs = {n: live.load_outputs(Path(f)) for n, f in spec.get("needs", {}).items()}
        if spec["mode"] == "replay":
            return adapter.replay(gateway, spec["weeks"], now, run_id, needs)
        return adapter.forecast(gateway, now, run_id, needs)
    project, _, variant = name.partition("/")
    expert = find(project, variant or None)()
    if spec["mode"] == "replay":
        return live.expert_replay(expert, gateway, spec["weeks"], now, run_id)
    return live.expert_forecast(expert, gateway, now, run_id)


def main(argv: list[str]) -> int:
    spec = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    planted = spec.get("plant")
    if planted == "crash":
        raise RuntimeError("planted crash")
    if planted == "hang":
        while True:
            time.sleep(60)
    for out in outputs(spec):
        live.save_output(Path(spec["out"]), out)
    peak = peak_memory()
    if peak is not None:
        print(f"{PEAK} {peak:.2f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
