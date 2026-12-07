# ruff: noqa: E501
"""N10b, I141: every real-but-unpaid measure on the ten yardstick boards, and H6 (N10b_bets.md).

Run from pcf/:  python projects/retro/batches/n10b_i141.py > projects/retro/batches/n10b_i141.txt
"""

from pcf.core.seal import seal

seal()

import json  # noqa: E402
import sys  # noqa: E402
import warnings  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
WORKERS = 4


def wanted(grid: C.Grid, target: str, horizon: str) -> bool:
    if grid.row == "player":
        if target in ("team", "passing", "qb_rushing"):
            return False
        pos = {"rushing": ("RB",), "receiving": ("WR", "TE", "RB")}[target]
        return bool(set(pos) & set(grid.positions))
    return not (grid.name in M.FIVE_CALLS and target == "team" and horizon == "next")  # N7 ran it


def one_board(args) -> list[dict]:
    target, horizon, grids, sched = args
    warnings.filterwarnings("ignore")
    board = Y.load_board(target, horizon)
    rows = C.board_rows(board, sched)
    out = []
    played = None
    if "gsis_id" in board.keys:  # I259: coverage on rows he played against the rest, to 2024 only
        seasons = list(range(2016, C.LAST + 1))
        sn = M.part("player_game", "snaps", seasons).filter(c("offense_snaps") > 0).select("gsis_id", "game_id")
        st = M.part("player_game", "stats", seasons).select("gsis_id", "game_id")
        played = pl.concat([sn, st]).unique()
    for g in grids:
        if not wanted(g, target, horizon):
            continue
        r = C.score(board, rows, g)
        if r is None:
            continue
        kind = "player" if g.row == "player" else "team"
        gap = 0.0
        if played is not None:
            a, b = Y.coverage_check(board, C.frame_for(g, rows, board.keys), played)["columns"][g.name]
            gap = a - b
        r["cover_gap"] = gap
        out.append({"input": g.name, "board": target, "horizon": horizon, "kind": kind, **r})
    print(f"done {target} {horizon}: {len(out)} tests", file=sys.stderr, flush=True)
    return out


def h6(res: pl.DataFrame, wr: dict[str, float]) -> None:
    m = res.group_by("input").agg(found=c("discovery").any(), mean_z=c("z").mean(), tests=pl.len()).sort("input")
    m = m.with_columns(week_r=c("input").replace_strict(wr, return_dtype=pl.Float64))
    hi = (m["week_r"] >= 0.5).to_numpy()
    print(f"\n== H6: measures with week r 0.5+: {hi.sum()}; below: {(~hi).sum()}")
    rng = np.random.default_rng(C.SEED)
    for col, label in (("found", "share with a discovery"), ("mean_z", "mean z over its boards (beside the rule)")):
        v = m[col].cast(pl.Float64).to_numpy()
        a, b = v[hi], v[~hi]
        boot = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(10000)]
        lo, up = np.quantile(boot, [0.05, 0.95])
        print(f"  {label}: 0.5+ {a.mean():.3f}, below {b.mean():.3f}, difference {a.mean() - b.mean():+.3f} (90% {lo:+.3f} to {up:+.3f})")
    for r in m.sort("week_r", descending=True).iter_rows(named=True):
        print(f"    {r['input']:24s} week r {r['week_r']:+.2f} found {r['found']!s:5s} mean z {r['mean_z']:+.2f} tests {r['tests']}")


def main() -> None:
    grids, wr, sched = M.grids()
    jobs = [(t, h, grids, sched) for h in C.HORIZONS for t in C.TARGETS]
    with ProcessPoolExecutor(WORKERS) as pool:
        tests = [t for out in pool.map(one_board, jobs) for t in out]
    res = C.control(tests)
    print(f"\n== I141: {res.height} tests, {res['input'].n_unique()} measures; Benjamini-Hochberg survivors {int(res['bh'].sum())}; discoveries {int(res['discovery'].sum())}")
    for r in res.sort("p", "gain").iter_rows(named=True):
        print(f"  {r['input']:24s} {r['board']:10s} {r['horizon']:4s} gain {100 * r['gain']:+.3f}% ({100 * r['lo']:+.3f} to {100 * r['hi']:+.3f}) range score {100 * r['range_gain']:+.3f}% copies' max {100 * r['copies_max']:+.3f}% z {r['z']:+.2f} p {r['p']:.5f} bh {r['bh']} discovery {r['discovery']} cover {r['coverage']:.2f} played-gap {r['cover_gap']:+.2f}")
    res.write_csv(HERE / "n10b_i141_tests.csv")
    pl.DataFrame([{"input": t["input"], "board": t["board"], "horizon": t["horizon"], "season": s, "gain": g} for t in tests for s, g in t["seasons"].items()]).write_csv(HERE / "n10b_i141_seasons.csv")
    (HERE / "n10b_i141_weekr.json").write_text(json.dumps(wr, indent=0))
    h6(res, wr)


if __name__ == "__main__":
    main()
