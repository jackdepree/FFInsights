"""BETS T9, reported only: the crude forecast of a player's next-game rushing yards, plus his
team's run-middle and run-end shares over its previous 8 games, cleaned against raw.

The brief says "feeding line-play's run direction", but line-play reads no run direction today
(its run rating is PFR's yards before contact), so the shares go to the crude forecast directly.

    uv run --no-sync python projects/scorekeeper/build/downstream.py <run_id>
"""

from __future__ import annotations

import sys

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.scorekeeper import data

c = pl.col
NAMES = ("run_middle", "run_end")
WINDOW = 8


def team_shares(run_id: str) -> pl.DataFrame:
    """Per game and team, the shares over the team's previous games, raw and cleaned."""
    folder = get_config().pcf_dir / "data" / "outputs" / "scorekeeper" / "plays_clean" / run_id
    parts = []
    for season in range(2012, data.LAST + 1):
        p = data.plays(season).select("game_id", "play_id", "posteam", "run_location", "run_gap")
        x = pl.read_parquet(folder / f"{season}.parquet").join(p, on=["game_id", "play_id"])
        raw = {
            "run_middle": (c("run_location") == "middle").cast(pl.Float64),
            "run_end": (c("run_gap") == "end").cast(pl.Float64),
        }
        aggs = []
        for n in NAMES:
            has = c(f"{n}_clean").is_not_null()
            aggs += [
                raw[n].filter(has).sum().alias(f"raw_{n}_s"),
                c(f"{n}_clean").sum().alias(f"clean_{n}_s"),
                has.sum().alias(f"{n}_n"),
            ]
        parts.append(x.group_by("game_id", team="posteam").agg(aggs))
    g = pl.concat(parts).sort("team", "game_id")
    cols = [x for x in g.columns if x not in ("game_id", "team")]
    g = g.with_columns(c(cols).shift(1).rolling_sum(WINDOW, min_samples=1).over("team"))
    return g.select(
        "game_id",
        "team",
        *[
            (c(f"{kind}_{n}_s") / c(f"{n}_n")).alias(f"{kind}_{n}")
            for kind in ("raw", "clean")
            for n in NAMES
        ],
    )


def main() -> None:
    seal()
    shares = team_shares(sys.argv[1])
    board = Y.load_board("rushing", "next")
    feats = board.features.join(shares, on=["game_id", "team"], how="left", maintain_order="left")
    crude = board.forecast()
    pred = {
        kind: board.forecast(extra=[f"{kind}_{n}" for n in NAMES], feats=feats)
        for kind in ("raw", "clean")
    }
    for label, a, b in (
        ("raw over crude", pred["raw"], crude),
        ("cleaned over crude", pred["clean"], crude),
        ("cleaned over raw", pred["clean"], pred["raw"]),
    ):
        g = Y.gain(a, b, board.keys)
        print(
            f"{label:20} squared error {100 * g.share:+.3f}% "
            f"[{100 * g.lo:+.3f}, {100 * g.hi:+.3f}]  range score {100 * g.range_share:+.3f}% "
            f"[{100 * g.range_lo:+.3f}, {100 * g.range_hi:+.3f}]  rows {g.rows}"
        )
        a2 = a.select(*board.keys, "step", "season", "y", "mean", "q10", "q50", "q90")
        for season in sorted(a2["season"].unique()):
            h = Y.gain(a2.filter(c("season") == season), b.filter(c("season") == season), board.keys)
            print(f"    {season}: {100 * h.share:+.3f}%")


if __name__ == "__main__":
    main()
