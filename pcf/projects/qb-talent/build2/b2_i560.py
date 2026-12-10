# ruff: noqa: E501, I001, B026
"""Build 2, I560: a QB's carry share beside qb-talent's designed runs, on QB rushing yards (next game).
Base = crude + qb-talent's designed runs a game (the input that makes its run value). Added = raw carry
share over his previous 16 games (F561/D9). Five seeds averaged (decision 0083). Pass rule: BUILD2_BETS.md.
Run from pcf/:  python projects/qb-talent/build2/b2_i560.py"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402
from pcf.experts.qb_talent import value as V  # noqa: E402

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "retro" / "batches"))
import b2_common as B  # noqa: E402
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
SEEDS = (1, 2, 3, 4, 5)
WINDOW, LEAST = 16, 4
out = []
seas = []


def say(s=""):
    print(s, flush=True)
    out.append(s)


# ---- the raw carry share grid (D9 I600's raw form)
sched = M.schedule()
pos = M.positions_by_season()
st_ = M.part("player_game", "stats").drop("season", "week", strict=False)
st_ = st_.join(sched.filter(c("game_type") == "REG").select("game_id", "season", "week").unique(), on="game_id")
games = M._games(st_.filter(c("attempts") >= 5), "gsis_id", c("carries"), c("attempts") + c("sacks_suffered") + c("carries"))
games = games.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32)).filter(c("den") > 0)
table = C.rolled(games, window=WINDOW, least=LEAST)
share = C.Grid("carry_share", "player", table, positions=("QB",), groups=pos)

# ---- qb-talent's designed runs a game, from games before the row
g = D.qb_games()
s = D.qb_seasons(g)
o = I.run_all(g)
co = V.coefs_r2(o, o["frame"])
pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
tg = D.load("team_games").select("game_id", "team", "kickoff")

for horizon in ("next",):
    board = Y.load_board("qb_rushing", horizon)
    rows = C.board_rows(board, sched)
    r = board.features.select(*board.keys, "season", "team").join(tg, on=["game_id", "team"], how="left")
    rt = V.rate_at(r.select("season", c("gsis_id").alias("id"), "kickoff"), V.qb_clock(g, s), s, co, pull)
    qbt = r.select(*board.keys).with_columns(qbt_runs=rt["runs_g"], qbt_rate=rt["rate"])
    cover = float(np.isfinite(qbt["qbt_runs"].to_numpy()).mean())
    say(f"board rows {board.features.height}; with qb-talent's designed runs {cover:.3f}")
    real = C.frame_for(share, rows, board.keys)
    fill_sh = float(real["carry_share"].median())
    fills = {"qbt_runs": float(qbt["qbt_runs"].median()), "qbt_rate": float(qbt["qbt_rate"].median())}
    say(f"carry share coverage {1 - real['carry_share'].null_count() / real.height:.3f}")

    def run(beside, extra_base, new_cols, shuf_seed=None, seed=None):
        fr = real if shuf_seed is None else C.frame_for(share, rows, board.keys, np.random.default_rng(shuf_seed))
        f = C.feats_with(board, [qbt, fr], {**fills, "carry_share": fill_sh})
        return board.forecast(beside, extra=[*extra_base, *new_cols], feats=f, seed=seed)

    groups = tuple(board.base.expert_groups())
    for label, beside in (("crude + qb-talent's designed runs", ()), ("every expert + qb-talent's designed runs", groups)):
        base5 = [run(beside, ["qbt_runs"], [], seed=sd) for sd in SEEDS]
        new5 = [run(beside, ["qbt_runs"], ["carry_share"], seed=sd) for sd in SEEDS]
        singles = [Y.gain(n, b, board.keys).share for n, b in zip(new5, base5)]
        gn = Y.gain(B.seed_mean(new5, board.keys), B.seed_mean(base5, board.keys), board.keys)
        say(f"\n== I560 beside {label}: five-seed gain {100 * gn.share:+.3f}% ({100 * gn.lo:+.3f} to {100 * gn.hi:+.3f}); range score {100 * gn.range_share:+.3f}% ({100 * gn.range_lo:+.3f} to {100 * gn.range_hi:+.3f}); single seeds {[round(100 * x, 2) for x in singles]}; rows {gn.rows}")
        nb, nn = B.seed_mean(base5, board.keys), B.seed_mean(new5, board.keys)
        wk = Y._weekly(nn, nb, board.keys, None).group_by("season").agg(a=c("se_a").sum(), b=c("se_b").sum()).sort("season")
        by = {int(a_): float(100 * (1 - a / b_)) for a_, a, b_ in wk.iter_rows()}
        say("     by season: " + " ".join(f"{k % 100}:{v:+.2f}" for k, v in by.items()) + f"  (positive in {sum(v > 0 for v in by.values())} of {len(by)})")
        seas.extend({"test": f"I560 {label}", "season": k, "value": v, "unit": "gain_pct"} for k, v in by.items())
        if label.startswith("crude"):
            cps = [Y.gain(run(beside, ["qbt_runs"], ["carry_share"], shuf_seed=1000 + k, seed=1), base5[0], board.keys).share for k in range(19)]
            say(f"     19 shuffled copies (seed 1): best {100 * max(cps):+.3f}%, mean {100 * np.mean(cps):+.3f}%")
    # context: the share beside the crude alone (reproduces F561) and qb-talent's designed runs alone
    b0 = [run((), [], [], seed=sd) for sd in SEEDS[:1]]
    n1 = [run((), [], ["carry_share"], seed=sd) for sd in SEEDS[:1]]
    n2 = [run((), [], ["qbt_runs"], seed=sd) for sd in SEEDS[:1]]
    say(f"\n  reference (seed 1): the share beside the crude alone {100 * Y.gain(n1[0], b0[0], board.keys).share:+.3f}% ({100 * Y.gain(n1[0], b0[0], board.keys).lo:+.3f} to {100 * Y.gain(n1[0], b0[0], board.keys).hi:+.3f}); qb-talent's designed runs beside the crude alone {100 * Y.gain(n2[0], b0[0], board.keys).share:+.3f}% ({100 * Y.gain(n2[0], b0[0], board.keys).lo:+.3f} to {100 * Y.gain(n2[0], b0[0], board.keys).hi:+.3f})")
    corr = float(np.corrcoef(*[np.nan_to_num(x) for x in (C.feats_with(board, [qbt, real], {**fills, 'carry_share': fill_sh})['qbt_runs'].to_numpy(), C.feats_with(board, [qbt, real], {**fills, 'carry_share': fill_sh})['carry_share'].to_numpy())])[0, 1])
    say(f"  correlation of the share with qb-talent's designed runs a game: {corr:+.2f}")
pl.DataFrame(seas).write_csv(HERE / "b2_i560_seasons.csv")
(HERE / "b2_i560.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
