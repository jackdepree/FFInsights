"""Write viewer_v43.html and positions_v43.txt. ``python page_v43.py``. Plays 2, 3, 5 and 6 of the
4.2 page on the same luck; plays 1 and 4 are new, each the first draw of a seed not used before."""

from __future__ import annotations

import json
from pathlib import Path

import full
import numpy as np
from page_v4 import QB, SEED, one

HERE = Path(__file__).parent
OLD = "too many passes are caught, and deep balls fly too far."
NEW = "too many passes are caught, the back gets the ball far too often, and throws of 10 to 20 yards are rare."
# (man, seed, draw), in page order
PLAYS = (
    (True, SEED + 2, 0), (True, SEED, 1), (True, SEED, 2),
    (False, SEED + 3, 0), (False, SEED + 1, 1), (False, SEED + 1, 2),
)


def main() -> None:
    data = full.inputs()
    plays, text = [], []
    for man, seed, k in PLAYS:
        play, lines = one(full.draws(3, seed), k, man, data, sw=full.V43, far=np.inf)
        plays.append(play)
        text += [f"\nPlay {len(plays)}"] + lines
    out = dict(build="v4.3", step=full.DT, sideline=full.FIELD, qbs=[QB] * 6, plays=plays)
    html = (HERE / "viewer_template_v4.html").read_text(encoding="utf-8")
    assert html.count("/*DATA*/null") == 1 and html.count(OLD) == 1
    html = html.replace(OLD, NEW).replace("/*DATA*/null", json.dumps(out, separators=(",", ":")))
    (HERE / "viewer_v43.html").write_text(html, encoding="utf-8", newline="\n")
    (HERE / "positions_v43.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    for p in plays:
        print(p["name"], "|", p["outcome"])
        for line in p["caption"]:
            print("   ", line)


if __name__ == "__main__":
    main()
