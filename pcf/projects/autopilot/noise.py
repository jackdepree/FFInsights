# ruff: noqa: E501
"""The false-pass count: the 20 noise cards, each run as written and then with the "can we see it"
step off (so a card that stops early doesn't count as a clean result). PYTHONPATH=src python projects/autopilot/noise.py"""

from pathlib import Path

from pcf.validation import kit

H = Path(__file__).resolve().parent
passed = {True: [], False: []}
for gate in (True, False):
    for card in sorted((H / "cards" / "noise").glob("*.yaml")):
        r = kit.run(card, H / "results.jsonl", H / "reports" / ("noise" if gate else "noise_nogate"), gate=gate)
        print(f"gate={gate} {r['id']} {r['verdict']} gain={100 * r.get('gain', float('nan')):+.3f}% power={r.get('power')} {r['seconds']}s", flush=True)
        if r["verdict"] == "pass":
            passed[gate].append(r["id"])
for gate, got in passed.items():
    print(f"gate={gate}: {len(got)} of 20 pass {got}")
