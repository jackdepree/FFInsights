"""The fresh evidence (R3-2): the two columns against the shipped forecast on 2026's games to
date, each game at its own Saturday-run moment through the live adapter's own steps. The rule is in
../BUILD_BETS3.md. Read once: it refuses to run where its output exists.

    PYTHONPATH=src uv run python projects/player-opportunity/build3/read2026.py <fresh replay folder>
    ... read2026.py --try <folder to write to>      # the same code on 2024's weeks, beforehand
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
from pcf.composites.player_opportunity import pies as P  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway  # noqa: E402
from pcf.data.timeline.moments import game_moments  # noqa: E402
from pcf.validation.adapters import player_opportunity as A  # noqa: E402

c = pl.col
SAVED = "20261207T220920Z_weeks1-13"  # the saved replay of participation, weeks 1-13
COLS = {"two": P.SHIPPED, "plain": P.PLAIN, "final": P.FINAL}


def replayed(fresh: Path) -> tuple[pl.DataFrame, pl.DataFrame]:
    """participation's snap and active forecasts of 2026: the saved replay's snaps for weeks 1-13,
    the fresh local replay's for later games and (the saved one has none) the chance active."""
    saved = pl.read_parquet(
        get_config().ledger_clone / "replay" / "2026" / SAVED / "participation__trees_week.parquet"
    )
    new = pl.read_parquet(fresh / "participation__trees_week.parquet")
    new = new.join(saved.select("game_id").unique(), on="game_id", how="anti")
    snaps = pl.concat([saved, new], how="diagonal_relaxed")
    return snaps, pl.read_parquet(fresh / "participation__active.parquet")


def forecasts(season: int, due: pl.DataFrame, moment, part: pl.DataFrame) -> dict:
    """The due games' forecasts given he plays: shipped, and each column set."""
    d, _, pg = A.frame_parts(season, moment, due, part)
    walk = [*B.WALK, *([season] if season not in B.WALK else [])]
    with_cols, base, picks = P.with_columns(d, pg, walk)
    out = {"shipped": base}
    out |= {name: P.walk(with_cols, picks, cols, [season]) for name, cols in COLS.items()}
    ids = d.join(due.select("game_id"), on="game_id", how="semi").select(B.KEYS)
    return {k: v.join(ids, on=B.KEYS, how="semi") for k, v in out.items()}


def main() -> None:
    trying = sys.argv[1] == "--try"
    season = 2024 if trying else 2026
    out = Path(sys.argv[2]) / "read_try.txt" if trying else C.HERE / "read2026.txt"
    if out.exists() and not trying:
        raise SystemExit(f"{out} exists: the read happens once")
    now_pg, now_tg = F._one_season(season)
    done = now_tg.filter(c("team_targets") > 0)["game_id"].unique()
    games = game_moments(Gateway().calendar, "saturday").filter(
        (c("season") == season) & c("game_id").is_in(done.implode())
    )
    if trying:
        games = games.filter(c("week") <= 3)
        saved = B.participation()
    else:
        snaps, active = replayed(Path(sys.argv[1]))
    parts: dict[str, list] = {}
    for (moment,), g in games.sort("moment", "game_id").group_by("moment", maintain_order=True):
        due = g.select("game_id", "season", "week", "kickoff", "moment")
        if trying:
            part = saved
        else:
            ids = due["game_id"].implode()
            tw = snaps.filter(c("game_id").is_in(ids) & (c("as_of") == moment))
            ac = active.filter(c("game_id").is_in(ids) & (c("as_of") == moment))
            if tw.is_empty() or ac.is_empty():
                raise SystemExit(f"participation has no forecast at {moment}")
            part = A.participation_rows(tw, ac)
        for name, frame in forecasts(season, due, moment, part).items():
            parts.setdefault(name, []).append(frame)
        print(f"{moment:%a %d %b}: {due.height} games", flush=True)
    preds = {k: pl.concat(v) for k, v in parts.items()}

    y = now_pg.filter(c("played")).select(
        *B.KEYS, "season", "pos", "played", "targets", "carries",
        opps=c("targets") + c("carries"), gw=c("week").cast(pl.Int64),
    )  # fmt: skip
    R = C.Report("read_try" if trying else "read2026")
    R.path = out
    R(f"player-opportunity round 3: {season}'s games to date, read once (BUILD_BETS3.md).")
    R(f"{games.height} games, weeks {games['week'].min()}-{games['week'].max()}; squared error of")
    R("targets + carries (opps), games he played, given he plays; 2,000 resamples of whole weeks.")

    def compare(label: str, a: str, b: str) -> None:
        j = C.paired(preds[a], preds[b], y)
        R(f"\n== {label}")
        for t in C.TARGETS:
            R(f"  {t:8s} {C.show(C.gain(j, t))}")
        for pos in ("RB", "WR", "TE"):
            x = j.filter(c("pos") == pos)
            R(
                f"  {pos}: targets {100 * C.gain(x, 'targets')['gain']:+.2f}%, carries "
                f"{100 * C.gain(x, 'carries')['gain']:+.2f}%, opps {C.show(C.gain(x, 'opps'))}"
            )
        weeks = " ".join(
            f"{w}:{100 * C.gain(j.filter(c('gw') == w), 'opps')['gain']:+.1f}"
            for w in sorted(j["gw"].unique().to_list())
        )
        R(f"  opps by week {weeks}")

    compare("R3-2: the two columns against shipped", "two", "shipped")
    compare("beside: the plain team pie against shipped", "plain", "shipped")
    compare("beside: the final forecast (two columns + room rank) against shipped", "final",
            "shipped")  # fmt: skip

    old = B.rows()[0].select(*B.KEYS, "season", "pos", "played", "targets", "carries")
    pts = Pts.scored([*range(2016, 2025), *([season] if season > 2024 else [])])
    rate = Pts.rates(old, pts, [season])
    R("\n== PPR points from the volume (rates from 2016 to the season before)")
    truth = c("rec_points").fill_null(0.0) + c("rush_points").fill_null(0.0)
    base = Pts.forecast(preds["shipped"], y, rate, "old")
    for name in ("two", "final"):
        j = Pts.forecast(preds[name], y, rate, "new").join(base, on=B.KEYS)
        j = j.join(y, on=B.KEYS).join(pts, on=B.KEYS, how="left")
        j = j.with_columns(ea_p=(c("new") - truth) ** 2, eb_p=(c("old") - truth) ** 2)
        for pos in ("all", "RB", "WR", "TE"):
            x = j if pos == "all" else j.filter(c("pos") == pos)
            R(f"  {name:5s} {pos:3s} {C.show(C.gain(x, 'p'))}")
    R.save()


if __name__ == "__main__":
    main()
