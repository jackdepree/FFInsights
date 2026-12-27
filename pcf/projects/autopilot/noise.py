# ruff: noqa: E501
"""The false-pass count: 20 noise cards, each run as written and then with the "can we see it" step
off (so a card that stops early doesn't count as a clean result).

    PYTHONPATH=src python projects/autopilot/noise.py noise|noise_on_off [log]

`noise`: an added column of random numbers. `noise_on_off`: a label of random men."""

import sys
from pathlib import Path

from pcf.validation import kit

H = Path(__file__).resolve().parent
folder = sys.argv[1]
log = Path(sys.argv[2]) if len(sys.argv) > 2 else H / "results.jsonl"
passed, stopped = {True: [], False: []}, []
for gate in (True, False):
    for card in sorted((H / "cards" / folder).glob("*.yaml")):
        r = kit.run(card, log, H / "reports" / (folder if gate else f"{folder}_nogate"), gate=gate)
        print(f"gate={gate} {r['id']} {r['verdict']} gain={r.get('gain', float('nan')):+.5f} power={r.get('power')} {r['seconds']}s", flush=True)
        if r["verdict"] == "pass":
            passed[gate].append(r["id"])
        if r["verdict"] == "cannot_see":
            stopped.append(r["id"])
for gate, got in passed.items():
    print(f"gate={gate}: {len(got)} of 20 pass {got}")
print(f"stopped: {stopped}")
