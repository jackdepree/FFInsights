"""Write viewer2.html: 20 new random plays of version 1.1 under the setting closest to fitting."""

from __future__ import annotations

import sim
import sim2
import viewer
from part_a import closest

if __name__ == "__main__":
    sim.run = sim2.run  # the viewer's plays come from version 1.1
    viewer.main(closest()[0], seed=4026, build="v1.1", out="viewer2.html")
