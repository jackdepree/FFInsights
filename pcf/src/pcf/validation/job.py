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
import traceback
from datetime import datetime
from pathlib import Path

from pcf.core.contract import find
from pcf.core.jobs import peak_memory
from pcf.data.gateway import Gateway
from pcf.validation import live
from pcf.validation.share import share

PEAK = live.PEAK


def adapter_outputs(spec: dict, gateway: Gateway) -> list[live.Output]:
    now, run_id = datetime.fromisoformat(spec["now"]), spec["run_id"]
    adapter = importlib.import_module(live.ADAPTERS[spec["name"]])
    needs = {
        model: [o for o in live.load_outputs(Path(folder)) if o.model == model]
        for model, folder in spec["needs"].items()
    }
    if spec["mode"] == "replay":
        return adapter.replay(gateway, spec["weeks"], now, run_id, needs)
    return adapter.forecast(gateway, now, run_id, needs)


def run_experts(spec: dict, gateway: Gateway) -> dict[str, str]:
    """Each of the job's models in turn, saved as soon as it's made. One that crashes doesn't stop
    the others; returns what crashed and why."""
    now, run_id = datetime.fromisoformat(spec["now"]), spec["run_id"]
    experts, errors = {}, {}
    for model in spec["models"]:
        project, _, variant = model.partition("/")
        try:
            experts[model] = find(project, variant)()
        except Exception as err:
            traceback.print_exc()
            errors[model] = f"crashed: {err!r}"
    if len(spec["models"]) > 1:
        share(spec["name"])
    for model, expert in experts.items():
        try:
            planted(spec["plant"].get(model))
            if spec["mode"] == "replay":
                made = live.expert_replay(expert, gateway, spec["weeks"], now, run_id)
            else:
                made = live.expert_forecast(expert, gateway, now, run_id)
            for out in made:
                live.save_output(Path(spec["out"]), out)
            print(f"made {model}", flush=True)
        except Exception as err:
            traceback.print_exc()
            errors[model] = f"crashed: {err!r}"
    return errors


def planted(kind: str | None) -> None:
    """The watchdog's test."""
    if kind == "crash":
        raise RuntimeError("planted crash")
    if kind == "hang":
        while True:
            time.sleep(60)


def main(argv: list[str]) -> int:
    spec = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    gateway = Gateway()
    errors: dict[str, str] = {}
    if spec["name"] in live.ADAPTERS:
        for out in adapter_outputs(spec, gateway):
            live.save_output(Path(spec["out"]), out)
    else:
        errors = run_experts(spec, gateway)
    if errors:
        (Path(spec["out"]) / "errors.json").write_text(json.dumps(errors), encoding="utf-8")
    peak = peak_memory()
    if peak is not None:
        print(f"{PEAK} {peak:.2f}", flush=True)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
