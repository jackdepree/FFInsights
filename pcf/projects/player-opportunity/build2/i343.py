# ruff: noqa: E501
"""I343 / I246 (G5, G6): qb-talent's QB part for every rostered QB game, made before the board's Saturday moment.
qb-talent's saved history has rows only for QB games he played (quantity talent_epa_per_dropback = his true talent before the game, stamped
at kickoff). The fair test of its full next-game forecast needs a refit on every rostered QB (the opponent's part is a team-game input, not
his): not run here (a qb-talent session of its own). What runs: his latest saved talent before the Saturday run (the as-of join: the row
of an earlier game, so one game stale and the same for a game he sits out), keyed to every board row. Coverage check, then the passing
board beside participation, 19 copies, by season.
Run from pcf/:  python -W ignore projects/player-opportunity/build2/i343.py > projects/player-opportunity/build2/i343.txt"""
import polars as pl
from pcf.baselines.crude import yardstick as Y
from pcf.config import get_config

c = pl.col
SEED = get_config().seed
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
RUN = "cfa68589a8f64f238f565524d81c34f5"  # qb-talent v2
h = pl.read_parquet(get_config().zone("outputs") / "qb-talent" / "talent" / RUN / "history.parquet")
for q in ("talent_epa_per_dropback", "next_game_epa_per_dropback_rung2"):
    print(q, h.filter(c("quantity") == q).height)
t = h.filter(c("quantity") == "talent_epa_per_dropback").select("gsis_id", as_hist="as_of", talent="mean").sort("as_hist")
board = Y.load_board("passing", "next")
rows = board.features.select(*board.keys, "as_of").sort("as_of")
fr = rows.join_asof(t, left_on="as_of", right_on="as_hist", by="gsis_id", strategy="backward").select(*board.keys, "talent")
played = Y.played_rows()
chk = Y.coverage_check(board, fr, played)
print(f"G5 coverage check (talent-only, forward-filled to every board row): played/not {chk['columns']}; leak {chk['leak']}")
# the original void frame, for contrast: the game's own rung-2 forecast, rows only for games he played
v = h.filter(c("quantity") == "next_game_epa_per_dropback_rung2").select(*[k for k in board.keys], v="mean")
print("  contrast (I259 on the saved next-game forecast, rows only for games played):", Y.coverage_check(board, v, played)["columns"])
fr = fr.with_columns(c("talent").fill_null(c("talent").median()))
r = Y.score_input(board, fr, "qb-talent's talent, every rostered QB (forward-filled)", beside=("participation",), copies=19, seed=SEED, played=played)
print(f"G6: passing board, next game, beside participation: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; range score {r['verdict']}")
cols = [k for k in fr.columns if k not in board.keys]
feats = board.features.join(fr, on=board.keys, how="left")
crude = board.forecast(("participation",)).select(*board.keys, "season", "y", base="mean")
new = board.forecast(("participation",), extra=cols, feats=feats).select(*board.keys, "mean")
x = crude.join(new, on=board.keys).drop_nulls().group_by("season").agg(a=((c("mean") - c("y")) ** 2).sum(), b=((c("base") - c("y")) ** 2).sum()).sort("season")
print("  per season: " + " ".join(f"{s % 100:02d}:{100 * (1 - a / b):+.2f}" for s, a, b in x.iter_rows()))
