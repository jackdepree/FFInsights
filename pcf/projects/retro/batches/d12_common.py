# ruff: noqa: E501, I001
"""Night batch D12: shared frames and tools (D12_bets.md). Import after seal().

Reuses coaching-choices' data, situation model and card (`pcf.experts.coaching_choices`), the personnel
cleaner, N17's `Out` and D10's walk-forward least squares. Frames are cached under `interim/d12/`
(rebuilt if missing). Run from pcf/ with PYTHONPATH=src; a worktree has no data folder, so point
PCF_DATA_DIR at the main checkout's `pcf/data`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from n17_common import Out  # noqa: E402,F401
from pcf.config import get_config  # noqa: E402
from pcf.data.clean import personnel as PERS  # noqa: E402
from pcf.data.gateway import Gateway, TableSource  # noqa: E402
from pcf.experts.coaching_choices import data as D  # noqa: E402
from pcf.experts.coaching_choices import situation as S  # noqa: E402

c = pl.col
LAST = 2024
DRAWS = 2000
SEED = 20261215
COPIES = 19
EXTRA = ["passer_player_id", "qb_dropback", "offense_formation", "offense_personnel", "is_motion", "is_play_action", "penalty", "penalty_type", "penalty_team", "passing_yards", "pass_attempt", "sack", "sack_yards", "yards_gained", "home_score", "away_score", "result", "game_seconds_remaining"]
INPUTS = {"play": ("pbp", "leverage", "participation", "ftn"), "game": ("schedule",)}


def cache_dir() -> Path:
    d = get_config().zone("interim") / "d12"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- plays
def plays_ext() -> pl.DataFrame:
    """coaching-choices' regular-season plays with a win chance, plus the extra columns, and `stakes`."""
    f = cache_dir() / "plays_ext.parquet"
    if f.exists():
        return pl.read_parquet(f)
    view = Gateway(TableSource(seasons=list(range(D.FIRST, LAST + 1)))).view(D.AT, "retrospective", INPUTS)
    parts = []
    for s in range(D.FIRST, LAST + 1):
        p = view.table("play", seasons=[s])
        cols = [x for x in dict.fromkeys(D.COLUMNS + ["wpa_sd", "number_of_pass_rushers"] + EXTRA) if x in p.columns]
        parts.append(p.filter(c("season_type") == "REG").select(cols))
    p = pl.concat(parts, how="diagonal_relaxed")
    p = (
        p.with_columns(c("down").fill_null(0))
        .with_columns(c(D.SITUATION).cast(pl.Float64), c("play_id").cast(pl.Int64))
        .filter(c("wp").is_not_null() & c("wp").is_not_nan())
        .with_columns(
            team=c("posteam").replace(D.FRANCHISE), dteam=c("defteam").replace(D.FRANCHISE),
            coach_name=pl.when(c("posteam") == c("home_team")).then(c("home_coach")).otherwise(c("away_coach")),
        )
        .sort("season", "game_id", "play_id")
    )  # fmt: skip
    p = D.swing(p)
    p.write_parquet(f)
    return p


def call_frames() -> dict[str, pl.DataFrame]:
    """Pass-or-run calls (downs 1-3) with a walk-forward situation fit `p` for each call type:
    pass, shotgun, p11 (11 personnel), motion, pa (play action, on passes)."""
    f = cache_dir() / "calls.parquet"
    if f.exists():
        allc = pl.read_parquet(f)
        return {k: allc.filter(c("kind") == k).drop("kind") for k in allc["kind"].unique().to_list()}
    p = plays_ext()
    pr, _ = D.calls(p, D.staff())
    pr = pr.with_columns(
        unit=c("team") + "|" + c("hc"),
        shotgun=pl.when(c("offense_formation").is_not_null()).then(c("offense_formation").is_in(["SHOTGUN", "PISTOL"]).cast(pl.Float64)),
        p11=pl.when(PERS.offense_group(c("offense_personnel")).is_not_null()).then((PERS.offense_group(c("offense_personnel")) == "11").cast(pl.Float64)),
        motion=c("is_motion").cast(pl.Float64),
        pa=c("is_play_action").cast(pl.Float64),
    )  # fmt: skip
    specs = {"pass": ("y", 2002, pr, 3), "shotgun": ("shotgun", 2016, pr, 3), "p11": ("p11", 2016, pr, 3), "motion": ("motion", 2022, pr, 1), "pa": ("pa", 2022, pr.filter(c("pass") == 1), 1)}
    outs = []
    for kind, (col, first, src, mp) in specs.items():
        d = src.filter(c(col).is_not_null() & (c("season") >= first)).drop("y").rename({col: "y"}) if col != "y" else src
        w = S.walk(d.select([x for x in d.columns]), min_prior=mp)
        outs.append(w.with_columns(kind=pl.lit(kind)))
    allc = pl.concat(outs, how="diagonal_relaxed")
    allc.write_parquet(f)
    return {k: allc.filter(c("kind") == k).drop("kind") for k in specs}


# ---------------------------------------------------------------- repeat tests
def r_of(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 5 or np.std(a[ok]) == 0 or np.std(b[ok]) == 0:
        return float("nan")
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def r_ci(a: np.ndarray, b: np.ndarray, seed: int = SEED, draws: int = DRAWS) -> tuple[float, float, float]:
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok], b[ok]
    rng = np.random.default_rng(seed)
    i = rng.integers(0, len(a), (draws, len(a)))
    rs = np.array([np.corrcoef(a[k], b[k])[0, 1] for k in i])
    return r_of(a, b), float(np.nanquantile(rs, 0.05)), float(np.nanquantile(rs, 0.95))


def demeaned(t: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    return t.with_columns([(c(m) - c(m).mean().over("season")).alias(m) for m in cols])


def next_pairs(t: pl.DataFrame, m: str, key: str = "unit") -> tuple[np.ndarray, np.ndarray, pl.DataFrame]:
    j = t.join(t.with_columns(season=c("season") - 1), on=[key, "season"], suffix="_n")
    return j[m].to_numpy().astype(float), j[f"{m}_n"].to_numpy().astype(float), j


def profile_table(df: pl.DataFrame, unit: str = "unit", y: np.ndarray | None = None, min_n: int = 200) -> pl.DataFrame:
    t = S.profile(df, unit, y).filter(c("n") >= min_n)
    return t.rename({"unit": unit}) if unit != "unit" else t


def copy_r(df: pl.DataFrame, m: str, seed: int, min_n: int = 200, key: str = "unit", draws_copy: int = COPIES) -> list[float]:
    """Season-to-season r of measure `m` (oe or surprise) in `draws_copy` signal-free copies (each unit-season keeps its own average)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(draws_copy):
        y = S.draw(df, key, rng)
        t = demeaned(profile_table(df, key, y, min_n), [m])
        a, b, _ = next_pairs(t, m, key)
        out.append(r_of(a, b))
    return out


def planted(df: pl.DataFrame, key: str, extra_logit: float, seed: int) -> pl.DataFrame:
    """A copy of `df` whose units each carry a fixed extra pass-rate shift (a coach made more or less aggressive,
    half the units +extra_logit, half -extra_logit, fixed per unit across seasons), calls redrawn."""
    rng = np.random.default_rng(seed)
    units = df[key].unique().to_list()
    sign = {u: (1 if rng.random() < 0.5 else -1) for u in units}
    z = S.logit(df["p"].to_numpy()) + np.array([sign[u] * extra_logit for u in df[key].to_list()])
    y = (rng.random(df.height) < S.expit(z)).astype(float)
    return df.with_columns(y=pl.Series(y))


def f_r(t: tuple[float, float, float]) -> str:
    return f"r {t[0]:+.3f} (90% {t[1]:+.3f} to {t[2]:+.3f})"


# ---------------------------------------------------------------- walk-forward least squares and gains
def _fit(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    A = np.column_stack([np.ones(len(X)), X])
    return np.linalg.lstsq(A, y, rcond=None)[0]


def _pred(b: np.ndarray, X: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(len(X)), X]) @ b


def fit_predict(df: pl.DataFrame, y: str, cols: list[str], train_mask: np.ndarray, test_mask: np.ndarray) -> np.ndarray:
    X = df.select(cols).to_numpy().astype(float).reshape(df.height, -1)
    yy = df[y].to_numpy().astype(float)
    out = np.full(df.height, np.nan)
    out[test_mask] = _pred(_fit(X[train_mask], yy[train_mask]), X[test_mask])
    return out


def walk(df: pl.DataFrame, y: str, cols: list[str], tests: range, min_rows: int = 30) -> np.ndarray:
    """Rows of season t fit on rows of seasons before t."""
    season = df["season"].to_numpy()
    X, yy = df.select(cols).to_numpy().astype(float).reshape(len(df), -1), df[y].to_numpy().astype(float)
    out = np.full(len(df), np.nan)
    for t in tests:
        tr, te = season < t, season == t
        if tr.sum() < min_rows or te.sum() == 0:
            continue
        out[te] = _pred(_fit(X[tr], yy[tr]), X[te])
    return out


def gain_ci(se_base: np.ndarray, se_new: np.ndarray, clusters: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    u, inv = np.unique(clusters, return_inverse=True)
    a, b = np.bincount(inv, se_base), np.bincount(inv, se_new)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    g = 100 * (1 - (w @ b) / (w @ a))
    return float(100 * (1 - b.sum() / a.sum())), float(np.quantile(g, 0.05)), float(np.quantile(g, 0.95))


def f_gain(t: tuple[float, float, float]) -> str:
    return f"{t[0]:+.2f}% (90% {t[1]:+.2f} to {t[2]:+.2f})"


def by_season(se_base: np.ndarray, se_new: np.ndarray, season: np.ndarray) -> dict[int, float]:
    return {int(s): float(100 * (1 - se_new[season == s].sum() / se_base[season == s].sum())) for s in np.unique(season)}


def shuffled(df: pl.DataFrame, cols: list[str], seed: int, by: str = "season") -> pl.DataFrame:
    """These columns moved together to other rows of the same `by` group."""
    rng = np.random.default_rng(seed)
    g = df[by].to_numpy()
    idx = np.arange(len(df))
    new = idx.copy()
    for s in np.unique(g):
        m = idx[g == s]
        new[m] = rng.permutation(m)
    return df.with_columns([pl.Series(k, df[k].to_numpy()[new]) for k in cols])


def logloss(y: np.ndarray, p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


# ---------------------------------------------------------------- scored linear tests with copies and a planted check
def score(out, label: str, df: pl.DataFrame, y: str, base: list[str], new: list[str], tests: range, cluster: str, by: str = "season", copies: bool = True, fit_walk: bool = True, train: range | None = None) -> dict:
    """What `new` adds to `base` out of sample (squared error); 19 copies of `new` moved to other rows within `by`.
    `fit_walk`: rows of season t fit on seasons before t; else a single fit on `train` seasons, scored on `tests`."""
    df = df.sort(cluster, "season")  # a fixed row order, so shuffled copies repeat run to run

    def run(d: pl.DataFrame, cols: list[str]) -> np.ndarray:
        if fit_walk:
            return walk(d, y, cols, tests)
        s = d["season"].to_numpy()
        return fit_predict(d, y, cols, np.isin(s, list(train)), np.isin(s, list(tests)))

    pb, pn = run(df, base), run(df, base + new)
    ok = np.isfinite(pb) & np.isfinite(pn)
    yy = df[y].to_numpy()[ok]
    sb, sn = (yy - pb[ok]) ** 2, (yy - pn[ok]) ** 2
    g = gain_ci(sb, sn, df[cluster].to_numpy()[ok])
    ps = by_season(sb, sn, df["season"].to_numpy()[ok])
    out(f"  {label}: {ok.sum()} rows, gain {f_gain(g)}; held-out r of the new fit {r_of(pn[ok], yy):+.3f}, of the base {r_of(pb[ok], yy):+.3f}")
    out("      by season: " + " ".join(f"{s % 100:02d}:{v:+.1f}" for s, v in ps.items()))
    out.season(label, ps)
    best = None
    if copies:
        gs = []
        for k in range(COPIES):
            sh = shuffled(df, new, SEED + k, by)
            q = run(sh, base + new)
            gs.append(100 * (1 - np.sum((yy - q[ok]) ** 2) / sb.sum()))
        best = float(max(gs))
        out(f"      19 shuffled copies: best {best:+.2f}%; observed beats all: {g[0] > best}")
    clear = g[1] > 0 and (best is None or g[0] > best)
    out(f"      clear (interval above 0, beats the copies): {'YES' if clear else 'no'}")
    return {"gain": g, "clear": clear, "best_copy": best, "by_season": ps, "rows": int(ok.sum()), "r": r_of(pn[ok], yy)}


def plant_check(out, df: pl.DataFrame, y: str, base: list[str], new: list[str], tests: range, cluster: str, by: str = "season", size: float = 0.15, **kw) -> None:
    """W37: the same test with a known fake effect planted (noise plus `size` sds of y per standard deviation of the first new column; expected gain about size squared, 2% at 0.15),
    and with nothing planted (y made noise). The planted run must find it and beat its copies; the noise run must not."""
    rng = np.random.default_rng(SEED)
    d = df.sort(cluster, "season")
    x = d[new[0]].to_numpy().astype(float)
    z = (x - np.nanmean(x)) / np.nanstd(x)
    ysd = float(d[y].std())
    out("  planted-effect check (W37):")
    quiet = out  # same sink
    noise = rng.normal(float(d[y].mean()), ysd, d.height)
    for name, yy in (("planted", noise + size * ysd * np.nan_to_num(z)), ("noise only", noise)):
        dd = d.with_columns(pl.Series(y, yy))

        class _Q:
            def __call__(self, *a):
                quiet("    [" + name + "]", *a)

            def season(self, *a, **k):
                pass

        r = score(_Q(), name, dd, y, base, new, tests, cluster, by, **kw)
        out(f"    -> {name}: gain {r['gain'][0]:+.2f}%, clear {r['clear']}")
