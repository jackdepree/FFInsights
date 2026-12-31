"""Write viewer_v41.html and positions_v41.txt: the six plays of version 4's page (same luck), with
4.1's four switches on. ``python page_v41.py``."""

from __future__ import annotations

import json
from pathlib import Path

import full
import numpy as np
from page_v4 import QB, SEED, one

HERE = Path(__file__).parent
OLD = "too many passes are caught, and deep balls fly too far."
NEW = "the quarterback throws deep far too often, and outs and ins are caught too much."


def main() -> None:
    data = full.inputs()
    far = np.inf if json.loads((HERE / "lab_v41.json").read_text())["rule_removed"] else None
    plays, text = [], []
    for c, man in enumerate((True, False)):
        dr = full.draws(3, SEED + c)
        for k in range(3):
            play, lines = one(dr, k, man, data, sw=full.ALL, far=far)
            plays.append(play)
            text += [f"\nPlay {len(plays)}"] + lines
    out = dict(build="v4.1", step=full.DT, sideline=full.FIELD, qbs=[QB] * 6, plays=plays)
    html = (HERE / "viewer_template_v4.html").read_text(encoding="utf-8")
    assert html.count("/*DATA*/null") == 1 and html.count(OLD) == 1
    html = html.replace(OLD, NEW).replace("/*DATA*/null", json.dumps(out, separators=(",", ":")))
    (HERE / "viewer_v41.html").write_text(html, encoding="utf-8", newline="\n")
    (HERE / "positions_v41.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    for p in plays:
        print(p["name"], "|", p["outcome"])
        for line in p["caption"]:
            print("   ", line)


if __name__ == "__main__":
    main()
