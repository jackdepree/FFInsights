# ruff: noqa: E501, I001, B026
"""D9, I610: VOE's job sums and missing value on the yardstick's team boards (D9_bets.md).

Run from pcf/:  python projects/retro/batches/d9_i610.py > projects/retro/batches/d9_i610.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import DEFJ, LAST, OFFJ, SHIP, Saver, elo_margin, games, job_sums, team_games, to_game, wf_gain  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col

js = job_sums(prefix="v_")
tg = team_games(2016).select("game_id", "team", "opponent")


def sides(prefix: str) -> pl.DataFrame:
    """Own offense's jobs and the opponent defense's, per team-game."""
    own = js.select("game_id", "team", *[c(f"v_{prefix}{j}").alias(f"own_{prefix}{j}") for j in OFFJ])
    opp = js.select("game_id", opponent="team", *[c(f"v_{prefix}{j}").alias(f"opp_{prefix}{j}") for j in DEFJ])
    out = tg.join(own, on=["game_id", "team"], how="left").join(opp, on=["game_id", "opponent"], how="left").drop("opponent")
    return out.with_columns(c(col).fill_null(0.0) for col in out.columns if col not in ("game_id", "team"))


frames = {"VOE job sums": sides(""), "missing value": sides("miss_")}
save = Saver("d9_i610")
for horizon in ("next", "rest"):
    board = Y.load_board("team", horizon)
    groups = tuple(board.base.expert_groups())
    print(f"\n== team yards, {horizon} (beside experts: {', '.join(groups)})")
    for name, fr in frames.items():
        cols = [x for x in fr.columns if x not in board.keys]
        for label, beside in (("crude", ()), ("experts", groups)):
            r = Y.score_input(board, fr, name, beside=beside, copies=19)
            print(f"  {name:14s} beside {label:8s} {100 * r['alone']:+.3f}% ({100 * r['alone_lo']:+.3f} to {100 * r['alone_hi']:+.3f}) range score {100 * r['range_alone']:+.3f}% ({100 * r['range_lo']:+.3f} to {100 * r['range_hi']:+.3f}) copies' best {100 * r['copies_max']:+.3f}% counts {r['counts']} rows {r['rows']}", flush=True)
            feats = board.features.join(fr, on=board.keys, how="left").with_columns(c(x).fill_null(c(x).median()) for x in cols)
            new = board.forecast(beside, extra=cols, feats=feats)
            wk = Y._weekly(new, board.forecast(beside), board.keys, None).group_by("season").agg(a=c("se_a").sum(), b=c("se_b").sum()).sort("season")
            save.add(f"{name}|{horizon}|{label}", {int(s): float(100 * (1 - a / b)) for s, a, b in wk.iter_rows()})

print("\n== Second outcome: the margin beside Elo (walk-forward from 2017)")
per = js.select("game_id", "team", *[f"v_{j}" for j in SHIP], *[f"v_miss_{j}" for j in SHIP])
g = games(2017, LAST).join(elo_margin().select("game_id", "elo"), on="game_id")
for name, cols in (("VOE job sums", [f"v_{j}" for j in SHIP]), ("missing value", [f"v_miss_{j}" for j in SHIP])):
    d, feats = to_game(g, per, cols)
    wf_gain(d.sort("game_id"), "margin", ["elo"], feats, 2017, save, f"SECOND: {name} beside Elo")
save.write()
