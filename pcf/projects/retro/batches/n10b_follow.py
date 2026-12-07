# ruff: noqa: E501
"""N10b: each I141 discovery checked (N10b_bets.md, "Discoveries are then checked").

- `experts`: beside every expert group the board has.
- `opp_ypc`: (rushing) the experts and the opponent's yards a carry allowed, previous 16 games.
- `has_value`: a 0/1 "this row has a value" column in both forecasts (added after the run, for the
  inputs that are missing on some rows).
- `last_starter`: (QB inputs; added after the run) the team's starter of its previous game instead
  of this game's, which the schedule only holds once the game is played.
- `own_qb`: (qb_runs on QB rushing; added after the run) the row QB's own value.

Run from pcf/:  python projects/retro/batches/n10b_follow.py > projects/retro/batches/n10b_follow.txt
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
HERE = Path(__file__).parent


def main() -> None:
    found = pl.read_csv(HERE / "n10b_i141_tests.csv").filter(c("discovery")).sort("input", "board", "horizon")
    grids, _, sched = M.grids()
    by = {g.name: g for g in grids}
    reg = sched.filter(c("game_type") == "REG")
    run = M.plays(sched).filter((c("play_type") == "run") & (c("qb_kneel").fill_null(0) != 1))
    ypc = C.Grid("opp_ypc", "opponent", C.rolled(M._games(run, "defteam", c("yards_gained"), pl.lit(1.0))))
    # QB inputs from the previous game's starter, and from the row's own QB
    starters = reg.join(M.part("team_game", "pregame").select("game_id", "team", "qb_id"), on=["game_id", "team"]).sort("team", "season", "week")
    grid_weeks = starters.select("team", "season").unique().join(pl.DataFrame({"week": pl.arange(1, C.WEEKS + 1, eager=True).cast(pl.Int32)}), how="cross")
    t = starters.select("team", "season", "week", "qb_id").with_columns(t=c("season") * 100 + c("week"))
    prev = grid_weeks.with_columns(t=c("season") * 100 + c("week")).sort("t").join_asof(t.select("team", "t", "qb_id").sort("t"), on="t", by="team", strategy="backward", allow_exact_matches=False)
    qb = M.qb_games(M.plays(sched), sched)
    pos = M.positions_by_season()
    out, seas = [], []
    for r in found.iter_rows(named=True):
        name, target, horizon = r["input"], r["board"], r["horizon"]
        board = Y.load_board(target, horizon)
        rows = C.board_rows(board, sched)
        g = by[name]
        groups = tuple(board.base.expert_groups())
        checks = [("experts", g, groups, [])]
        if target == "rushing":
            checks.append(("opp_ypc", g, groups, [C.frame_for(ypc, rows, board.keys)]))
        real = C.frame_for(g, rows, board.keys)
        if real[name].null_count() > 0.02 * real.height:
            flag = real.select(*board.keys, has=c(name).is_not_null().cast(pl.Float64))
            checks.append(("has_value", g, (), [flag]))
        if name.startswith("qb_"):
            v = C.rolled(qb[name])
            last = prev.join(v.rename({"unit": "qb_id"}), on=["qb_id", "season", "week"], how="left")
            checks.append(("last_starter", C.Grid(name, "team", last.select(unit="team", season="season", week="week", v="v")), (), []))
            if target in ("qb_rushing", "passing"):
                checks.append(("own_qb", C.Grid(name, "player", v, groups=pos), (), []))
        for label, grid, beside, extra in checks:
            s = C.score(board, rows, grid, beside=beside, extra_frames=extra)
            ok = s["lo"] > 0 and s["gain"] > s["copies_max"]
            print(f"  {name:22s} {target:10s} {horizon:4s} {label:12s} gain {100 * s['gain']:+.3f}% ({100 * s['lo']:+.3f} to {100 * s['hi']:+.3f}) range score {100 * s['range_gain']:+.3f}% ({100 * s['range_lo']:+.3f} to {100 * s['range_hi']:+.3f}) copies' max {100 * s['copies_max']:+.3f}% {'KEEPS' if ok else 'gone'}", flush=True)
            out.append({"input": name, "board": target, "horizon": horizon, "check": label, "gain": s["gain"], "lo": s["lo"], "hi": s["hi"], "copies_max": s["copies_max"], "keeps": ok})
            seas += [{"input": name, "board": target, "horizon": horizon, "check": label, "season": a, "gain": b} for a, b in s["seasons"].items()]
    pl.DataFrame(out).write_csv(HERE / "n10b_follow_tests.csv")
    pl.DataFrame(seas).write_csv(HERE / "n10b_follow_seasons.csv")
    print("\n== plain test's gain by season, the discoveries")
    s = pl.read_csv(HERE / "n10b_i141_seasons.csv").join(found.select("input", "board", "horizon"), on=["input", "board", "horizon"], how="semi")
    for (name, target, horizon), d in s.sort("season").group_by("input", "board", "horizon", maintain_order=True):
        print(f"  {name:22s} {target:10s} {horizon:4s} " + " ".join(f"{a % 100}:{100 * b:+.2f}" for a, b in d.select("season", "gain").iter_rows()))


if __name__ == "__main__":
    main()
