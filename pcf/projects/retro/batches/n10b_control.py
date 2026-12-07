# ruff: noqa: E501
"""N10b: can the control pass, and does it stay quiet on noise? (N10b_bets.md, step 6.)

Planted inputs are built from the board's own future misses (y minus the crude forecast), averaged
by team-season or player-season, plus noise; they are leaky on purpose and are only a test of the
control. Noise traits are random numbers per unit-season.

Run from pcf/:  python projects/retro/batches/n10b_control.py > projects/retro/batches/n10b_control.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.data.gateway import TableSource  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent


def main() -> None:
    sched = TableSource(seasons=list(range(2016, C.LAST + 1))).part("team_game", "schedule")
    rng = np.random.default_rng(1)
    tests, seas = [], []
    for target, unit in (("rushing", "team"), ("receiving", "player"), ("team", "team")):
        board = Y.load_board(target, "next")
        rows = C.board_rows(board, sched)
        base = board.forecast()
        key = "team" if unit == "team" else "gsis_id"
        miss = base.join(rows.select(*dict.fromkeys([*board.keys, key])), on=board.keys, how="inner")
        miss = miss.group_by(c(key).alias("unit"), "season").agg(m=(c("y") - c("mean")).mean()).sort("unit", "season")
        miss = miss.with_columns(c("season").cast(pl.Int32))
        # every training season gets a planted value too, from the rows' own outcomes
        early = board.features.join(board.outcomes, on=board.keys).filter(c("step_season") < 2019)
        early = early.join(rows.select(*dict.fromkeys([*board.keys, key, "season"])).rename({"season": "s"}), on=board.keys, suffix="_r")
        k2 = key if key in early.columns else f"{key}_r"
        early = early.group_by(c(k2).alias("unit"), c("s").alias("season")).agg(m=(c("y") - c("y_s" if "y_s" in early.columns else "off_y_s")).mean())
        early = early.with_columns(c("season").cast(pl.Int32)).sort("unit", "season")
        miss = pl.concat([early.select("unit", "season", "m"), miss.select("unit", "season", "m")])
        sd = float(miss["m"].std())
        weeks = pl.DataFrame({"week": pl.arange(1, C.WEEKS + 1, eager=True).cast(pl.Int32)})

        def grid(name, v, m=miss, row=unit, w=weeks):
            t = m.select("unit", "season").with_columns(v=pl.Series(v)).join(w, how="cross")
            return C.Grid(name, row, t.select("unit", "season", "week", "v"))

        noise = rng.standard_normal(miss.height)
        # noise multipliers: size the plant near +0.1%, +0.25%, +0.5%
        found = {}
        for k in (2, 3, 4, 6, 8, 12, 16, 24, 32):
            g = grid("plant", miss["m"].to_numpy() / sd + k * noise)
            r = C.score(board, rows, g, copies=0)
            found[k] = r["gain"]
        print(f"{target}: gain by noise multiplier " + ", ".join(f"{k}: {100 * v:+.3f}%" for k, v in found.items()), flush=True)
        for want in (0.001, 0.0025, 0.005):
            k = min(found, key=lambda x: abs(np.log(max(found[x], 1e-6) / want)))
            g = grid("plant", miss["m"].to_numpy() / sd + k * noise)
            r = C.score(board, rows, g)
            tests.append({"input": f"plant_{100 * want:g}", "board": target, "horizon": "next", "kind": unit, **r})
        for i in range(20 if target == "rushing" else 10):
            r = C.score(board, rows, grid(f"noise{i}", rng.standard_normal(miss.height)))
            tests.append({"input": f"noise{i}", "board": target, "horizon": "next", "kind": unit, **r})
        print(f"{target} done", flush=True)
    out = C.control(tests)
    print(f"\ntests {out.height}")
    for r in out.filter(c("input").str.starts_with("plant") | c("discovery")).sort("board", "input").iter_rows(named=True):
        print(f"  {r['board']:10s} {r['input']:10s} gain {100 * r['gain']:+.3f}% ({100 * r['lo']:+.3f} to {100 * r['hi']:+.3f}) z {r['z']:+.2f} p {r['p']:.4f} copies' max {100 * r['copies_max']:+.3f}% discovery {r['discovery']}")
    n = out.filter(c("input").str.starts_with("noise"))
    print(f"noise traits: {n.height}; discoveries {int(n['discovery'].sum())}; share with p <= 0.05: {float((n['p'] <= 0.05).mean()):.3f}")
    for t in tests:
        seas += [{"input": t["input"], "board": t["board"], "season": s, "gain": g} for s, g in t["seasons"].items()]
    pl.DataFrame(seas).write_csv(HERE / "n10b_control_seasons.csv")


if __name__ == "__main__":
    main()
