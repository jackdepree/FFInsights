"""I1540's shared code: the backs' runs, the situation held, the measures and the walk-forward
forecast (TESTS_RULES.md). Reads 2016-2024 only. Run scripts from pcf/ with PYTHONPATH=src and
PCF_DATA_DIR."""

from __future__ import annotations

import glob
import os
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
HERE = Path(__file__).parent
DATA = os.environ["PCF_DATA_DIR"]
SEASONS = list(range(2016, 2025))
TARGETS = list(range(2019, 2025))
KS = [10, 25, 50, 100, 200, 400, 800, 1600]


def raw(kind: str, season: int, columns: list[str]) -> pl.DataFrame:
    files = glob.glob(f"{DATA}/raw/nflverse/{kind}/season={season}/*.parquet")
    return pl.concat([pl.read_parquet(f, columns=columns) for f in files], how="diagonal_relaxed")


def backs() -> pl.DataFrame:
    """(pid, season): the season's most common roster position is a back."""
    out = []
    for s in SEASONS:
        r = raw("rosters", s, ["season", "gsis_id", "position", "full_name"])
        out.append(r.drop_nulls(["gsis_id", "position"]))
    r = pl.concat(out, how="diagonal_relaxed")
    g = r.group_by("gsis_id", "season").agg(pos=c("position").mode().sort().first(), name=c("full_name").first())
    return g.filter(c("pos").is_in(["RB", "FB", "HB"])).select(
        pid="gsis_id", season=c("season").cast(pl.Int32), name="name"
    )


def runs(box_held: bool = True) -> pl.DataFrame:
    """One row per back's run, with `res`: EPA less the situation's expected EPA."""
    cols = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "play_type", "epa",
            "two_point_attempt", "qb_scramble", "aborted_play", "down", "ydstogo", "yardline_100",
            "rusher_player_id"]  # fmt: skip
    out = []
    for s in SEASONS:
        p = raw("pbp", s, cols).filter(
            (c("season_type") == "REG")
            & (c("play_type") == "run")
            & c("epa").is_not_null()
            & c("epa").is_not_nan()
            & (c("two_point_attempt").fill_null(0) == 0)
            & (c("aborted_play").fill_null(0) == 0)
            & (c("qb_scramble").fill_null(0) == 0)
        )
        p = p.with_columns(play_id=c("play_id").cast(pl.Float64), season=c("season").cast(pl.Int32))
        if not box_held:  # not recorded before 2016 (the third reading)
            out.append(p.with_columns(box=pl.lit(None, pl.Int32)))
            continue
        box = raw("participation", s, ["nflverse_game_id", "play_id", "defenders_in_box"])
        box = box.select(
            game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64), box=c("defenders_in_box")
        ).unique(["game_id", "play_id"])
        out.append(p.join(box, on=["game_id", "play_id"], how="left"))
    x = pl.concat(out, how="diagonal_relaxed").rename({"rusher_player_id": "pid", "posteam": "team"})
    x = x.join(backs(), on=["pid", "season"])
    x = x.with_columns(
        d=c("down").fill_null(1).cast(pl.Int32),
        tg=c("ydstogo").cut([1, 2, 3, 6, 9, 10]).cast(pl.String),
        yl=c("yardline_100").cut([1, 2, 5, 10, 20, 50, 80]).cast(pl.String),
        bx=pl.when(c("box").is_null() | (c("box") == 0))
        .then(pl.lit("na"))
        .otherwise(c("box").clip(6, 9).cast(pl.Int32).cast(pl.String)),
        short=(c("yardline_100") <= 3) | ((c("down") >= 3) & (c("ydstogo") <= 2)),
    )
    return situation(x) if box_held else situation(x, ("d", "tg", "yl"))


def situation(x: pl.DataFrame, keys=("d", "tg", "yl", "bx")) -> pl.DataFrame:
    """`res` = EPA less least-squares expected EPA from earlier seasons' backs' runs."""
    levels = {k: sorted(x[k].unique().to_list()) for k in keys}

    def design(df):
        parts = [np.ones((df.height, 1))]
        for k in keys:
            v = df[k].to_numpy()
            parts.append(np.column_stack([(v == lv).astype(float) for lv in levels[k]]))
        return np.column_stack(parts)

    def fit(train):
        X, y = design(train), train["epa"].to_numpy()
        pen = np.eye(X.shape[1]) * 5.0
        pen[0, 0] = 0
        return np.linalg.solve(X.T @ X + pen, X.T @ y)

    out = []
    for s in SEASONS:
        cur = x.filter(c("season") == s)
        if s > SEASONS[0]:
            exp = design(cur) @ fit(x.filter(c("season") < s))
            out.append(cur.with_columns(exp=pl.Series(exp)))
        else:
            for t in cur["team"].unique().sort().to_list():
                one = cur.filter(c("team") == t)
                exp = design(one) @ fit(cur.filter(c("team") != t))
                out.append(one.with_columns(exp=pl.Series(exp)))
    return pl.concat(out).with_columns(res=c("epa") - c("exp"))


def stints(x: pl.DataFrame) -> pl.DataFrame:
    """One row per back, team and season: runs and sums."""
    return (
        x.group_by("season", "team", "pid")
        .agg(
            n=pl.len(),
            epa=c("epa").sum(),
            res=c("res").sum(),
            n_long=(~c("short")).sum(),
            res_long=c("res").filter(~c("short")).sum(),
        )
        .sort("season", "team", "pid")
    )


def with_mates(st: pl.DataFrame, res: str = "res", n: str = "n") -> pl.DataFrame:
    """Per stint: his mean residual, his teammates', the gap and the gap's effective runs."""
    t = st.group_by("season", "team").agg(N=c(n).sum(), R=c(res).sum())
    j = st.join(t, on=["season", "team"]).with_columns(m=c("N") - c(n))
    ok = (c("m") > 0) & (c(n) > 0)
    return j.with_columns(
        gap=pl.when(ok).then(c(res) / c(n) - (c("R") - c(res)) / c("m")).otherwise(0.0),
        neff=pl.when(ok).then(1 / (1 / c(n) + 1 / c("m"))).otherwise(0.0),
    )


def teammate_quality(st: pl.DataFrame, lam: float = 200.0, res: str = "res") -> pl.DataFrame:
    """Per stint: the run-weighted quality of his teammates, each estimated from a two-way fit
    (backs pulled toward average, team-season effects free) on seasons up to this one with this
    team-season left out."""
    st = st.sort("season", "team", "pid")
    out = []
    for season in st["season"].unique().sort().to_list():
        past = st.filter(c("season") <= season)
        ids = {p: i for i, p in enumerate(past["pid"].unique().sort().to_list())}
        tsl = list(zip(past["season"].to_list(), past["team"].to_list()))
        tsid = {k: i for i, k in enumerate(sorted(set(tsl)))}
        bi = np.array([ids[p] for p in past["pid"].to_list()])
        ti = np.array([tsid[k] for k in tsl])
        w = past["n"].to_numpy().astype(float)
        y = past[res].to_numpy() / w
        nb, nt = len(ids), len(tsid)
        A = np.zeros((nb + nt, nb + nt))
        rhs = np.zeros(nb + nt)
        np.add.at(A, (bi, bi), w)
        np.add.at(A, (nb + ti, nb + ti), w)
        np.add.at(A, (bi, nb + ti), w)
        np.add.at(A, (nb + ti, bi), w)
        np.add.at(rhs, bi, w * y)
        np.add.at(rhs, nb + ti, w * y)
        A[np.arange(nb), np.arange(nb)] += lam
        for (s, team), j in tsid.items():
            if s != season:
                continue
            rows = np.where(ti == j)[0]
            B, r = A.copy(), rhs.copy()
            for i in rows:
                b, v = bi[i], w[i]
                B[b, b] -= v
                B[nb + j, nb + j] -= v
                B[b, nb + j] -= v
                B[nb + j, b] -= v
                r[b] -= v * y[i]
                r[nb + j] -= v * y[i]
            B[nb + j, nb + j] = 1.0  # empty now
            theta = np.linalg.solve(B, r)[:nb]
            for i in rows:
                others = rows[rows != i]
                q = float((theta[bi[others]] * w[others]).sum() / w[others].sum()) if len(others) else 0.0
                out.append((s, team, past["pid"][int(i)], q))
    return pl.DataFrame(out, schema={"season": pl.Int32, "team": pl.String, "pid": pl.String, "q": pl.Float64}, orient="row")


def seasons_of(st: pl.DataFrame, res: str = "res", n: str = "n") -> pl.DataFrame:
    """One row per back and season: whole (a), gap (b) and, if `q` is there, the adjusted gap."""
    g = with_mates(st, res, n)
    g = g.with_columns(gap2=c("gap") + c("q")) if "q" in g.columns else g.with_columns(gap2=c("gap"))
    avg = st.group_by("season").agg(avg=c("epa").sum() / c("n").sum())
    w = c("n")
    return (
        g.group_by("pid", "season")
        .agg(
            runs=w.sum(),
            e=c("epa").sum() / w.sum(),
            gap=(c("gap") * w).sum() / w.sum(),
            gap2=(c("gap2") * w).sum() / w.sum(),
            neff=c("neff").sum(),
            team=c("team").sort_by("n", descending=True).first(),
        )
        .join(avg, on="season")
        .with_columns(whole=c("e") - c("avg"))
        .sort("season", "pid")
    )


def pairs(sv: pl.DataFrame) -> pl.DataFrame:
    nxt = sv.select("pid", season=c("season") - 1, e1="e", n1="runs", team1="team")
    j = sv.filter(c("runs") >= 20).join(nxt.filter(c("n1") >= 50), on=["pid", "season"])
    return j.with_columns(y=c("e1") - c("avg"), target=c("season") + 1, moved=c("team") != c("team1")).sort(
        "season", "pid"
    )


def _ols(X, y, w):
    sw = np.sqrt(w)
    return np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]


def forecast(p: pl.DataFrame, measures=("b",)) -> dict[str, np.ndarray]:
    """Walk-forward predictions for targets 2019-2024, in p.filter(target in TARGETS)'s order.
    d, a, and for each gap column in `measures` (b: gap, b2: gap2) the gap alone and with whole."""
    target = p["target"].to_numpy()
    y, w = p["y"].to_numpy(), p["n1"].to_numpy().astype(float)
    xs = {"a": (p["whole"].to_numpy(), p["runs"].to_numpy().astype(float))}
    for m in measures:
        xs[m] = (p["gap" if m == "b" else "gap2"].to_numpy(), p["neff"].to_numpy())
    names = ["d", "a"] + [z for m in measures for z in (m, "c" + m[1:])]
    out = {k: np.full(p.height, np.nan) for k in names}
    ks = {k: np.full(p.height, np.nan) for k in xs}
    for T in TARGETS:
        tr, te = target < T, target == T
        out["d"][te] = np.average(y[tr], weights=w[tr])
        pulled = {}
        for key, (x, n) in xs.items():
            best = None
            for k in KS:
                s = x * n / (n + k)
                X = np.column_stack([np.ones(len(s)), s])
                beta = _ols(X[tr], y[tr], w[tr])
                sse = float((w[tr] * (y[tr] - X[tr] @ beta) ** 2).sum())
                if best is None or sse < best[0]:
                    best = (sse, k, s, X[te] @ beta)
            pulled[key] = best[2]
            ks[key][te] = best[1]
            out[key][te] = best[3]
        for m in measures:
            X = np.column_stack([np.ones(p.height), pulled["a"], pulled[m]])
            out["c" + m[1:]][te] = X[te] @ _ols(X[tr], y[tr], w[tr])
    keep = np.isin(target, TARGETS)
    res = {k: v[keep] for k, v in out.items()}
    res.update({f"k_{k}": v[keep] for k, v in ks.items()})
    return res


def removed(y, w, base, other, cluster, rows=None, draws=4000, seed=0):
    """Percent of `base`'s weighted squared error that `other` removes: (point, 5%, 95%),
    resampling whole clusters."""
    if rows is None:
        rows = np.ones(len(y), bool)
    y, w, base, other, cluster = y[rows], w[rows], base[rows], other[rows], cluster[rows]
    ids, inv = np.unique(cluster, return_inverse=True)
    A = np.bincount(inv, weights=w * (y - base) ** 2)
    B = np.bincount(inv, weights=w * (y - other) ** 2)
    pick = np.random.default_rng(seed).integers(0, len(ids), (draws, len(ids)))
    boot = 100 * (1 - B[pick].sum(1) / A[pick].sum(1))
    return 100 * (1 - B.sum() / A.sum()), float(np.quantile(boot, 0.05)), float(np.quantile(boot, 0.95))
