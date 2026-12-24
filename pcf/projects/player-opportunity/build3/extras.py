"""Room rank beside the two columns (R3-4, I1091) and PPR points from the volume (R3-3, I1090).
Run after ship.py (it reads its saved forecasts).

    PYTHONPATH=src uv run python projects/player-opportunity/build3/extras.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import points as Pts  # noqa: E402

from pcf.composites.player_opportunity import build as B  # noqa: E402
from pcf.composites.player_opportunity import frame as F  # noqa: E402

c = pl.col


def read(name: str) -> pl.DataFrame:
    return pl.read_parquet(F.cache_dir() / f"round3_{name}.parquet")


def room_rank(y: pl.DataFrame) -> None:
    R = C.Report("rank")
    R("player-opportunity round 3: room rank (I1091) beside the two columns, 2019-2024.")
    j = C.paired(read("rank"), read("new"), y)
    R.compare("two columns + room rank against the two columns", j)
    R.compare("the same, 2018", j, seasons=[2018])
    shipped = read("shipped").join(y.filter(c("season").is_in(C.ALL)), on=B.KEYS, how="semi")
    f = C.paired(read("rank"), shipped, y)
    R.compare("the final forecast (two columns + room rank) against shipped", f)
    R.compare("the final forecast against shipped, 2018", f, seasons=[2018])
    R.save()


def fantasy(y: pl.DataFrame) -> None:
    R = C.Report("fantasy")
    R(
        "player-opportunity round 3: PPR points from the volume (I1090), games played, given he plays,"
    )
    R("2019-2024. Both sides use the position's points per target and per carry from 2016 to the")
    R(
        "season before; truth is the receiving and rushing PPR points scored (no fumbles, two-point)."
    )
    pts = Pts.scored(range(2016, 2025))
    rate = Pts.rates(y, pts, C.ALL)
    for row in (
        rate.filter(c("season").is_in([2019, 2024])).sort("season", "pos").iter_rows(named=True)
    ):
        R(
            f"  {row['season']} {row['pos']}: {row['per_target']:.2f} a target, {row['per_carry']:.2f} a carry"
        )
    j = Pts.forecast(read("new"), y, rate, "new").join(
        Pts.forecast(read("shipped"), y, rate, "old"), on=B.KEYS
    )
    j = j.join(y.filter(c("played")), on=B.KEYS).join(pts, on=B.KEYS, how="left")
    truth = c("rec_points").fill_null(0.0) + c("rush_points").fill_null(0.0)
    j = j.with_columns(ea_p=(c("new") - truth) ** 2, eb_p=(c("old") - truth) ** 2)
    for label, rows in (
        ("all", j),
        *[(pos, j.filter(c("pos") == pos)) for pos in ("RB", "WR", "TE")],
    ):
        test = rows.filter(c("season").is_in(C.TEST))
        g = C.gain(test, "p")
        R(f"\n  {label:3s} {C.show(g)}")
        per = []
        for s in C.ALL:
            x = C.gain(rows.filter(c("season") == s), "p")
            per.append(f"{s}:{100 * x['gain']:+.2f}")
            R.gains.append(
                {"comparison": f"points {label}", "target": "ppr", "season": s,
                 "gain_pct": 100 * x["gain"], "pooled_pct": 100 * g["gain"],
                 "lo98_pct": 100 * x["lo98"], "hi98_pct": 100 * x["hi98"]}
            )  # fmt: skip
        R("      by season " + " ".join(per))
        err = test.select(
            new=((c("new") - (truth)) ** 2).mean().sqrt(),
            old=((c("old") - truth) ** 2).mean().sqrt(),
        ).row(0, named=True)
        R(f"      root mean squared error {err['old']:.3f} -> {err['new']:.3f} points a game")
    R("\n== Beside the bet: the final forecast (with room rank) against shipped, 2019-2024")
    f = j.drop("new").join(Pts.forecast(read("rank"), y, rate, "new"), on=B.KEYS)
    f = f.with_columns(ea_p=(c("new") - truth) ** 2).filter(c("season").is_in(C.TEST))
    for label in ("all", "RB", "WR", "TE"):
        R(
            f"  {label:3s} {C.show(C.gain(f if label == 'all' else f.filter(c('pos') == label), 'p'))}"
        )
    R.save()


def main() -> None:
    d, _ = B.rows()
    y = d.select(*B.KEYS, "season", "pos", "played", "gw", "targets", "carries", "opps")
    room_rank(y)
    fantasy(y)


if __name__ == "__main__":
    main()
