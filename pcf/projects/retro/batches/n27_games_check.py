# ruff: noqa: E501, I001
"""N27 part A, item 3: the two places the next game is made (the saved history and the live adapter)
on the same games, and the new history against version 1. Writes the new history under this
checkout's data with no MLflow (`outputs/player-opportunity/no-log`), never the main one.

    PYTHONPATH=src <python> projects/retro/batches/n27_games_check.py
"""
from datetime import UTC, datetime

from n24_g2_common import Out, c, pl, np

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import run as R
from pcf.config import get_config
from pcf.validation.adapters import player_opportunity as A

out = Out("n27_games_check")
d, _ = B.rows()
dh = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
r1, picks1 = B.pick_alpha(d, 1)
r2, _ = B.pick_alpha(dh, 1, team="_hat")
r2s, _ = B.pick_alpha(dh, 1, team="_sat")
a1 = [v["targets"] for v in picks1.values()]
a_mode = max(set(a1), key=a1.count)
r2swalk = B.rung_preds(dh, 1, a_mode, B.WALK, 2016, team="_sat")
yr = d.select(*B.KEYS, "season", "pos", "played", "targets", "carries", "opps", p_use=c("p_snap").fill_null(c("p_si")))
rates = B.per_snap(d, {str(k): v for k, v in picks1.items()}, B.TEST)
R.save_history(d, dh, r1, r2, r2s, r2swalk, rates, yr, {}, True, R.Report())
new = pl.read_parquet(get_config().zone("outputs") / "player-opportunity" / "no-log" / "history.parquet")
v1 = pl.read_parquet(get_config().zone("outputs") / "player-opportunity" / "3eb90c49c3e6446b9cea9af222e5184b" / "history.parquet")
out(f"history rows: new {new.height:,}, version 1 {v1.height:,}")
keys = [*B.KEYS, "quantity"]
j = new.join(v1.select(*keys, "mean", "q10", "q50", "q90"), on=keys, suffix="_v1")
out(f"rows in both: {j.height:,}")
info = yr.select(*B.KEYS, "pos").join(dh.select(*B.KEYS, "years_exp"), on=B.KEYS)
j = j.join(info, on=B.KEYS).with_columns(rookie=(c("years_exp") == 0).fill_null(False), backs=(c("pos") == "RB") & c("quantity").str.contains("carries|opps"))
changed = pl.any_horizontal(((c(n) - c(f"{n}_v1")).abs() > 1e-9) for n in ("mean", "q10", "q50", "q90"))
g = j.group_by("rookie", "backs").agg(rows=pl.len(), changed=changed.sum(), mean_moved=((c("mean") - c("mean_v1")).abs() > 1e-9).sum()).sort("rookie", "backs")
out("rows changed against version 1 (backs = backs' carries and opportunities):")
for row in g.iter_rows(named=True):
    out(f"  rookie {row['rookie']!s:5s} backs {row['backs']!s:5s}: {row['rows']:>7,} rows, {row['changed']:>6,} changed, mean moved in {row['mean_moved']:,}")

# the live adapter on a played week must give the history's rows
for season, week in ((2024, 1), (2024, 10), (2022, 5)):
    due = dh.filter((c("season") == season) & (c("week") == week)).select("game_id").unique()
    live = A.next_game(dh.filter(c("season") <= season), season, due, datetime.now(UTC))
    k = live.join(new.select(*keys, "mean", "q10", "q50", "q90"), on=keys, how="left", suffix="_h")
    gap = max(float((k[n] - k[f"{n}_h"]).abs().max()) for n in ("mean", "q10", "q50", "q90"))
    out(f"live adapter against the history, {season} week {week}: {live.height:,} rows, without a history row {k['mean_h'].null_count()}, largest difference {gap:.2e}")
out.save()
