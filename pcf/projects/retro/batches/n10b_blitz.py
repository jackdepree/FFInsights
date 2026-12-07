# ruff: noqa: E501
"""N10b: C2's third rushing call (blitz rate; not a discovery in n10b_i141) beside the opponent's
yards a carry, alone and with the experts, as N10b_bets.md promised for all three.

Run from pcf/:  python projects/retro/batches/n10b_blitz.py > projects/retro/batches/n10b_blitz.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
sched = M.schedule()
run = M.plays(sched).filter((c("play_type") == "run") & (c("qb_kneel").fill_null(0) != 1))
ypc = C.Grid("opp_ypc", "opponent", C.rolled(M._games(run, "defteam", c("yards_gained"), pl.lit(1.0))))
ch = M.charted()
board = Y.load_board("rushing", "next")
rows = C.board_rows(board, sched)
extra = [C.frame_for(ypc, rows, board.keys)]
seas = []
for name in ("def_blitz", "def_rushers", "def_box"):
    g = C.Grid(name, "opponent", C.last_season(ch.select(unit="team", season="season", v=M.CHARTED[name][1])))
    for label, beside in (("opp_ypc only", ()), ("opp_ypc and experts", tuple(board.base.expert_groups()))):
        s = C.score(board, rows, g, beside=beside, extra_frames=extra)
        print(f"{name:12s} {label:20s} gain {100 * s['gain']:+.3f}% ({100 * s['lo']:+.3f} to {100 * s['hi']:+.3f}) copies' max {100 * s['copies_max']:+.3f}%")
        seas += [{"input": name, "beside": label, "season": a, "gain": b} for a, b in s["seasons"].items()]
pl.DataFrame(seas).write_csv(Path(__file__).parent / "n10b_blitz_seasons.csv")
