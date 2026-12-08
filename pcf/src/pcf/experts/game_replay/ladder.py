"""game-replay's ladder (decision 0069, calls 17-30): the replays, their walk-forward calibration, and the scores.

Rungs (the tie goes to the simpler, named first):
0. **simple**: a normal cone. The margin centred on Elo's forecast (2016 on; before 2016, where Elo's
   history doesn't exist, a walk-forward line on the two teams' last-8 margins), the total on a
   walk-forward line on both teams' last-8 points scored and allowed. Its width is the residual sd on
   earlier seasons.
1. **plain**: the pre-game replay with no situation buckets.
2. **situation**: the replay with the exploration's buckets.
3. **recentred**: the better of 1 and 2's shape (its draws less their mean), on rung 0's centre.
4. **coach**: rung 2 (or 1) with each head coach's own fourth-down go habit; `coach_bins` measures
   the habit within distance bands first (I400).

**The calibration, walk-forward** (every season from earlier seasons only, from 2007): a replay's
cone is moved by the mean miss of its centre (the shift: the replay leaves out return and defensive
scores and has no home field) and scaled about its centre by the factor with the lowest range score
on earlier seasons. Scored seasons are 2009-2024 (2007-2008 are the first fits): the test seasons
2016-2024, the earlier-seasons check 2009-2015.
"""

# ruff: noqa: E501
from __future__ import annotations

import zlib

import numpy as np
import polars as pl

from pcf.experts.game_replay import data as D
from pcf.experts.game_replay import engine as E

c = pl.col
RUNS = 1000
FIRST_SIM = 2007
FIRST_SCORED = 2009
TEST = tuple(range(2016, 2025))
EARLIER = tuple(range(2009, 2016))
Z80 = 1.2815515655446004
LEVELS = (0.1, 0.5, 0.9)
GRID = np.round(np.arange(0.40, 2.001, 0.02), 2)
K_COACH = 50.0  # a coach's go habit is pulled toward the league by 50 decisions (call 24)
COPIES = 19
SEED = 20261201
ELO = {"margin": "elo/margin", "total": "elo/total"}
QTY = {"margin": "home_margin", "total": "total_points"}


def games() -> pl.DataFrame:
    g = D.load("games").filter(c("season") >= FIRST_SIM, c("home_score").is_not_null())
    return g.with_columns(
        margin=(c("home_score") - c("away_score")).cast(pl.Float64),
        total=(c("home_score") + c("away_score")).cast(pl.Float64),
    )


# ---------------------------------------------------------------- the replays
def _pools(kind: str):
    bf, nb = E.BUCKETS[kind]
    return E.Pools(D.load("snaps"), D.load("drives"), D.load("games"), bf, nb), bf, nb


def coach_shift(bins: bool) -> pl.DataFrame:
    """Each team-game's head coach's go habit before kickoff: his neutral fourth downs' go rate over the
    league's neutral rate for the cell (earlier seasons), pulled by K_COACH decisions; (bins) per distance band,
    each band pulled by K_COACH/4, or (pooled) one number for every band. Keys game_id, team; g0..g3."""
    f4 = D.load("fourths").filter(c("neutral"))
    g = D.load("games").select("game_id", "kickoff")
    f4 = f4.join(g, on="game_id")
    sn = D.load("snaps")
    out = []
    for s in range(FIRST_SIM, D.LAST + 1):
        lg = E.fit_league(
            sn, f4.drop("kickoff"), s
        )  # the league's neutral go shares (H162's situations)
        f = f4.filter(c("season") <= s)
        tb = E.tband(f["togo"].to_numpy())
        f = f.with_columns(
            tb=pl.Series(tb),
            p=pl.Series(lg.policy[tb, E.fbin(f["y0"].to_numpy().astype(np.int64)), 0]),
        )
        f = f.with_columns(e=(c("act") == 0).cast(pl.Float64) - c("p"))
        pg = f.group_by("coach", "game_id", "kickoff", "tb").agg(e=c("e").sum(), n=pl.len())
        rows = D.load("games").filter(c("season") == s)
        tg = pl.concat([rows.select("game_id", "kickoff", team=c("home_team"), coach=c("home_coach")),
                        rows.select("game_id", "kickoff", team=c("away_team"), coach=c("away_coach"))])  # fmt: skip
        j = tg.join(pg.rename({"game_id": "gid", "kickoff": "k2"}), on="coach", how="left").filter(
            c("k2") < c("kickoff")
        )
        agg = j.group_by("game_id", "team", "tb").agg(e=c("e").sum(), n=c("n").sum())
        if bins:
            w = agg.with_columns(v=c("e") / (c("n") + K_COACH / 4)).pivot(
                on="tb", index=["game_id", "team"], values="v"
            )
            w = tg.select("game_id", "team").join(w, on=["game_id", "team"], how="left")
            w = w.select(
                "game_id",
                "team",
                *[
                    pl.col(str(b)).fill_null(0.0).alias(f"g{b}")
                    if str(b) in w.columns
                    else pl.lit(0.0).alias(f"g{b}")
                    for b in range(4)
                ],
            )
        else:
            a = agg.group_by("game_id", "team").agg(v=c("e").sum() / (c("n").sum() + K_COACH))
            w = (
                tg.select("game_id", "team")
                .join(a, on=["game_id", "team"], how="left")
                .with_columns(c("v").fill_null(0.0))
            )
            w = w.select("game_id", "team", *[c("v").alias(f"g{b}") for b in range(4)])
        out.append(w)
    return pl.concat(out)


def permuted_keys(keys: pl.DataFrame, gm: pl.DataFrame, rng: np.random.Generator) -> pl.DataFrame:
    """A shuffled copy: within each week, every team's pools (offense, defense and drives, at its own
    game) are given to another team playing that week, so the cone keeps its form but loses the teams."""
    wk = dict(zip(gm["game_id"].to_list(), gm["week"].to_list(), strict=True))
    own = {(wk[g], t): (i, q) for g, t, i, q in keys.select("game_id", "o", "oi", "oq").iter_rows()}
    to = {}
    for w in sorted({w for w, _ in own}):
        ts = sorted(t for ww, t in own if ww == w)
        for t, u in zip(ts, [ts[j] for j in rng.permutation(len(ts))], strict=True):
            to[(w, t)] = own[(w, u)]
    o = [to[(wk[g], t)] for g, t in keys.select("game_id", "o").iter_rows()]
    d = [to[(wk[g], t)] for g, t in keys.select("game_id", "d").iter_rows()]
    return keys.with_columns(oi=pl.Series([x[0] for x in o]), oq=pl.Series([x[1] for x in o]),
                             di=pl.Series([x[0] for x in d]), dq=pl.Series([x[1] for x in d]))  # fmt: skip


def simulate(
    rung: str, runs: int = RUNS, copy: int | None = None, seasons=None
) -> tuple[pl.DataFrame, np.ndarray]:
    """Draws of (home points, away points) for every game: keys (game_id, season, week) and an array
    (games, 2, runs). `rung`: plain, situation, coach, coach_bins (the last two on the situation buckets,
    or on `base` given as coach:plain)."""
    base = "plain" if rung in ("plain", "coach:plain", "coach_bins:plain") else "situation"
    pools, bf, nb = _pools(base)
    gm = games()
    if seasons is not None:
        gm = gm.filter(c("season").is_in(list(seasons)))
    shift = None
    if rung.startswith("coach"):
        shift = coach_shift(bins=rung.startswith("coach_bins"))
    sn, f4 = D.load("snaps"), D.load("fourths")
    keys_all, draws = [], []
    rng = np.random.default_rng(
        SEED + (0 if copy is None else 1000 * (copy + 1)) + zlib.crc32(rung.encode()) % 997
    )
    for s in sorted(gm["season"].unique().to_list()):
        gs = gm.filter(c("season") == s).sort("kickoff", "game_id")
        lg = E.fit_league(sn, f4, s, bf, nb)
        k = pools.side_keys(gs)
        if copy is not None:
            k = permuted_keys(k, gs, rng)
        k = k.join(gs.select("game_id", "kickoff"), on="game_id").sort(
            "kickoff", "game_id", c("home").neg()
        )
        gsh = None
        if shift is not None:
            gsh = (
                k.select("game_id", team=c("o"))
                .join(shift, on=["game_id", "team"], how="left")
                .select([c(f"g{b}").fill_null(0.0) for b in range(4)])
                .to_numpy()
            )
        pts = E.replay(
            pools,
            lg,
            k["oi"].to_numpy(),
            k["oq"].to_numpy(),
            k["di"].to_numpy(),
            k["dq"].to_numpy(),
            runs,
            rng,
            bf,
            gsh,
        )
        n = gs.height
        draws.append(pts.reshape(n, 2, runs))
        assert k.height == 2 * n and (k.filter(c("home") == 1)["game_id"] == gs["game_id"]).all()
        keys_all.append(gs.select("game_id", "season", "week", "kickoff"))
    return pl.concat(keys_all), np.concatenate(draws)


def save_draws(name: str, keys: pl.DataFrame, draws: np.ndarray) -> None:
    d = D.cache_dir() / "draws"
    d.mkdir(exist_ok=True)
    np.save(d / f"{name}.npy", draws.astype(np.float32))
    keys.write_parquet(d / f"{name}_keys.parquet")


def load_draws(name: str) -> tuple[pl.DataFrame, np.ndarray]:
    d = D.cache_dir() / "draws"
    return pl.read_parquet(d / f"{name}_keys.parquet"), np.load(d / f"{name}.npy")


# ---------------------------------------------------------------- the frame: targets, rung 0, Elo, the market
def _last8(tg: pl.DataFrame, col: str, pull: float = 0.0) -> pl.Expr:
    prev = c(col).shift(1).over("team", order_by="kickoff")
    s = prev.rolling_sum(E.WINDOW, min_samples=1).over("team", order_by="kickoff")
    n = (
        prev.is_not_null()
        .cast(pl.Float64)
        .rolling_sum(E.WINDOW, min_samples=1)
        .over("team", order_by="kickoff")
    )
    return (s / (n + pull)).alias(f"{col}8")


def frame(
    games_: pl.DataFrame | None = None,
    due: pl.Series | None = None,
    elo: dict[str, pl.DataFrame] | None = None,
) -> pl.DataFrame:
    """One row a game (2007 on): targets, the last-8 inputs, rung 0's walked centres and widths, Elo's and
    the market's quantiles. A live run passes the games table at its moment, the games `due` (kept
    with no result) and Elo's rows (`elo`: "margin", "total") in place of its saved history."""
    ahead = pl.lit(False) if due is None else c("game_id").is_in(due.implode())
    g = (
        (D.load("games") if games_ is None else games_)
        .filter(c("home_score").is_not_null() | ahead)
        .with_columns(
            margin=(c("home_score") - c("away_score")).cast(pl.Float64),
            total=(c("home_score") + c("away_score")).cast(pl.Float64),
        )
    )
    tg = pl.concat([g.select("game_id", "kickoff", team=c("home_team"), pf=c("home_score").cast(pl.Float64), pa=c("away_score").cast(pl.Float64)),
                    g.select("game_id", "kickoff", team=c("away_team"), pf=c("away_score").cast(pl.Float64), pa=c("home_score").cast(pl.Float64))])  # fmt: skip
    tg = tg.with_columns(mg=c("pf") - c("pa"), tt=c("pf") + c("pa")).sort("team", "kickoff")
    tg = tg.with_columns(_last8(tg, "mg", 4.0), _last8(tg, "tt"))
    h = tg.select("game_id", h_mg8=c("mg8"), h_tt8=c("tt8"), team="team")
    f = g.join(h, left_on=["game_id", "home_team"], right_on=["game_id", "team"]).join(
        tg.select("game_id", "team", a_mg8=c("mg8"), a_tt8=c("tt8")), left_on=["game_id", "away_team"], right_on=["game_id", "team"])  # fmt: skip
    f = (
        f.filter(c("season") >= FIRST_SIM)
        .with_columns(x_m=c("h_mg8") - c("a_mg8"), x_t=(c("h_tt8") + c("a_tt8")) / 2)
        .sort("kickoff", "game_id")
    )
    for q, col in ELO.items():
        from pcf.data.gateway import stored_outputs

        e = (
            (stored_outputs(col, 1) if elo is None else elo[q])
            .filter(c("quantity") == QTY[q])
            .select(
                "game_id",
                *[c(x).alias(f"elo_{q}_{x}") for x in ("mean", "q10", "q50", "q90", "as_of")],
            )
        )
        f = f.join(e, on="game_id", how="left")
    # rung 0's centres: walk-forward lines (fit on earlier seasons from 2007)
    s = f["season"].to_numpy()
    for q, x in (("margin", "x_m"), ("total", "x_t")):
        X = np.column_stack([np.ones(f.height), f[x].fill_null(0.0).to_numpy()])
        y = f[q].to_numpy()
        p = np.full(f.height, np.nan)
        for t in np.unique(s):
            tr = s < t
            if tr.sum() < 100:
                continue
            b, *_ = np.linalg.lstsq(X[tr], y[tr], rcond=None)
            p[s == t] = X[s == t] @ b
        f = f.with_columns(pl.Series(f"line_{q}", p))
    f = f.with_columns(
        c0_margin=pl.when(c("elo_margin_mean").is_not_null()).then(c("elo_margin_mean")).otherwise(c("line_margin")),
        c0_total=c("line_total"),
        mk_margin=c("spread_line").cast(pl.Float64), mk_total=c("total_line").cast(pl.Float64))  # fmt: skip
    return f


def walk_sd(f: pl.DataFrame, y: str, centre: str) -> np.ndarray:
    """The residual sd on earlier seasons (a normal cone's width), per row."""
    s, r = f["season"].to_numpy(), (f[y] - f[centre]).to_numpy()
    out = np.full(f.height, np.nan)
    for t in np.unique(s):
        tr = (s < t) & np.isfinite(r)
        if tr.sum() >= 100:
            out[s == t] = np.sqrt(np.mean(r[tr] ** 2))
    return out


def normal_cone(f: pl.DataFrame, y: str, centre: str) -> np.ndarray:
    sd = walk_sd(f, y, centre)
    m = f[centre].to_numpy()
    return np.column_stack([m - Z80 * sd, m, m + Z80 * sd])


# ---------------------------------------------------------------- calibration and scores
def pinball(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    """The range score per row: mean pinball loss over q10, q50, q90 (points)."""
    lv = np.array(LEVELS)
    d = y[:, None] - q
    return np.mean(np.maximum(lv * d, (lv - 1) * d), axis=1)


def summaries(draws: np.ndarray) -> dict[str, np.ndarray]:
    """Per game, for margin and total: the draws' mean and their q10, q50, q90 less the mean."""
    m = draws[:, 0] - draws[:, 1]
    t = draws[:, 0] + draws[:, 1]
    out = {}
    for q, v in (("margin", m), ("total", t)):
        mu = v.mean(1)
        out[q] = (mu, np.percentile(v, [10, 50, 90], axis=1).T - mu[:, None])
    return out


def calibrate(
    season: np.ndarray, y: np.ndarray, centre: np.ndarray, dev: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Walk-forward: per season, the shift (mean miss of the centre) and the width factor (lowest range
    score) from earlier seasons. Returns the quantiles (n, 3), the shifts and the factors per row."""
    q = np.full((len(y), 3), np.nan)
    sh = np.full(len(y), np.nan)
    kk = np.full(len(y), np.nan)
    ok = np.isfinite(centre) & np.isfinite(y)
    for t in np.unique(season):
        tr = (season < t) & ok
        if tr.sum() < 100:
            continue
        a = float(np.mean(y[tr] - centre[tr]))
        best = min(GRID, key=lambda k: pinball(y[tr], centre[tr, None] + a + k * dev[tr]).mean())
        m = season == t
        q[m] = centre[m, None] + a + best * dev[m]
        sh[m], kk[m] = a, best
    return q, sh, kk


def pit(
    y: np.ndarray,
    centre: np.ndarray,
    shift: np.ndarray,
    k: np.ndarray,
    raw: np.ndarray,
    mu: np.ndarray,
    rng,
) -> np.ndarray:
    """The randomized PIT of y under the calibrated draws (centre + shift + k (raw - mu))."""
    cal = centre[:, None] + shift[:, None] + k[:, None] * (raw - mu[:, None])
    lt = (cal < y[:, None]).mean(1)
    eq = (cal == y[:, None]).mean(1)
    return lt + rng.random(len(y)) * eq


def gain(
    a: np.ndarray, b: np.ndarray, blocks: np.ndarray, n: int = 2000, seed: int = SEED
) -> tuple[float, float, float]:
    """Gain of a over b in % of b's mean loss (positive: a is better), with a 90% interval from resampled blocks."""
    ok = np.isfinite(a) & np.isfinite(b)
    a, b, blocks = a[ok], b[ok], blocks[ok]
    u, inv = np.unique(blocks, return_inverse=True)
    sa, sb = np.bincount(inv, a), np.bincount(inv, b)
    g = np.random.default_rng(seed)
    bs = np.array(
        [1 - sa[i].sum() / sb[i].sum() for i in (g.integers(0, len(u), len(u)) for _ in range(n))]
    )
    lo, hi = np.percentile(bs, [5, 95])
    return 100 * (1 - a.sum() / b.sum()), 100 * lo, 100 * hi


def verdict(g: tuple[float, float, float]) -> str:
    return "beats" if g[1] > 0 else ("loses" if g[2] < 0 else "ties")
