# ruff: noqa: E501
"""N16, I562: who owns a team's fourth-down go rate over expected, with the head coach and the
coordinator crossed (N16_bets.md).

Run from pcf/:  python projects/retro/batches/n16_i562.py > projects/retro/batches/n16_i562.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from scipy import stats as sps  # noqa: E402

from pcf.config import get_config  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402
import n10b_i410 as I  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
SEED = 20261207
GROUPS = ((1, 1, "HC kept, coordinator kept"), (1, 0, "HC kept, coordinator changed"), (0, 1, "HC changed, coordinator kept"), (0, 0, "HC changed, coordinator changed"))


def named(sched: pl.DataFrame) -> pl.DataFrame:
    """team, season t: whether each coordinator is named in both t and t+1."""
    k = pl.scan_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").filter(c("season") <= C.LAST).collect()
    rows = [{"team": r["team"], "season": r["season"], "oc_o": I.person(r["oc_open"]), "dc_o": I.person(r["dc_open"]), "oc_l": I.person(r["oc_final"] or r["oc"]), "dc_l": I.person(r["dc_final"] or r["dc"])} for r in k.iter_rows(named=True)]
    t = pl.DataFrame(rows, infer_schema_length=None).with_columns(c("season").cast(pl.Int32))
    nxt = t.select("team", (c("season") - 1).alias("season"), dc_n="dc_o", oc_n="oc_o")
    return t.join(nxt, on=["team", "season"]).select("team", "season", def_named=c("dc_l").is_not_null() & c("dc_n").is_not_null(), off_named=c("oc_l").is_not_null() & c("oc_n").is_not_null())


def boot_r(q: pl.DataFrame, rng) -> tuple[float, float, float]:
    x, y, g = q["v"].to_numpy(), q["nxt"].to_numpy(), q["team"].to_numpy()
    u, inv = np.unique(g, return_inverse=True)
    idx = [np.flatnonzero(inv == i) for i in range(len(u))]
    bs = []
    for _ in range(4000):
        ix = np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])
        bs.append(np.corrcoef(x[ix], y[ix])[0, 1])
    lo, hi = np.nanquantile(bs, [0.05, 0.95])
    return float(np.corrcoef(x, y)[0, 1]), float(lo), float(hi)


def fit(q: pl.DataFrame, coord: str, others: list[str]) -> None:
    """Four crossed groups (base: both changed) and N10b's other owners, clustered by team."""
    x = q["v"].to_numpy()
    h, d = q["head_coach"].cast(pl.Float64).to_numpy(), q[coord].cast(pl.Float64).to_numpy()
    cells = np.column_stack([h * d, h * (1 - d), (1 - h) * d])
    S = np.column_stack([q[o].cast(pl.Float64).to_numpy() for o in others])
    X = np.column_stack([np.ones(len(x)), x, cells, S, x[:, None] * cells, x[:, None] * S])
    g = q["team"].to_numpy()
    b, _, df = I.clustered(X, q["nxt"].to_numpy(), g)
    inv = np.linalg.pinv(X.T @ X)
    e = q["nxt"].to_numpy() - X @ b
    groups = np.unique(g)
    meat = sum(np.outer(X[g == k].T @ e[g == k], X[g == k].T @ e[g == k]) for k in groups)
    G, n, p = len(groups), len(x), X.shape[1]
    V = inv @ meat @ inv * G / (G - 1) * (n - 1) / (n - p)
    j = 2 + 3 + len(others)  # first slope term: HC&coord, HC only, coord only
    n11, n10, n01, n00 = cells[:, 0].sum(), cells[:, 1].sum(), cells[:, 2].sum(), len(x) - cells.sum()
    wk, wc = (n11 + n10) / len(x), (n01 + n00) / len(x)

    def show(label: str, weights: tuple[float, float, float]) -> None:
        a = np.zeros(len(b))
        a[j : j + 3] = weights
        est, se = float(a @ b), float(np.sqrt(a @ V @ a))
        t = sps.t.ppf(0.95, df)
        print(f"    {label:58s} {est:+.3f} (90% {est - t * se:+.3f} to {est + t * se:+.3f})")

    show("coordinator kept, within head coach kept", (1, -1, 0))
    show("coordinator kept, within head coach changed", (0, 0, 1))
    show("THE COORDINATOR'S TERM (the two, weighted by pairs)", (wk, -wk, wc))
    show("head coach kept, within coordinator changed", (0, 1, 0))
    show("head coach kept, within coordinator kept", (1, 0, -1))
    show("both kept against both changed", (1, 0, 0))


def main() -> None:
    sched = M.schedule()
    M.SEASONS = list(range(2006, C.LAST + 1))
    side, g = M.team_games(sched)["off_go_oe"]
    v = g.group_by(c("unit").alias("team"), "season").agg(v=c("num").sum() / c("den").sum())
    v = v.with_columns(c("season").cast(pl.Int32), v=c("v").fill_nan(None)).drop_nulls("v")
    v = v.with_columns(v=c("v") - c("v").mean().over("season"))
    p = v.join(v.select("team", (c("season") - 1).alias("season"), nxt="v"), on=["team", "season"])
    flags = I.stayed(sched)
    q = p.join(flags, on=["team", "season"]).drop_nulls().join(named(sched), on=["team", "season"]).sort("team", "season")
    print(f"== I562: fourth-down go rate over expected, season to next; {q.height} pairs (N10b's), seasons {q['season'].min()}-{q['season'].max()}")
    rng = np.random.default_rng(SEED)
    for coord, key, others in (
        ("def_coord", "def_named", ["off_coord", "qb", "line", "receivers"]),
        ("off_coord", "off_named", ["def_coord", "qb", "line", "receivers"]),
    ):
        who = "defensive" if coord == "def_coord" else "offensive"
        for label, d in ((f"{who} coordinator named in both seasons", q.filter(c(key))), ("every N10b pair (an unnamed coordinator takes the head coach's flag)", q)):
            print(f"\n  -- {who} coordinator; {label}: {d.height} pairs")
            for h, k, name in GROUPS:
                s = d.filter((c("head_coach") == bool(h)) & (c(coord) == bool(k)))
                if s.height < 12:
                    print(f"    {name:34s} {s.height} pairs, too few")
                    continue
                r = boot_r(s, rng)
                slope = float(np.polyfit(s["v"].to_numpy(), s["nxt"].to_numpy(), 1)[0])
                print(f"    {name:34s} r {r[0]:+.2f} ({r[1]:+.2f} to {r[2]:+.2f}) slope {slope:+.2f}, {s.height} pairs")
            fit(d, coord, others)
    for lo, hi in ((2012, 2017), (2018, 2023)):
        d = q.filter(c("def_named") & c("season").is_between(lo, hi))
        print(f"\n  -- defensive coordinator, seasons t {lo}-{hi}: {d.height} pairs")
        fit(d, "def_coord", ["off_coord", "qb", "line", "receivers"])


def after(sched: pl.DataFrame) -> None:
    """Added after the first result (not part of the pass rule): the coordinator term again with
    season t's share of games won and defense quality, each times x, in the fit."""
    M.SEASONS = list(range(2006, C.LAST + 1))
    games = M.team_games(sched)
    side, g = games["off_go_oe"]
    v = g.group_by(c("unit").alias("team"), "season").agg(v=c("num").sum() / c("den").sum())
    v = v.with_columns(c("season").cast(pl.Int32), v=c("v").fill_nan(None)).drop_nulls("v")
    v = v.with_columns(v=c("v") - c("v").mean().over("season"))
    p = v.join(v.select("team", (c("season") - 1).alias("season"), nxt="v"), on=["team", "season"])
    q = p.join(I.stayed(sched), on=["team", "season"]).drop_nulls().join(named(sched), on=["team", "season"])
    res = M.part("team_game", "schedule").select("game_id", "team", "season", "game_type")
    pbp = M.plays(sched).group_by("game_id").agg(result=c("result").first(), home=c("home_team").first())
    w = res.filter(c("game_type") == "REG").join(pbp, on="game_id")
    m = pl.when(c("team") == c("home")).then(c("result")).otherwise(-c("result"))
    w = w.group_by("team", "season").agg(win=((m > 0).cast(pl.Float64) + (m == 0).cast(pl.Float64) * 0.5).mean())
    epa = games["def_pass_epa"][1].group_by(c("unit").alias("team"), "season").agg(dpass=c("num").sum() / c("den").sum())
    q = q.join(w.with_columns(c("season").cast(pl.Int32)), on=["team", "season"]).join(epa.with_columns(c("season").cast(pl.Int32)), on=["team", "season"])
    q = q.with_columns(c("win") - c("win").mean().over("season"), c("dpass") - c("dpass").mean().over("season"))
    d = q.filter(c("def_named")).sort("team", "season")
    x = d["v"].to_numpy()
    h, k = d["head_coach"].cast(pl.Float64).to_numpy(), d["def_coord"].cast(pl.Float64).to_numpy()
    for extra in (["win"], ["win", "dpass"]):
        cells = np.column_stack([h * k, h * (1 - k), (1 - h) * k])
        S = np.column_stack([d[o].cast(pl.Float64).to_numpy() for o in ["off_coord", "qb", "line", "receivers", *extra]])
        X = np.column_stack([np.ones(len(x)), x, cells, S, x[:, None] * cells, x[:, None] * S])
        team = d["team"].to_numpy()
        y = d["nxt"].to_numpy()
        b, _, df = I.clustered(X, y, team)
        inv = np.linalg.pinv(X.T @ X)
        e = y - X @ b
        meat = sum(np.outer(X[team == t].T @ e[team == t], X[team == t].T @ e[team == t]) for t in np.unique(team))
        G, n, pcount = len(np.unique(team)), len(x), X.shape[1]
        V = inv @ meat @ inv * G / (G - 1) * (n - 1) / (n - pcount)
        j = 2 + 3 + S.shape[1]
        wk = float(h.mean())
        a = np.zeros(len(b))
        a[j : j + 3] = (wk, -wk, 1 - wk)
        est, se = float(a @ b), float(np.sqrt(a @ V @ a))
        t = sps.t.ppf(0.95, df)
        print(f"  ADDED AFTER: coordinator's term with season t's {' and '.join(extra)} x last value in the fit: {est:+.3f} (90% {est - t * se:+.3f} to {est + t * se:+.3f}), {len(x)} pairs")
    print(f"  ADDED AFTER: season t's win share, coordinator kept {float(d.filter(c('def_coord'))['win'].mean()):+.3f}, changed {float(d.filter(~c('def_coord'))['win'].mean()):+.3f} (against the season's average)")


if __name__ == "__main__":
    main()
    after(M.schedule())
