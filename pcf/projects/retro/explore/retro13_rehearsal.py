# ruff: noqa: E501
"""Retro 13 rehearsal (W10): re-run the two findings play-caller leans on most, with the same code.

F385 (the head coach's habits: shotgun, no-huddle, fourth-down go carry with the head coach; N7's I21 and I251)
and F391 (a defense's faced tendencies follow its DC; N7's coordinator read). Same scripts as night batch N7
(`batches/n7.py`, `batches/n7_coord.py`), same seed; this wrapper only skips N7's CSV write so the committed
files stay as they were. Compare with `batches/n7.txt` and `batches/n7_coord.txt`.

A third re-run needs no wrapper: `projects/voe/explore/checks.py` (F441/F442's first check, stayers against
movers) run as is, output in `retro13_rehearsal_voe.txt`; compare with `projects/voe/explore/checks.txt`.

Run from pcf/ (data is in the main checkout, so point PCF_DATA_DIR at it):
  PCF_DATA_DIR=<main>/pcf/data PYTHONIOENCODING=utf-8 uv run python projects/retro/explore/retro13_rehearsal.py > projects/retro/explore/retro13_rehearsal.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "batches"))
import n7  # noqa: E402
import n7_coord  # noqa: E402


def main() -> None:
    print("######## F385 / F391 part 1: N7 I21 and I251 (the head coach's traits; the defense's faced part)")
    d = n7.plays()
    ts, games = n7.coaches()
    tt = n7.team_traits(d)
    n7.i21(tt, ts)
    n7.i251(d, ts, games)
    print("\n######## F391: N7 coordinator read")
    n7_coord.main()


if __name__ == "__main__":
    main()
