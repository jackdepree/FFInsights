# ruff: noqa: E501
"""N13 / I444: the ball carrier's rating on next game's rushing yards (the yardstick's board, 19 copies). Three
ratings as of the kickoff (yards, success and stuffs over last season's down-and-distance rate, over every earlier
designed run, shrunk by 100 carries). Pass rule: N13_bets.md (committed 5fd02f4). Run from pcf/."""

from __future__ import annotations

from pcf.core.seal import seal

seal()

import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.experts.dline_play import data as D  # noqa: E402
from pcf.experts.dline_play import ladder as L  # noqa: E402
from pcf.experts.dline_play import rusher as RU  # noqa: E402

c = pl.col
OUT: list[str] = []


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


runs = D.load("runs").join(D.carriers(), on=["game_id", "play_id"], how="left")
runs = runs.with_columns(yds=c("yards_gained").cast(pl.Float64), succ=pl.when(c("epa").is_not_null()).then((c("epa") > 0).cast(pl.Float64)))
kick = L.features().select("game_id", "kickoff").unique("game_id")
board = Y.load_board("rushing", "next")
say(f"board keys: {board.keys}")
pid = next(k for k in board.keys if k in ("gsis_id", "player_id"))
who = board.features.select(*board.keys).join(kick, on="game_id", how="left").with_columns(rusher_id=c(pid))
frame = who.select(*board.keys)
cols = []
for name in ("yds", "succ", "stuff"):
    cell = runs.group_by("season", "down", "dist").agg(cell=c(name).mean())
    r = runs.join(cell.with_columns(season=c("season") + 1), on=["season", "down", "dist"], how="inner").with_columns(resid=c(name) - c("cell"))
    x = RU.as_of_rating(r, who.filter(c("kickoff").is_not_null()))
    frame = frame.join(x.select(*board.keys, c("rus").alias(f"rus_{name}")), on=board.keys, how="left")
    cols.append(f"rus_{name}")
say(f"board rows {frame.height:,}; with a nonzero rating {(frame['rus_yds'].fill_null(0) != 0).mean():.1%}; without a kickoff {who['kickoff'].null_count()}")
seasons = sorted(board.features["season"].unique().to_list())
rows = []
for beside in ((), ("efficiency", "participation")):
    r = Y.score_input(board, frame, "the carrier's rating", beside=beside, copies=19)
    lab = "+".join(beside) or "crude"
    say(f"- beside {lab}: {100 * r['alone']:+.2f}% ({100 * r['alone_lo']:+.2f}% to {100 * r['alone_hi']:+.2f}%), range score {100 * r['range_alone']:+.2f}%; copies' best {100 * r['copies_max']:+.2f}%; counts {r['counts']}; rows {r['rows']:,}")
    feats = board.features.join(frame, on=board.keys, how="left")
    new, base = board.forecast(list(beside), extra=cols, feats=feats), board.forecast(list(beside))
    per = {}
    for s in seasons:
        sub = board.features.filter(c("season") == s).select(*board.keys)
        try:
            per[s] = Y.gain(new, base, board.keys, sub).share
        except (ValueError, ZeroDivisionError):
            continue
    say("    by season: " + ", ".join(f"{s} {100 * v:+.2f}%" for s, v in per.items()))
    rows += [{"beside": lab, "season": str(s), "gain": v} for s, v in per.items()] + [{"beside": lab, "season": "pooled", "gain": r["alone"]}]
pl.DataFrame(rows).write_csv("projects/retro/batches/n13_i444_seasons.csv")
open("projects/retro/batches/n13_i444.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
