# ruff: noqa: E501
"""player-opportunity's build: the rungs on the yardstick (next game's receiving and rushing yards).

Every board row (player x game, whether or not he played it) takes the build's walk-forward forecast
for that rostered game: made before kickoff, for every rostered player, so no row's presence says
who played (W18). I259's check runs on every frame (coverage on played and unplayed rows), and on
the exploration's void frame, which it should flag.

Inputs (unconditional: x participation's chance of a snap, unless named):
- rung 1's opportunities per snap (B2, B3): the pulled share per snap, targets (receiving) or carries (rushing);
- rung 1's forecast; rung 2's Saturday form (the opponent and the team's own volume, no line; ships);
- rung 2 with the line (known at kickoff, after the board's Saturday moment: reported, disclosed);
- H145's chain without the leak (B5) is rung 2.
Each scored beside crude and beside participation, 19 copies shuffled within each week (`score_input`).
Gains per season (W13) to yardstick_seasons.csv.

Run from pcf/:  python projects/player-opportunity/build/yardstick.py > projects/player-opportunity/build/yardstick.txt
"""

from __future__ import annotations

import json
from pathlib import Path

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.config import get_config

c = pl.col
HERE = Path(__file__).parent
SEED = get_config().seed


def pct(x):
    return f"{100 * x:+.2f}%"


def board_seasons(board, frame, beside=()):
    cols = [k for k in frame.columns if k not in board.keys]
    feats = board.features.join(frame, on=board.keys, how="left").with_columns(c(k).fill_null(c(k).median()) for k in cols)
    added = tuple(sorted(beside))
    crude = board.forecast(added).select(*board.keys, "season", "y", base="mean")
    new = board.forecast(added, extra=cols, feats=feats).select(*board.keys, "mean")
    d = crude.join(new, on=board.keys, how="inner").drop_nulls(["y", "mean", "base"])
    agg = d.group_by("season").agg(a=((c("mean") - c("y")) ** 2).sum(), b=((c("base") - c("y")) ** 2).sum()).sort("season")
    return {int(s): float(1 - a / b) for s, a, b in agg.iter_rows()}


BOARD_SEASONS = list(range(2016, 2025))  # the boards train from 2016: every board season gets the input


def per_snap(d: pl.DataFrame, picks: dict) -> pl.DataFrame:
    """Rung 1's pulled opportunities per snap for each board row, the pull fit on earlier seasons
    (from 2016; 2016 itself from 2014-2015), with each target's own recency weight."""
    out = []
    for s in BOARD_SEASONS:
        start = 2014 if s == 2016 else 2016
        a = B.prep_pull(picks["targets"])(d.filter(c("season").is_between(start, s)), s).filter(c("season") == s)
        b = B.prep_pull(picks["carries"])(d.filter(c("season").is_between(start, s)), s).filter(c("season") == s)
        out.append(a.select(*B.KEYS, "tps").join(b.select(*B.KEYS, "cps"), on=B.KEYS))
    return pl.concat(out)


def walk_preds(d: pl.DataFrame, picks: dict, team: str) -> pl.DataFrame:
    """A rung's forecasts for every board season: 2017-2024 trained from 2016 (as shipped), 2016
    trained on 2014-2015 (participation's forecast starts in 2016, so 2014-2015 train on the
    stand-in snap share: disclosed)."""
    parts = []
    for tgt in ("targets", "carries"):
        a = B.rung_preds(d, 1, picks[tgt], list(range(2017, 2025)), 2016, team=team)
        b = B.rung_preds(d, 1, picks[tgt], [2016], 2014, team=team)
        parts.append(pl.concat([b, a]).select(*B.KEYS, f"{tgt}_pred"))
    return parts[0].join(parts[1], on=B.KEYS).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


def main() -> None:
    d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
    picks = json.loads((F.cache_dir() / "picks.json").read_text(encoding="utf-8"))
    pk = picks["rung1"][str(B.TEST[0])]
    a = pk["targets"]
    p = d.select(*B.KEYS, p_use=c("p_snap").fill_null(c("p_si")))
    pred = {"r1": walk_preds(d, pk, "_r"), "r2": walk_preds(d, pk, "_hat"), "r2_saturday": walk_preds(d, pk, "_sat")}
    ps = per_snap(d, pk)
    played = Y.played_rows()
    rows = []
    print(f"The yardstick, next game, 2019-2024; rung 1's recency weight {a:g}\n")
    # I259 on the exploration's void frame (inputs made only for games played)
    void_path = get_config().zone("interim") / "player-opportunity" / "second_look_inputs.parquet"
    for target, side, rate in (("receiving", "targets", "tps"), ("rushing", "carries", "cps")):
        board = Y.load_board(target, "next")
        if void_path.exists() and target == "rushing":
            v = pl.read_parquet(void_path)
            vc = [x for x in v.columns if x not in board.keys and v[x].dtype.is_numeric()][:4]
            chk = Y.coverage_check(board, v.select(*board.keys, *vc), played)
            print(f"I259 on the exploration's void frame ({', '.join(vc)}): leak {chk['leak']}; coverage played / not: " + "; ".join(f"{k} {x:.2f}/{y:.2f}" for k, (x, y) in chk["columns"].items()))
        frames = {
            f"rung 1's {side} per snap (B2/B3)": ps.select(*B.KEYS, c(rate).alias(f"po_{rate}")),
            f"rung 1's {side} forecast": pred["r1"].join(p, on=B.KEYS).select(*B.KEYS, (c(f"{side}_pred") * c("p_use")).alias(f"po_r1_{side}")),
            f"rung 2 Saturday form, {side} (ships)": pred["r2_saturday"].join(p, on=B.KEYS).select(*B.KEYS, (c(f"{side}_pred") * c("p_use")).alias(f"po_r2s_{side}")),
            f"rung 2 with the line (kickoff), {side}": pred["r2"].join(p, on=B.KEYS).select(*B.KEYS, (c(f"{side}_pred") * c("p_use")).alias(f"po_r2_{side}")),
            f"rung 2 Saturday form, opportunities": pred["r2_saturday"].join(p, on=B.KEYS).select(*B.KEYS, (c("opps_pred") * c("p_use")).alias("po_r2s_opps")),
        }
        for name, fr in frames.items():
            chk = Y.coverage_check(board, fr, played)
            for beside in ((), ("participation",)):
                r = Y.score_input(board, fr, name, beside=beside, copies=19, seed=SEED, played=played)
                per = board_seasons(board, fr, beside)
                lab = "+".join(beside) or "crude"
                print(f"  {target:9s} beside {lab:13s} + {name:44s}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; range {r['verdict']}; "
                      f"coverage played/not {list(chk['columns'].values())[0][0]:.3f}/{list(chk['columns'].values())[0][1]:.3f} [{' '.join(f'{s % 100:02d}:{100 * v:+.2f}' for s, v in per.items())}]", flush=True)
                for s, v in per.items():
                    rows.append({"board": target, "beside": lab, "input": name, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * r["alone"], "lo_pct": 100 * r["alone_lo"], "hi_pct": 100 * r["alone_hi"], "copies_max_pct": 100 * r["copies_max"], "counts": r["counts"]})
        # rung 2 beside rung 1's per-snap (is the team's volume worth more than the rate?)
        base = frames[f"rung 1's {side} per snap (B2/B3)"]
        both = base.join(frames[f"rung 2 Saturday form, {side} (ships)"], on=B.KEYS)
        feats = board.features.join(base, on=board.keys, how="left").with_columns(c(f"po_{rate}").fill_null(c(f"po_{rate}").median()))
        b2 = Y.Board(board.base, feats, board.outcomes, board.steps, board.test)
        r = Y.score_input(b2, both.drop(f"po_{rate}"), "rung 2 beside the per-snap rate", beside=("participation",), copies=19, seed=SEED, played=played)
        print(f"  {target:9s} beside participation + the per-snap rate: + rung 2 Saturday {side}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}\n", flush=True)
    pl.DataFrame(rows).write_csv(HERE / "yardstick_seasons.csv")


if __name__ == "__main__":
    main()
