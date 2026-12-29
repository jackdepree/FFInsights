"""The planted check. Run one test at a time: python plant.py int|fumble|line|inches|coach|market"""

import json
import sys
from pathlib import Path

import build
import common as c
import numpy as np

HERE = Path(__file__).parent


def run(which):
    if which in ("int", "fumble"):
        items, _ = build.bounce(which)
    elif which == "line":
        items = build.spot_items(build.goal_line())
    elif which == "inches":
        items = build.inches()[0]
    elif which == "coach":
        items = build.coach()[0]
    else:
        items = build.market()[0]
    nulls, draws, sizes, names = [], [], [], []
    for name, it in items.items():
        if which == "inches":
            null = c.gap(it["y"], it["x"], build.unit_deals(it, c.B, 1))
            drawn = c.gap(it["y"], it["x"], build.unit_deals(it, c.DRAWS, 1001))
        else:
            null, drawn = c.null_and_draws(it["y"], it["x"], it["t"], it["strata"])
        nulls.append(null)
        draws.append(drawn)
        sizes.append(it["size"])
        names.append(name)
    if which == "line":  # the extra yard: the gap at the 1 minus the gap at the 2
        i, j = names.index("runpass1"), names.index("runpass2")
        nulls.append(nulls[i] - nulls[j])
        draws.append(draws[i] - draws[j])
        sizes.append(8.0)
        names.append("extra_yard")
    found, false, bar = c.planted(nulls, draws, sizes)
    out = {
        n: dict(
            planted=s,
            found=f,
            spread=float(nl.std()),
            rows=int(np.isfinite(items[n]["y"]).sum()) if n in items else None,
        )
        for n, s, f, nl in zip(names, sizes, found, nulls, strict=True)
    }
    out["false_alarms"] = false
    out["bar"] = bar
    path = HERE / "plant.json"
    all_ = json.loads(path.read_text()) if path.exists() else {}
    all_[which] = out
    path.write_text(json.dumps(all_, indent=1))
    print(which, json.dumps(out, indent=1))


if __name__ == "__main__":
    run(sys.argv[1])
