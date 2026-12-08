# ruff: noqa: E501
"""N16, I564, added after the result (not part of the pass rule): the tests whose interval was above
0 and above all their copies but missed Benjamini-Hochberg, put through the same follow-up checks.

Run from pcf/:  python projects/retro/batches/n16_i564_near.py > projects/retro/batches/n16_i564_near.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n16_i564 as I  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col


def main() -> None:
    near = pl.read_csv(I.HERE / "n16_i564_tests.csv").filter((c("lo") > 0) & (c("gain") > c("copies_max")))
    plain_g, within_g, sched = I.player_grids()
    I.follow(near, within_g, plain_g, sched, tag="near")


if __name__ == "__main__":
    main()
