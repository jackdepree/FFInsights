"""Write viewer_v42.html and positions_v42.txt: the same six plays (same luck) under version 4.2.
``python page_v42.py``."""

from __future__ import annotations

import json
from pathlib import Path

import full
import numpy as np
from page_v4 import QB, SEED, one

HERE = Path(__file__).parent
OLD = "too many passes are caught, and deep balls fly too far."
NEW = "the quarterback throws too soon, and most routes are caught too often."


def main() -> None:
    data = full.inputs()
    plays, text = [], []
    for c, man in enumerate((True, False)):
        dr = full.draws(3, SEED + c)
        for k in range(3):
            play, lines = one(dr, k, man, data, sw=full.V42, far=np.inf)
            plays.append(play)
            text += [f"\nPlay {len(plays)}"] + lines
    out = dict(build="v4.2", step=full.DT, sideline=full.FIELD, qbs=[QB] * 6, plays=plays)
    html = (HERE / "viewer_template_v4.html").read_text(encoding="utf-8")
    assert html.count("/*DATA*/null") == 1 and html.count(OLD) == 1
    html = html.replace(OLD, NEW).replace("/*DATA*/null", json.dumps(out, separators=(",", ":")))
    (HERE / "viewer_v42.html").write_text(html, encoding="utf-8", newline="\n")
    (HERE / "positions_v42.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    for p in plays:
        print(p["name"], "|", p["outcome"])
        for line in p["caption"]:
            print("   ", line)


if __name__ == "__main__":
    main()
