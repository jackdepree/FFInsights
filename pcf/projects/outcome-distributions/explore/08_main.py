"""Step 8, the two main tests, as fixed in EXPLORATION.md: I1025 (beat ECR) and I1026 (DFS and
best-ball lineups). Arguments: `1025`, `1026`."""

from __future__ import annotations

import importlib
import sys

import numpy as np
import od
import polars as pl
import ties
from scipy.stats import norm

from pcf.validation.compare import block_interval

c = pl.col
KEYS = od.KEYS
# single-player pieces that passed the 2022-23 rule: the quantile lines themselves (I1028) and the
# touchdown share of the projection as a column (I1017)
SHAPE_COLS: list[str] = ["tdshare"]


# ------------------------------------------------------------------ I1025
def with_shape_cols(f: pl.DataFrame) -> pl.DataFrame:
    r2 = importlib.import_module("round2")
    x = r2.parts(f.with_columns(mean=c("r1")))
    share = pl.when(c("r1") > 1).then((6 * c("m_td") + 4 * c("m_pass_td")) / c("r1")).otherwise(0.0)
    return x.with_columns(tdshare=share.clip(0, 1).fill_null(0).fill_nan(0))


def i1025(f: pl.DataFrame) -> None:
    f = with_shape_cols(f)
    info = f.select(*KEYS, "position", "season", "week_id", *SHAPE_COLS)
    steps = od.ranges(f.select(*KEYS, "mean"), f)
    lines_r1 = od.qr_walk(f, SHAPE_COLS)
    delta = lines_r1.join(steps.select(*KEYS, s10="q10", s50="q50", s90="q90"), on=KEYS).select(
        *KEYS, d10=c("q10") - c("s10"), d50=c("q50") - c("s50"), d90=c("q90") - c("s90"))
    bases = {n: pl.read_parquet(od.CACHE / f"base_{n}.parquet") for n in ("r1", "blend", "bar")}
    got: dict[str, dict[str, pl.DataFrame]] = {"old": {}, "own": {}, "delta": {}}
    for name, b in bases.items():
        b = b.select(*KEYS, "mean", "y", "q10", "q50", "q90")
        hist = b.select(*KEYS, "mean", "y").join(info, on=KEYS, how="left")
        lines = od.qr_walk(hist, SHAPE_COLS).select(*KEYS, n10="q10", n50="q50", n90="q90")
        own = b.join(lines, on=KEYS, how="left").with_columns(
            q10=pl.coalesce("n10", "q10"), q50=pl.coalesce("n50", "q50"),
            q90=pl.coalesce("n90", "q90")).drop("n10", "n50", "n90")
        print(f"{name}: rows with new lines {lines.height} of {b.height}")
        dlt = b.join(delta, on=KEYS, how="left").with_columns(
            q10=c("q10") + c("d10").fill_null(0), q50=c("q50") + c("d50").fill_null(0),
            q90=c("q90") + c("d90").fill_null(0))
        dlt = dlt.with_columns(q10=pl.min_horizontal("q10", "q50"), q90=pl.max_horizontal("q50", "q90"))
        for kind, x in (("old", b), ("own", own), ("delta", dlt)):
            got[kind][name] = od.with_loss(x.join(info.select(*KEYS, "position", "season", "week_id"),
                                                  on=KEYS, how="left"))
    for kind in ("old", "own", "delta"):
        print(f"\n== {kind}: score (coverage) " + ", ".join(
            f"{n} {got[kind][n]['loss'].mean():.4f} ({got[kind][n]['cover'].mean():.3f})" for n in bases))

    def line(label, a, b):
        od.record(label, a, b)
        print(f"   {od.by_level(a, b)}")
        a24, b24 = a.filter(c("season") == 2024), b.filter(c("season") == 2024)
        print(f"   2024 alone: {od.fmt(od.compare(a24, b24))}, {od.by_level(a24, b24)}, cover "
              f"{a24['cover'].mean():.3f} vs {b24['cover'].mean():.3f}")

    for kind in ("own", "delta"):
        for n in bases:
            line(f"I1025 {kind}: {n} new ranges vs {n} old", got[kind][n], got["old"][n])
        for n in ("r1", "blend"):
            line(f"I1025 {kind}: {n} vs bar, both new ranges", got[kind][n], got[kind]["bar"])
    for n in ("r1", "blend"):
        line(f"I1025 {n} vs bar, both old ranges", got["old"][n], got["old"]["bar"])
    for pos in od.POSITIONS:
        for n in ("r1", "blend"):
            a, b = (got["own"][x].filter(c("position") == pos) for x in (n, "bar"))
            print(f"   own lines, {n} vs bar, {pos}: {od.fmt(od.compare(a, b))}, cover {a['cover'].mean():.3f}")


# ------------------------------------------------------------------ I1026
SLOTS = {"QB": (8000, 5000, 10), "RB": (9000, 4000, 12), "WR": (9000, 3500, 18), "TE": (7000, 3000, 8)}
POOL = {"QB": 20, "RB": 40, "WR": 50, "TE": 20}
CAP, FLOOR = 47000, 42000
LINEUPS, DRAWS, PICKS, SHARED = 20000, 4000, 20, 6
ROSTERS, ROSTER = 300, {"QB": 2, "RB": 4, "WR": 5, "TE": 2}


def pool_table(f: pl.DataFrame, z: pl.DataFrame) -> pl.DataFrame:
    roles = ties.depth_roles(f)
    d = od.on_rows_keys().join(f.select(*KEYS, "ecr_rank"), on=KEYS).join(z, on=KEYS).join(
        roles, on=KEYS, how="left")
    d = d.sort("week_id", "position", "ecr_rank", "gsis_id")
    d = d.with_columns(no=c("ecr_rank").rank("ordinal").over("week_id", "position").cast(pl.Int64))
    d = d.filter(c("no") <= c("position").replace_strict(POOL, return_dtype=pl.Int64))
    price = pl.lit(0.0)
    for p, (top, floor, k) in SLOTS.items():
        price = pl.when(c("position") == p).then(floor + (top - floor) * (-(c("no") - 1) / k).exp()).otherwise(price)
    return d.with_columns(price=(price / 100).round() * 100)


def lineups(pos: np.ndarray, price: np.ndarray, rng) -> np.ndarray:
    """LINEUPS random valid lineups: QB, 2 RB, 3 WR, TE, FLEX."""
    idx = {p: np.flatnonzero(pos == p) for p in POOL}
    flex = np.flatnonzero(np.isin(pos, ["RB", "WR", "TE"]))
    out = np.empty((0, 8), int)
    while len(out) < LINEUPS:
        n = 100000
        cand = np.column_stack(
            [rng.choice(idx["QB"], n)] + [rng.choice(idx["RB"], n) for _ in range(2)]
            + [rng.choice(idx["WR"], n) for _ in range(3)] + [rng.choice(idx["TE"], n), rng.choice(flex, n)])
        s = np.sort(cand, axis=1)
        ok = (np.diff(s, axis=1) > 0).all(axis=1)
        cost = price[cand].sum(axis=1)
        out = np.vstack([out, cand[ok & (cost <= CAP) & (cost >= FLOOR)]])
    return out[:LINEUPS]


def correlation(d: pl.DataFrame, rhos: dict | None, week: int) -> np.ndarray:
    n = d.height
    r = np.eye(n)
    if rhos is None:
        return r
    team, role = d["team"].to_list(), d["role"].to_list()
    for i in range(n):
        for j in range(i + 1, n):
            if team[i] == team[j] and role[i] and role[j]:
                a, b = sorted((role[i], role[j]))
                r[i, j] = r[j, i] = rhos.get((week, "same", a, b), 0.0)
    return ties.nearest_corr(r)


def draw(d: pl.DataFrame, grids: dict, rhos: dict | None, week: int, base: np.ndarray) -> np.ndarray:
    """DRAWS x players of points; the same base normals whatever the correlation."""
    e = np.linalg.cholesky(correlation(d, rhos, week)) @ base
    u = norm.cdf(e)
    n = len(ties.LEVELS_GRID)
    idx = np.minimum((u * n).astype(int), n - 1)
    mean, group = d["mean"].to_numpy(), d["group"].to_list()
    return np.stack([mean[i] + grids[(week, group[i])][idx[i]] for i in range(d.height)], axis=1).astype(np.float32)


def totals(x: np.ndarray, lu: np.ndarray) -> np.ndarray:
    out = x[:, lu[:, 0]].copy()
    for k in range(1, lu.shape[1]):
        out += x[:, lu[:, k]]
    return out


def pick(prob: np.ndarray, lu: np.ndarray) -> list[int]:
    got: list[int] = []
    sets: list[set] = []
    for i in np.argsort(-prob, kind="stable"):
        s = set(lu[i])
        if all(len(s & t) <= SHARED for t in sets):
            got.append(int(i))
            sets.append(s)
            if len(got) == PICKS:
                break
    return got


def chance(x: np.ndarray, lu: np.ndarray, target: float) -> np.ndarray:
    return np.concatenate([(totals(x, lu[i:i + 2000]) >= target).mean(axis=0)
                           for i in range(0, len(lu), 2000)])


def best_ball(x: np.ndarray, rosters: list[dict]) -> np.ndarray:
    """(draws, rosters): each roster's best QB, 2 RB, 3 WR, TE and one FLEX."""
    out = []
    for r in rosters:
        s = {p: np.sort(x[:, r[p]], axis=1)[:, ::-1] for p in ROSTER}
        flex = np.max(np.column_stack([s["RB"][:, 2:], s["WR"][:, 3:], s["TE"][:, 1:]]), axis=1)
        out.append(s["QB"][:, 0] + s["RB"][:, :2].sum(1) + s["WR"][:, :3].sum(1) + s["TE"][:, 0] + flex)
    return np.stack(out, axis=1)


def qloss(actual: np.ndarray, sims: np.ndarray) -> tuple[float, float]:
    q = np.quantile(sims, od.LEVELS, axis=0)
    loss = np.mean([np.maximum(t * (actual - q[i]), (t - 1) * (actual - q[i])) for i, t in enumerate(od.LEVELS)])
    return float(loss), float(((actual >= q[0]) & (actual <= q[2])).mean())


def run_lineups(f: pl.DataFrame, copies: int, full: bool = True) -> pl.DataFrame:
    """One row per week and method (indep, tied, copy_k)."""
    z, grids = ties.marginals(f)
    d = pool_table(f, z)
    pairs = ties.pair_table(z, ties.depth_roles(f)).filter(c("kind") == "same")
    weeks = sorted(d["week_id"].unique().to_list())
    rhos = {"indep": None, "tied": ties.rho_by_week(pairs, weeks)}
    for s in range(1, copies + 1):
        rhos[f"copy_{s}"] = ties.rho_by_week(ties.shuffle_partner(pairs, s), weeks)
    out = []
    for week in weeks:
        w = d.filter(c("week_id") == week)
        rng = np.random.default_rng(week)
        pos, price, y = w["position"].to_numpy(), w["price"].to_numpy(), w["y"].to_numpy().astype(np.float32)
        if min((pos == p).sum() for p in POOL) < 6:
            continue
        lu = lineups(pos, price, rng)
        actual = y[lu].sum(axis=1)
        bar = np.quantile(actual, 0.99)
        base = rng.standard_normal((w.height, DRAWS))
        indep = draw(w, grids, None, week, base)
        target = float(np.quantile(totals(indep, lu[::10]), 0.99))
        rosters = [{p: rng.choice(np.flatnonzero(pos == p), k, replace=False) for p, k in ROSTER.items()}
                   for _ in range(ROSTERS)]
        best = best_ball(y[None, :], rosters)[0]
        for name, rho in rhos.items():
            x = indep if rho is None else draw(w, grids, rho, week, base)
            got = pick(chance(x, lu, target), lu)
            row = {"week_id": week, "season": week // 100, "method": name,
                   "clear": float((actual[got] > bar).mean()), "points": float(actual[got].mean()),
                   "bar": float(bar)}
            if full and not name.startswith("copy"):
                row["all_loss"], row["all_cover"] = qloss(actual[:4000], totals(x, lu[:4000]))
                row["pick_loss"], row["pick_cover"] = qloss(actual[got], totals(x, lu[got]))
                row["bb_loss"], row["bb_cover"] = qloss(best, best_ball(x, rosters))
                teams = w["team"].to_numpy()
                row["mates"] = float(np.mean([8 - len(set(teams[lu[i]])) for i in got]))
            out.append(row)
        print(".", end="", flush=True)
    print()
    return pl.DataFrame(out, infer_schema_length=None)


def versus(res: pl.DataFrame, value: str, method: str = "tied", seasons=od.TEST) -> tuple:
    """method minus indep on `value`, per week, with a 90% interval resampling weeks."""
    r = res.filter(c("season").is_in(seasons))
    a = r.filter(c("method") == method).sort("week_id")[value].to_numpy()
    b = r.filter(c("method") == "indep").sort("week_id")[value].to_numpy()
    d = a - b
    lo, hi = block_interval(d, np.ones(len(d)), seed=0)
    return a.mean(), b.mean(), d.mean(), lo, hi


def report(res: pl.DataFrame, copies: int) -> None:
    for seasons in (od.TEST, [2022, 2023], [2024], [2022], [2023]):
        a, b, d, lo, hi = versus(res, "clear", seasons=seasons)
        print(f"{seasons}: picked lineups clearing the top-1% bar (stand-in prices and bar): tied {a:.4f}, "
              f"independent {b:.4f}, difference {d:+.4f} ({lo:+.4f} to {hi:+.4f}), relative "
              f"{100 * d / b:+.1f}% ({100 * lo / b:+.1f} to {100 * hi / b:+.1f})")
        a, b, d, lo, hi = versus(res, "points", seasons=seasons)
        print(f"      mean points of picked lineups {a:.2f} vs {b:.2f}: {d:+.2f} ({lo:+.2f} to {hi:+.2f})")
    real = versus(res, "clear")[2]
    nulls = [versus(res, "clear", f"copy_{s}")[2] for s in range(1, copies + 1)]
    if nulls:
        print(f"shuffled ties: difference {min(nulls):+.4f} to {max(nulls):+.4f}; real {real:+.4f} beats "
              f"{sum(real > n for n in nulls)}/{copies}")
    if "all_loss" in res.columns:
        print(f"teammates doubled up per picked lineup: tied {res.filter(c('method') == 'tied')['mates'].mean():.2f}, "
              f"independent {res.filter(c('method') == 'indep')['mates'].mean():.2f}")
        for key, label in (("all", "random lineups"), ("pick", "picked lineups"), ("bb", "best-ball rosters")):
            for seasons in (od.TEST, [2024]):
                a, b, d, lo, hi = versus(res, f"{key}_loss", seasons=seasons)
                cov = versus(res, f"{key}_cover", seasons=seasons)
                print(f"range score of {label} totals {seasons}: gain {-100 * d / b:+.2f}% "
                      f"({-100 * hi / b:+.2f} to {-100 * lo / b:+.2f}), cover {cov[0]:.3f} vs {cov[1]:.3f}")


def i1026(f: pl.DataFrame) -> None:
    res = run_lineups(f, od.COPIES)
    res.write_parquet(od.CACHE / "res_lineups.parquet")
    report(res, od.COPIES)
    # W37: a shock shared by each team's passer and receivers, written into the real scores
    rng = np.random.default_rng(7)
    teams = f.select("game_id", "team").unique().sort("game_id", "team")
    teams = teams.with_columns(shock=pl.Series(rng.normal(0, 6, teams.height)))
    g = f.join(teams, on=["game_id", "team"], how="left", maintain_order="left").with_columns(
        y=pl.when(c("position").is_in(["QB", "WR", "TE"])).then(c("y") + c("shock")).otherwise(c("y")))
    print("\n== planted: a shared passing-game shock of 6 points (sd) in the real scores")
    report(run_lineups(g.drop("shock"), 0, full=False), 0)


def main() -> None:
    f = od.frame()
    for p in sys.argv[1:] or ["1025", "1026"]:
        globals()[f"i{p}"](f)
        od.save_results(f"main_{p}")
        od.RESULTS.clear()


if __name__ == "__main__":
    main()
