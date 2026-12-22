"""Round two, step 4 (I1030, I1026), as fixed in EXPLORATION.md: does tied drawing pick better
lineups from a pool that offers stacks, against independent draws and against a plain stacking rule?
Arguments: `check` (3 null and 3 planted worlds; reads no real result), `real`."""

from __future__ import annotations

import importlib
import sys

import numpy as np
import od
import polars as pl
import ties

from pcf.validation.compare import block_interval

c = pl.col
m8 = importlib.import_module("08_main")
s9 = importlib.import_module("09_stacks")
QUARTER, PICKS, SHOCK = 5000, 150, 6.0
KINDS = ("none", "one", "two", "opp")


def world(f: pl.DataFrame, seed: int, shock: float) -> pl.DataFrame:
    """Every miss moved to another player of the same week, position and tier, then a shock shared
    by each team's QB and receivers. Ties are refitted on this frame."""
    d = f.filter((c("week_id") >= 201901) & c("y").is_not_null() & c("y").is_not_nan() & c("mean").is_not_null())
    d = od.tiers(d.select("game_id", "gsis_id", "team", "position", "week_id", "mean", "y")).sort(
        "week_id", "position", "tier", "gsis_id")
    rng = np.random.default_rng(seed)
    res = (d["y"] - d["mean"]).to_numpy()
    group = d.select(k=pl.struct("week_id", "position", "tier").rank("dense"))["k"].to_numpy()
    moved = res[np.lexsort((rng.random(d.height), group))]
    teams = d.select("game_id", "team").unique(maintain_order=True)
    teams = teams.with_columns(e=pl.Series(rng.standard_normal(teams.height) * shock))
    d = d.with_columns(res=pl.Series(moved)).join(teams, on=["game_id", "team"], how="left",
                                                  maintain_order="left")
    d = d.with_columns(new=c("mean") + c("res") + pl.when(c("position") != "RB").then(c("e")).otherwise(0.0))
    return f.join(d.select("game_id", "gsis_id", "new"), on=["game_id", "gsis_id"], how="left",
                  maintain_order="left").with_columns(y=pl.coalesce("new", "y")).drop("new")


def pick(value: np.ndarray, lu: np.ndarray) -> list[int]:
    got: list[int] = []
    sets: list[set] = []
    for i in np.argsort(-value, kind="stable"):
        s = set(lu[i].tolist())
        if all(len(s & t) <= m8.SHARED for t in sets):
            got.append(int(i))
            sets.append(s)
            if len(got) == PICKS:
                break
    return got


def run(f: pl.DataFrame, target_q: float) -> pl.DataFrame:
    z, grids = ties.marginals(f)
    d = m8.pool_table(f, z)
    pairs = ties.pair_table(z, ties.depth_roles(f)).filter(c("kind") == "same")
    weeks = sorted(d["week_id"].unique().to_list())
    tied = ties.rho_by_week(pairs, weeks)
    out = []
    for week in weeks:
        frame = d.filter(c("week_id") == week)
        w = s9.Week(week, frame)
        if min(len(i) for i in w.idx.values()) < 6:
            continue
        rng = np.random.default_rng([week, 21])
        parts = [s9.build(w, k, QUARTER, rng) for k in KINDS]
        lu = np.vstack(parts)
        kind = np.repeat(np.arange(len(KINDS)), [len(p) for p in parts])
        field = m8.lineups(w.pos, w.price, np.random.default_rng([week, 1]))
        real = np.sort(w.y[field].sum(axis=1))
        actual = w.y[lu].sum(axis=1)
        base = np.random.default_rng(week).standard_normal((frame.height, m8.DRAWS))
        indep = m8.draw(frame, grids, None, week, base)
        target = float(np.quantile(m8.totals(indep, field[::10]), target_q))
        picks = {"indep": pick(m8.chance(indep, lu, target), lu),
                 "tied": pick(m8.chance(m8.draw(frame, grids, tied, week, base), lu, target), lu)}
        # plain: the lineup holds a QB and his highest-projected receiver; rank by total projection
        best = np.full(len(w.pos), -1)
        for q in w.idx["QB"]:
            mine = np.flatnonzero(w.receiver & (w.team == w.team[q]))
            if len(mine):
                best[q] = mine[np.argmax(w.mean[mine])]
        holds = (lu == best[lu[:, 0]][:, None]).any(axis=1)
        value = np.where(holds, w.mean[lu].sum(axis=1), -np.inf)
        picks["plain"] = pick(value, lu)
        for name, got in picks.items():
            a = actual[got]
            pct = 0.5 * (np.searchsorted(real, a, "left") + np.searchsorted(real, a, "right")) / len(real)
            row = {"week_id": week, "season": week // 100, "method": name,
                   "percentile": 100 * float(pct.mean()),
                   "top1": 100 * float((a >= np.quantile(real, 0.99)).mean()),
                   "top5": 100 * float((a >= np.quantile(real, 0.95)).mean()),
                   "points": float(a.mean())}
            for i, k in enumerate(KINDS):
                row[f"share_{k}"] = float((kind[got] == i).mean())
            out.append(row)
    return pl.DataFrame(out)


def versus(res: pl.DataFrame, value: str, a: str, b: str, seasons=od.TEST) -> tuple:
    r = res.filter(c("season").is_in(seasons))
    x = r.filter(c("method") == a).sort("week_id")[value].to_numpy()
    y = r.filter(c("method") == b).sort("week_id")[value].to_numpy()
    lo, hi = block_interval(x - y, np.ones(len(x)), seed=0)
    return x.mean(), y.mean(), (x - y).mean(), lo, hi


def report(res: pl.DataFrame, per_season: bool) -> None:
    for a, b in (("tied", "indep"), ("tied", "plain"), ("indep", "plain")):
        for value in ("percentile", "top1", "top5", "points"):
            x, y, d, lo, hi = versus(res, value, a, b)
            print(f"   {a} vs {b}, {value:10s}: {x:.2f} vs {y:.2f}: {d:+.2f} ({lo:+.2f} to {hi:+.2f})")
            if per_season and value != "points":
                print("      " + "; ".join(
                    f"{s}: {versus(res, value, a, b, [s])[2]:+.2f} ({versus(res, value, a, b, [s])[3]:+.2f} to "
                    f"{versus(res, value, a, b, [s])[4]:+.2f})" for s in od.TEST))
    for name in ("indep", "tied", "plain"):
        g = res.filter(c("method") == name)
        print(f"   {name} picks by kind: " + ", ".join(f"{k} {100 * g[f'share_{k}'].mean():.0f}%" for k in KINDS))
    sys.stdout.flush()


def main() -> None:
    what = sys.argv[1]
    f = od.frame()
    if what == "check":
        for label, shock, seeds in (("null", 0.0, (1, 2, 3)), (f"planted {SHOCK:.0f} pts", SHOCK, (101, 102, 103))):
            for seed in seeds:
                print(f"\n== {label} world, seed {seed}")
                report(run(world(f, seed, shock), 0.99), False)
    else:
        res = run(f, 0.99)
        res.write_parquet(od.CACHE / "res_pick.parquet")
        print("== real scores")
        report(res, True)


if __name__ == "__main__":
    main()
