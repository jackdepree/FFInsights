# ruff: noqa: E501
"""N16, I564: I141's player measures read within the player's role (N16_bets.md).

A measure's value less the mean of that value, the same week, over players who share his role last
season (roles-archetypes, retrospective), or his position where he has none. N10b's control, 99
copies a test, its own Benjamini-Hochberg family; discoveries are then checked beside the experts.

Run from pcf/:  python projects/retro/batches/n16_i564.py > projects/retro/batches/n16_i564.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
COPIES = 99
LEAST_IN_ROLE = 5
WORKERS = 2  # N17 may share the PC
ROLES_RUN = "696a3f0b827f48549dfc9e3393655df1"


def roles(pos: pl.DataFrame) -> pl.DataFrame:
    """unit, season, role: last season's fine role (his team with most snaps), else his position."""
    h = pl.scan_parquet(get_config().zone("outputs") / "roles-archetypes" / ROLES_RUN / "history.parquet")
    h = h.filter(c("season") < C.LAST, c("side") == "offense").collect()
    h = h.sort(["gsis_id", "season", "snaps", "team"], descending=[False, False, True, False]).group_by("gsis_id", "season", maintain_order=True).first()
    h = h.select(unit="gsis_id", season=(c("season") + 1).cast(pl.Int32), role="role")
    return pos.join(h, on=["unit", "season"], how="left").with_columns(role=pl.coalesce("role", "group"))


def within(grid: C.Grid, r: pl.DataFrame) -> C.Grid:
    t = grid.table.join(r.filter(c("group").is_in(list(grid.positions))), on=["unit", "season"], how="inner")
    t = t.with_columns(
        n_role=c("v").count().over("season", "week", "role"),
        m_role=c("v").mean().over("season", "week", "role"),
        m_pos=c("v").mean().over("season", "week", "group"),
    )
    t = t.with_columns(v=c("v") - pl.when(c("n_role") >= LEAST_IN_ROLE).then(c("m_role")).otherwise(c("m_pos")))
    return C.Grid(grid.name, "player", t.select("unit", "season", "week", "v"), positions=grid.positions, groups=grid.groups)


def wanted(grid: C.Grid, target: str) -> bool:
    pos = {"rushing": ("RB",), "receiving": ("WR", "TE", "RB")}[target]
    return bool(set(pos) & set(grid.positions))


def one_board(args) -> list[dict]:
    target, horizon, grids, sched = args
    warnings.filterwarnings("ignore")
    board = Y.load_board(target, horizon)
    rows = C.board_rows(board, sched)
    out = []
    for g in grids:
        if not wanted(g, target):
            continue
        r = C.score(board, rows, g, copies=COPIES)
        if r is None:
            continue
        out.append({"input": g.name, "board": target, "horizon": horizon, "kind": "player", **r})
        print(f"  {target} {horizon} {g.name}", file=sys.stderr, flush=True)
    return out


def player_grids() -> tuple[list[C.Grid], list[C.Grid], pl.DataFrame]:
    """N10b's player grids (as `M.grids` builds them), the within-role forms, and the schedule."""
    sched = M.schedule()
    pos = M.positions_by_season()
    plain = []
    for name, (positions, games, form) in M.player_games(sched).items():
        if form == "season":
            t = C.last_season(games.group_by("unit", "season").agg(v=c("num").sum() / c("den").sum()))
        else:
            pad = pos.join(games.select("unit", "season").unique(), on=["unit", "season"], how="anti")
            pad = pad.join(games.select("unit").unique(), on="unit", how="semi").select("unit", "season", week=pl.lit(None, pl.Int32), num=None, den=None)
            t = C.rolled(pl.concat([games.with_columns(c("week").cast(pl.Int32)), pad], how="diagonal_relaxed"))
        plain.append(C.Grid(name, "player", t, positions=positions, groups=pos))
    r = roles(pos)
    share = r.filter(c("season") >= 2019, c("group").is_in(["RB", "WR", "TE"]))
    print(f"players 2019-2024 with a role from last season: {float((share['role'] != share['group']).mean()):.2f}")
    return plain, [within(g, r) for g in plain], sched


def follow(found: pl.DataFrame, within_g: list[C.Grid], plain_g: list[C.Grid], sched: pl.DataFrame, tag: str = "follow") -> None:
    by, plain = {g.name: g for g in within_g}, {g.name: g for g in plain_g}
    run = M.plays(sched).filter((c("play_type") == "run") & (c("qb_kneel").fill_null(0) != 1))
    ypc = C.Grid("opp_ypc", "opponent", C.rolled(M._games(run, "defteam", c("yards_gained"), pl.lit(1.0))))
    out, seas = [], []
    for d in found.sort("input", "board", "horizon").iter_rows(named=True):
        name, target, horizon = d["input"], d["board"], d["horizon"]
        board = Y.load_board(target, horizon)
        rows = C.board_rows(board, sched)
        g = by[name]
        groups = tuple(board.base.expert_groups())
        checks = [("experts", groups, [])]
        if target == "rushing":
            checks.append(("experts+opp_ypc", groups, [C.frame_for(ypc, rows, board.keys)]))
        real = C.frame_for(g, rows, board.keys)
        if real[name].null_count() > 0.02 * real.height:
            checks.append(("has_value", (), [real.select(*board.keys, has=c(name).is_not_null().cast(pl.Float64))]))
        # beside the plain form: does reading it within role add anything the plain value lacks?
        pf = C.frame_for(plain[name], rows, board.keys).rename({name: "plain_form"})
        checks.append(("beside_plain", (), [pf]))
        for label, beside, extra in checks:
            s = C.score(board, rows, g, beside=beside, extra_frames=extra, copies=COPIES)
            ok = s["lo"] > 0 and s["gain"] > s["copies_max"]
            print(f"  {name:22s} {target:10s} {horizon:4s} {label:16s} gain {100 * s['gain']:+.3f}% ({100 * s['lo']:+.3f} to {100 * s['hi']:+.3f}) range score {100 * s['range_gain']:+.3f}% ({100 * s['range_lo']:+.3f} to {100 * s['range_hi']:+.3f}) copies' max {100 * s['copies_max']:+.3f}% {'KEEPS' if ok else 'gone'}", flush=True)
            out.append({"input": name, "board": target, "horizon": horizon, "check": label, "gain": s["gain"], "lo": s["lo"], "hi": s["hi"], "copies_max": s["copies_max"], "keeps": ok})
            seas += [{"input": name, "board": target, "horizon": horizon, "check": label, "season": a, "gain": b} for a, b in s["seasons"].items()]
    if not out:
        print("  nothing to check")
        return
    pl.DataFrame(out).write_csv(HERE / f"n16_i564_{tag}_tests.csv")
    pl.DataFrame(seas).write_csv(HERE / f"n16_i564_{tag}_seasons.csv")


def main() -> None:
    plain_g, within_g, sched = player_grids()
    jobs = [(t, h, within_g, sched) for h in C.HORIZONS for t in ("rushing", "receiving")]
    with ProcessPoolExecutor(WORKERS) as pool:
        tests = [t for out in pool.map(one_board, jobs) for t in out]
    res = C.control(tests)
    n10b = pl.read_csv(HERE / "n10b_i141_tests.csv").select("input", "board", "horizon", plain_gain="gain", plain_discovery="discovery")
    res = res.join(n10b, on=["input", "board", "horizon"], how="left")
    print(f"\n== I564: {res.height} tests, {res['input'].n_unique()} measures; Benjamini-Hochberg survivors {int(res['bh'].sum())}; discoveries {int(res['discovery'].sum())}")
    for r in res.sort("p", "gain").iter_rows(named=True):
        print(f"  {r['input']:22s} {r['board']:10s} {r['horizon']:4s} within role {100 * r['gain']:+.3f}% ({100 * r['lo']:+.3f} to {100 * r['hi']:+.3f}) range score {100 * r['range_gain']:+.3f}% copies' max {100 * r['copies_max']:+.3f}% p {r['p']:.5f} bh {r['bh']} discovery {r['discovery']} | plain {100 * (r['plain_gain'] or 0):+.3f}% discovery {r['plain_discovery']}")
    res.write_csv(HERE / "n16_i564_tests.csv")
    pl.DataFrame([{"input": t["input"], "board": t["board"], "horizon": t["horizon"], "season": s, "gain": g} for t in tests for s, g in t["seasons"].items()]).write_csv(HERE / "n16_i564_seasons.csv")
    print("\n== each discovery checked", flush=True)
    follow(res.filter(c("discovery")), within_g, plain_g, sched)


if __name__ == "__main__":
    main()
