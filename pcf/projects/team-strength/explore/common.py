# ruff: noqa: E501
"""team-strength exploration: shared loaders and scoring (2026-12-02). Discovery only; regular seasons; the 2025
vault untouched. Every expert input is read from its pinned walk-forward history (registry `history_runs`), as of
before kickoff (rule e).
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.linear_model import Ridge, RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
CFG = get_config()
SEED = CFG.seed
OUTS = CFG.zone("outputs")
src = Gateway().source
B = 2000

RUNS = {
    "elo": "elo/margin/21082e26cec94ea1920081554197d201",
    "eff": "team-efficiency/off_next3_change/0d6fc9fb783b4198aafb17dc3f730bf1",
    "qbv": "qb-talent/value/cfa68589a8f64f238f565524d81c34f5",
    "line": "line-play/in_season/bfc3af4e70a144eeb4364f4c3dcb7414",
    "dline": "dline-play/in_season/e460feda30aa498c99791d5161e335b4",
}


def lazy(x):
    return x.collect() if isinstance(x, pl.LazyFrame) else x


def hist(name: str) -> pl.DataFrame:
    return pl.read_parquet(OUTS / RUNS[name] / "history.parquet")


def games(first: int = 2016, last: int = 2024) -> pl.DataFrame:
    sch = lazy(src.part("game", "schedule")).filter((c("game_type") == "REG") & c("season").is_between(first, last))
    res = lazy(src.part("game", "result")).select("game_id", "home_score", "away_score")
    pre = lazy(src.part("game", "pregame")).select("game_id", "spread_line", "total_line", "home_qb_id", "away_qb_id", "home_coach", "away_coach")
    g = sch.select("game_id", "season", "week", "home_team", "away_team", "location", "home_rest", "away_rest").join(res, on="game_id").join(pre, on="game_id", how="left")
    return g.with_columns(margin=(c("home_score") - c("away_score")).cast(pl.Float64), sw=c("season") * 100 + c("week")).sort("game_id")


def top_down_features(g: pl.DataFrame) -> tuple[pl.DataFrame, list[str]]:
    elo = hist("elo").filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
    eff = hist("eff").select("game_id", "team", "off_pass", "off_run", "def_pass", "def_run").unique(["game_id", "team"])
    h = eff.rename({k: f"h_{k}" for k in ["off_pass", "off_run", "def_pass", "def_run"]}).rename({"team": "home_team"})
    a = eff.rename({k: f"a_{k}" for k in ["off_pass", "off_run", "def_pass", "def_run"]}).rename({"team": "away_team"})
    out = g.join(elo, on="game_id").join(h, on=["game_id", "home_team"]).join(a, on=["game_id", "away_team"]).sort("game_id")
    feats = ["elo"] + [f"{s}_{k}" for s in "ha" for k in ["off_pass", "off_run", "def_pass", "def_run"]]
    return out, feats


def bottom_up_features(g: pl.DataFrame) -> tuple[pl.DataFrame, list[str]]:
    q = hist("qbv").filter(c("quantity") == "value_points_game").select("game_id", "team", qb=c("mean"), backup=c("backup").cast(pl.Float64)).unique(["game_id", "team"])
    ln = hist("line").pivot(on="quantity", index=["game_id", "team"], values="mean", aggregate_function="first").select("game_id", "team", lp=c("line_pass_next_game"), lr=c("line_run_next_game"))
    dl = hist("dline").pivot(on="quantity", index=["game_id", "team", "defteam"], values="mean", aggregate_function="first")
    off = dl.select("game_id", "team", mp=c("matchup_pressure_next_game"))  # the offense's side of the matchup
    fr = dl.select("game_id", team=c("defteam"), fp=c("front_pass_next_game"), fru=c("front_run_next_game"))  # the defense's front
    per = q.join(ln, on=["game_id", "team"], how="inner").join(off, on=["game_id", "team"], how="inner").join(fr, on=["game_id", "team"], how="inner")
    cols = ["qb", "backup", "lp", "lr", "mp", "fp", "fru"]
    h = per.rename({k: f"h_{k}" for k in cols}).rename({"team": "home_team"})
    a = per.rename({k: f"a_{k}" for k in cols}).rename({"team": "away_team"})
    out = g.join(h, on=["game_id", "home_team"]).join(a, on=["game_id", "away_team"]).sort("game_id")
    feats = [f"{s}_{k}" for s in "ha" for k in cols]
    return out, feats


def loso(df: pl.DataFrame, feats: list[str], y: str = "margin", alpha: float = 1.0, model=None) -> np.ndarray:
    """Leave-one-season-out predictions (discovery)."""
    X = df.select(feats).to_numpy().astype(float)
    Y = df[y].to_numpy().astype(float)
    s = df["season"].to_numpy()
    p = np.full(len(Y), np.nan)
    for season in np.unique(s):
        tr, te = s != season, s == season
        m = model() if model else make_pipeline(StandardScaler(), Ridge(alpha=alpha))
        m.fit(X[tr], Y[tr])
        p[te] = m.predict(X[te])
    return p


def gain(base_se: np.ndarray, new_se: np.ndarray, clusters: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    """Percent of the base's squared error removed, with a 90% interval from resampled clusters."""
    u, inv = np.unique(clusters, return_inverse=True)
    sb = np.bincount(inv, base_se)
    sn = np.bincount(inv, new_se)
    rng = np.random.default_rng(seed)
    w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=B)
    g = 1 - (w @ sn) / (w @ sb)
    return 100 * (1 - sn.sum() / sb.sum()), 100 * np.quantile(g, 0.05), 100 * np.quantile(g, 0.95)


def fmt(t: tuple[float, float, float]) -> str:
    return f"{t[0]:+.2f}% (90% {t[1]:+.2f} to {t[2]:+.2f})"


def beside_market(df: pl.DataFrame, col: str, copies: int = 19, seed: int = SEED) -> tuple[tuple[float, float, float], list[float]]:
    """The market plus `col` against the market alone (LOSO OLS), and the same for copies of `col` shuffled within season-week."""
    base = loso(df, ["spread_line"], alpha=1e-6)
    y = df["margin"].to_numpy()
    se0 = (y - base) ** 2
    real = gain(se0, (y - loso(df, ["spread_line", col], alpha=1e-6)) ** 2, df["sw"].to_numpy())
    rng = np.random.default_rng(seed)
    out = []
    sw = df["sw"].to_numpy()
    v = df[col].to_numpy().copy()
    for _ in range(copies):
        sh = v.copy()
        for k in np.unique(sw):
            i = np.where(sw == k)[0]
            sh[i] = v[rng.permutation(i)]
        d2 = df.with_columns(pl.Series("_copy", sh))
        se = (y - loso(d2, ["spread_line", "_copy"], alpha=1e-6)) ** 2
        out.append(100 * (1 - se.sum() / se0.sum()))
    return real, out


# ---------------------------------------------------------------- the reopened round (2026-12-07): walk-forward
TESTS = list(range(2019, 2025))
ALPHAS = np.logspace(-2, 4, 25)


def wf(df: pl.DataFrame, feats: list[str], y: str = "margin", first_train: int = 2016, tests=TESTS) -> np.ndarray:
    """Walk-forward predictions: each test season fit on the seasons before it (from first_train)."""
    X = df.select(feats).to_numpy().astype(float)
    Y = df[y].to_numpy().astype(float)
    s = df["season"].to_numpy()
    p = np.full(len(Y), np.nan)
    for season in tests:
        tr, te = (s < season) & (s >= first_train), s == season
        if te.sum() == 0:
            continue
        m = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS))
        m.fit(X[tr], Y[tr])
        p[te] = m.predict(X[te])
    return p
