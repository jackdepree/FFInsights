"""RULES.md's ratings, pairs and statistics, shared by the planted check, the tests and the 2025 read."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import reader  # noqa: E402

c = pl.col
OUT = reader.DATA / "interim" / "pass_rush_pair"
VOE_RUN, WAR_RUN = "dbad2fdd4a5d4363808b90ba7ce8955f", "2793e2786d7645f1a76142f18ca3629c"
DEV = list(range(2018, 2024))  # S; outcomes 2019 to 2024
FIRST = 2017
B = 2000


def z(col: str, over=("season", "grp")) -> pl.Expr:
    return (c(col) - c(col).mean().over(over)) / c(col).std().over(over)


def load() -> tuple[pl.DataFrame, pl.DataFrame]:
    return pl.read_parquet(OUT / f"men_{reader.NEW}.parquet"), pl.read_parquet(OUT / f"man_game_{reader.NEW}.parquet")


def ratings() -> pl.DataFrame:
    voe = pl.read_parquet(reader.DATA / f"outputs/voe/{VOE_RUN}/history.parquet", columns=["gsis_id", "season", "job", "value"])
    voe = voe.filter(c("job") == "rush").select("gsis_id", c("season").cast(pl.Int64), voe="value")
    war = pl.read_parquet(reader.DATA / f"outputs/war/{WAR_RUN}/history.parquet", columns=["gsis_id", "season", "side", "plays", "forward_points"])
    war = war.filter((c("side") == "d") & (c("plays") > 0)).select("gsis_id", c("season").cast(pl.Int64), war=c("forward_points") / c("plays"))
    return voe.join(war, on=["gsis_id", "season"])


def shrink_k(games: pl.DataFrame, men: pl.DataFrame, event: str, upto: int) -> float:
    """Shrinkage strength (in pass snaps) from odd against even weeks, seasons up to `upto`."""
    g = games.filter((c("season") <= upto) & c(event).is_not_null()).join(men.select("gsis_id", "season", "grp", total="snaps"), on=["gsis_id", "season"])
    g = g.filter(c("total") >= 150).group_by("gsis_id", "season", "grp", odd=c("week") % 2).agg(e=c(event).sum(), n=c("snaps").sum())
    w = g.filter(c("odd") == 1).join(g.filter(c("odd") == 0), on=["gsis_id", "season", "grp"], suffix="_2").filter((c("n") >= 50) & (c("n_2") >= 50))
    w = w.with_columns(a=c("e") / c("n"), b=c("e_2") / c("n_2"))
    w = w.with_columns(a=c("a") - c("a").mean().over("season", "grp"), b=c("b") - c("b").mean().over("season", "grp"))
    tau2 = float((w["a"] * w["b"]).mean())
    mu = float(g["e"].sum() / g["n"].sum())
    return mu * (1 - mu) / tau2


def rated(men: pl.DataFrame, games: pl.DataFrame, seasons: list[int], rat: pl.DataFrame | None = None) -> pl.DataFrame:
    """One row per rated man-season S: z's of VOE, WAR, half pair and the bar."""
    rat = ratings() if rat is None else rat
    x = men.filter((c("snaps") >= 150) & c("season").is_in(seasons)).join(rat, on=["gsis_id", "season"])
    out = []
    for s in seasons:
        d = x.filter(c("season") == s)
        parts = []
        for event in ("hs", "pfr"):
            if event == "pfr" and s < 2018:
                continue
            k = shrink_k(games, men, event, s)
            mu = c(event).sum().over("grp") / c("snaps").sum().over("grp")
            d = d.with_columns(((c(event) + k * mu) / (c("snaps") + k)).alias(f"sh_{event}"))
            parts.append(z(f"sh_{event}"))
        d = d.with_columns(bar=pl.sum_horizontal(parts) / len(parts), zv=z("voe"), zw=z("war"))
        d = d.with_columns(bar=z("bar"), half=(c("zv") + c("zw")) / 2)
        out.append(d.select("gsis_id", "season", "grp", "name", "team", "snaps", "voe", "war", "zv", "zw", "half", "bar"))
    return pl.concat(out)


def pairs(men: pl.DataFrame, r: pl.DataFrame) -> pl.DataFrame:
    """Rated men with 150+ pass snaps in S+1: outcome z's within the scored men, and `mover`."""
    nxt = men.filter(c("snaps") >= 150).select(
        "gsis_id", season=c("season") - 1, team1="team", snaps1="snaps", hs1=c("hs") / c("snaps"), pfr1=c("pfr") / c("snaps")
    )  # fmt: skip
    x = r.join(nxt, on=["gsis_id", "season"])
    x = x.with_columns(y_hs=z("hs1"), y_pfr=z("pfr1"), mover=(c("team") != c("team1")))
    return x.with_columns(y=pl.mean_horizontal("y_hs", "y_pfr")).sort("season", "gsis_id")


def fit(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(np.column_stack([np.ones(len(y)), x]), y, rcond=None)[0][1:]


def predictions(p: pl.DataFrame, folds: list[int], y: np.ndarray | None = None) -> tuple[pl.DataFrame, list[dict]]:
    """Rows of the fold seasons with `pair` (weighted on past seasons), `bar_fit` and `top`.
    `y`: another outcome for p's rows (the planted check)."""
    y = p["y"].to_numpy() if y is None else y
    season = p["season"].to_numpy()
    v, w, bar = (p[k].to_numpy() for k in ("zv", "zw", "bar"))
    out, weights = [], []
    for s in folds:
        past, now = season < s, season == s
        b = fit(np.column_stack([v[past], w[past]]), y[past])
        t = fit(np.column_stack([bar[past], v[past], w[past]]), y[past])
        weights.append({"S": s, "w_voe": float(b[0]), "w_war": float(b[1]), "top_bar": float(t[0]), "top_voe": float(t[1]), "top_war": float(t[2]), "train": int(past.sum())})
        out.append(
            p.filter(c("season") == s).with_columns(
                pair=pl.Series(v[now] * b[0] + w[now] * b[1]), top=pl.Series(bar[now] * t[0] + v[now] * t[1] + w[now] * t[2])
            )  # fmt: skip
        )
    return pl.concat(out), weights


def draws(player: np.ndarray, reps: int = B, seed: int = 7) -> np.ndarray:
    """reps x rows: how often each row's player is drawn (resample by player)."""
    _, ix = np.unique(player, return_inverse=True)
    n = ix.max() + 1
    counts = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=reps)
    return counts[:, ix].astype(float)


def corr(W: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Weighted correlation for each row of W."""
    s = W.sum(1)
    mx, my = W @ x / s, W @ y / s
    cov = W @ (x * y) / s - mx * my
    return cov / np.sqrt((W @ (x * x) / s - mx**2) * (W @ (y * y) / s - my**2))


def score(W: np.ndarray, x: np.ndarray, ys: list[np.ndarray]) -> np.ndarray:
    return np.mean([corr(W, x, y) for y in ys], axis=0)


def iv(point: float, boot: np.ndarray) -> str:
    lo, hi = np.quantile(boot, [0.05, 0.95])
    return f"{point:+.3f} ({lo:+.3f} to {hi:+.3f})"
