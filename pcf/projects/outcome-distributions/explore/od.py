"""Shared pieces of the outcome-distributions exploration. Run each script from `pcf/` with
`uv run python projects/outcome-distributions/explore/NN_name.py`.

The walk-forward point forecasts, position-and-tier ranges and intervals are fantasy-projections'
(`engine.py`, `common.py`). New here: quantile lines fit walk-forward on the past misses, so one
column at a time can be tested on the floor and the ceiling (`qr_walk`, `column_test`).
"""

from __future__ import annotations

import importlib
import os
import sys
from collections.abc import Sequence
from pathlib import Path

HERE = Path(__file__).resolve().parent
PCF = HERE.parents[2]
os.environ.setdefault("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")
CACHE = PCF / "data" / "interim" / "od_explore"
os.environ.setdefault("FP_CACHE", str(CACHE / "fp"))
sys.path.insert(0, str(PCF / "projects" / "fantasy-projections" / "explore"))
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8")

import numpy as np
import polars as pl

from common import HALF_LIFE, KEYS, POSITIONS, TEST, compare, fmt, load, pinball_np, season_gains, with_loss  # noqa: F401
from engine import on_rows, ranges, tiers  # noqa: F401

c = pl.col
LEVELS = (0.1, 0.5, 0.9)
CHOOSE = [2022, 2023]  # pieces are picked here; 2024 is reported apart
COPIES = 19
FIRST_WEEK = 202201


def table(name: str, seasons=range(2016, 2025)) -> pl.DataFrame:
    return importlib.import_module("02_frame").table(name, seasons)


def frame() -> pl.DataFrame:
    """The player-game frame (rostered QB, RB, WR, TE, 2019-2024) with `mean` = R1 (team points
    from Elo, as reported) and `mean_open` (the opener total where it exists, 2023 on)."""
    f = load("model_frame").with_columns(y=c("y").cast(pl.Float64))
    return f.with_columns(mean=c("r1"), mean_open=pl.coalesce(
        pl.when(c("imp_open").is_not_null()).then(c("r1_open")), c("r1")))


def spread_open() -> pl.DataFrame:
    """The team's expected margin before kickoff: minus the opening spread where it exists (2023
    on), else Elo's margin."""
    f = load("model_frame").select("game_id", "team", "elo_margin").unique(["game_id", "team"])
    o = table("team_game/openers", [2023, 2024]).select("game_id", "team", "open_spread", "open_total")
    return f.join(o, on=["game_id", "team"], how="left").with_columns(
        exp_margin=pl.coalesce(-c("open_spread"), c("elo_margin")))


# ------------------------------------------------------------------ quantile lines
def fit_q(x: np.ndarray, y: np.ndarray, w: np.ndarray, tau: float,
          start: np.ndarray | None = None, iters: int = 60, eps: float = 1e-3) -> np.ndarray:
    """A weighted linear quantile fit by majorize-minimize (Hunter and Lange, 2000)."""
    ridge = np.eye(x.shape[1]) * 1e-6 * w.sum()
    beta = start
    if beta is None:
        beta = np.linalg.solve(x.T @ (x * w[:, None]) + ridge, x.T @ (w * y))
    tilt = (2 * tau - 1) * (x.T @ w)
    for _ in range(iters):
        a = w / (eps + np.abs(y - x @ beta))
        new = np.linalg.solve(x.T @ (x * a[:, None]) + ridge, x.T @ (a * y) + tilt)
        done = np.abs(new - beta).max() < 2e-3
        beta = new
        if done:
            break
    return beta


def base_design(mean: np.ndarray, tier: np.ndarray) -> np.ndarray:
    m = np.clip(mean, 0, None)
    return np.column_stack([np.ones(len(m)), tier == 2, tier == 3, tier == 4, m / 10,
                            np.sqrt(m)]).astype(float)


def qr_walk(f: pl.DataFrame, cols: Sequence[str] = (), levels: Sequence[float] = LEVELS,
            seasons: Sequence[int] = TEST, target: str = "y", mean: str = "mean",
            keep: pl.Expr | None = None, base: pl.DataFrame | None = None) -> pl.DataFrame:
    """q10, q50, q90 for `seasons`, each week from lines fit on earlier weeks' misses by position:
    miss ~ tier + projection + sqrt(projection) + `cols`. Levels not in `levels` are copied from
    `base` (a scored frame on the same rows). `keep` limits the rows fit and scored."""
    d = f.select(*KEYS, "position", "season", "week_id", y=c(target), mean=c(mean),
                 *[c(x) for x in cols], **({"_k": keep} if keep is not None else {}))
    d = d.filter(c("mean").is_not_null() & (c("week_id") >= 201901))
    d = tiers(d)
    if keep is not None:
        d = d.filter(c("_k"))
    d = d.sort("week_id", *KEYS)
    out = []
    for pos in POSITIONS:
        g = d.filter(c("position") == pos)
        if g.height == 0:
            continue
        x = base_design(g["mean"].to_numpy(), g["tier"].to_numpy())
        if cols:
            extra = g.select(c(n).cast(pl.Float64).fill_null(0).fill_nan(0) for n in cols).to_numpy()
            x = np.column_stack([x, extra])
        y = g["y"].to_numpy().astype(float)
        m = g["mean"].to_numpy().astype(float)
        week, season = g["week_id"].to_numpy(), g["season"].to_numpy()
        usable = ~np.isnan(y)
        q = {lv: np.full(g.height, np.nan) for lv in levels}
        warm: dict[float, np.ndarray] = {}
        for step in np.unique(week[np.isin(season, seasons)]):
            tr = usable & (week < step)
            if tr.sum() < 200:
                continue
            te = week == step
            w = 0.5 ** ((step // 100 - season[tr]) / HALF_LIFE)
            for lv in levels:
                warm[lv] = fit_q(x[tr], y[tr] - m[tr], w, lv, warm.get(lv))
                q[lv][te] = m[te] + x[te] @ warm[lv]
        out.append(g.select(*KEYS, "position", "season", "week_id", "y", "mean").with_columns(
            pl.Series(f"q{int(lv * 100)}", q[lv]) for lv in levels))
    out = pl.concat(out).filter(c(f"q{int(levels[0] * 100)}").is_not_nan() & c("y").is_not_null()
                                & c("y").is_not_nan() & c("season").is_in(seasons))
    missing = [n for n, lv in zip(("q10", "q50", "q90"), LEVELS, strict=True) if lv not in levels]
    if missing:
        out = out.join(base.select(*KEYS, *missing), on=KEYS, how="inner")
    out = out.with_columns(q10=pl.min_horizontal("q10", "q50"), q90=pl.max_horizontal("q50", "q90"))
    return with_loss(out)


# ------------------------------------------------------------------ column tests
def shuffled(f: pl.DataFrame, cols: Sequence[str], seed: int, how: str) -> pl.DataFrame:
    """A signal-free copy of `cols`. how="row": swapped among rows of the same week and position.
    how="player": each player-season takes another player-season's rows of values (same position
    and season), so a trait stays as steady as the real one."""
    rng = np.random.default_rng(seed)
    if how == "team":  # a team-game's value: swapped among the team-games of the same week
        t = f.group_by("game_id", "team").agg(c("week_id").first(), *[c(x).first() for x in cols])
        t = t.sort("week_id", "game_id", "team").with_columns(_r=pl.Series(rng.random(t.height)))
        vals = t.sort("week_id", "_r").select(cols)
        t = t.select("game_id", "team").hstack(vals)
        return f.drop(cols).join(t, on=["game_id", "team"], how="left", maintain_order="left")
    if how == "row":
        g = f.with_columns(_r=pl.Series(rng.random(f.height))).with_row_index("_i")
        order = g.sort("week_id", "position", "_r")
        slots = g.sort("week_id", "position", "_i")
        vals = order.select(cols).with_columns(slots["_i"]).sort("_i")
        return f.with_columns(vals[x] for x in cols)
    ids = f.select("gsis_id", "season", "position").unique().sort("season", "position", "gsis_id")
    ids = ids.with_columns(_r=pl.Series(rng.random(ids.height)))
    donor = ids.sort("season", "position", "_r")["gsis_id"]
    ids = ids.with_columns(donor=donor)
    traits = f.group_by("gsis_id", "season").agg(c(x).mean() for x in cols)
    swap = ids.join(traits, left_on=["donor", "season"], right_on=["gsis_id", "season"], how="left")
    return f.drop(cols).join(swap.select("gsis_id", "season", *cols), on=["gsis_id", "season"],
                             how="left", maintain_order="left")


def cover_of(d: pl.DataFrame) -> float:
    m = d["cover"].mean()
    return float("nan") if m is None else float(m)


def by_level(d: pl.DataFrame, b: pl.DataFrame) -> str:
    """Gain of d over b for q10, q50 and q90 apart."""
    j = d.join(b.select(*KEYS, o10="q10", o50="q50", o90="q90"), on=KEYS)
    out = []
    for lv, n, o in zip(LEVELS, ("q10", "q50", "q90"), ("o10", "o50", "o90"), strict=True):
        y = j["y"].to_numpy()
        loss = lambda q: np.maximum(lv * (y - q), (lv - 1) * (y - q)).mean()  # noqa: E731,B023
        out.append(f"{n} {100 * (1 - loss(j[n].to_numpy()) / loss(j[o].to_numpy())):+.2f}%")
    return ", ".join(out)


RESULTS: list[dict] = []


def record(name: str, a: pl.DataFrame, b: pl.DataFrame, nulls: Sequence[float] = (),
           note: str = "", rows: pl.DataFrame | None = None) -> dict:
    """a against b on the yardstick rows (or `rows`): gain, interval, seasons, coverage, copies."""
    if rows is not None:
        a = a.join(rows.select(KEYS), on=KEYS, how="semi")
    cmp = compare(a, b)
    seasons = season_gains(a, b)
    choose = compare(a.filter(c("season").is_in(CHOOSE)), b) if a.filter(c("season").is_in(CHOOSE)).height else cmp
    out = {"name": name, "rows": cmp["rows"], "gain": cmp["gain"], "lo": cmp["lo"], "hi": cmp["hi"],
           "choose": choose["gain"], "choose_lo": choose["lo"], "choose_hi": choose["hi"],
           **{f"s{s}": seasons.get(s) for s in TEST},
           "cover": cover_of(a), "base_cover": cover_of(b.join(a.select(KEYS), on=KEYS, how="semi")),
           "beaten": sum(cmp["gain"] > n for n in nulls) if len(nulls) else None,
           "copies": len(nulls), "copy_max": max(nulls) if len(nulls) else None, "note": note}
    RESULTS.append(out)
    tail = (f", beats {out['beaten']}/{len(nulls)} copies (largest {out['copy_max']:+.2f}%)"
            if len(nulls) else "")
    print(f"{name}: {fmt(cmp)} rows {cmp['rows']} | 2022-23 {choose['gain']:+.2f}% | by season "
          f"{seasons} | cover {out['cover']:.3f} (base {out['base_cover']:.3f}){tail}", flush=True)
    return out


def save_results(name: str) -> None:
    if RESULTS:
        pl.DataFrame(RESULTS, infer_schema_length=None).write_parquet(CACHE / f"res_{name}.parquet")


def column_test(name: str, f: pl.DataFrame, cols: Sequence[str], levels=LEVELS, how="row",
                base_cols: Sequence[str] = (), target: str = "y", mean: str = "mean",
                keep: pl.Expr | None = None, score: pl.DataFrame | None = None,
                copies: int = COPIES, note: str = "", verbose: bool = True) -> dict:
    """`cols` added to the quantile lines, against the lines without them and against `copies`
    shuffled versions of them. Scored on `score` rows (keys; default: the yardstick rows)."""
    rows = score if score is not None else on_rows_keys()
    kw = dict(target=target, mean=mean, keep=keep)
    base = qr_walk(f, base_cols, **kw)
    base_s = base.join(rows.select(KEYS), on=KEYS, how="semi")

    def run(g):
        d = qr_walk(g, [*base_cols, *cols], levels=levels, base=base, **kw)
        return d.join(rows.select(KEYS), on=KEYS, how="semi")

    real = run(f)
    nulls = [compare(run(shuffled(f, cols, s, how)), base_s)["gain"] for s in range(1, copies + 1)]
    if not verbose:
        cmp = compare(real, base_s)
        return {**cmp, "beaten": sum(cmp["gain"] > n for n in nulls), "copies": copies,
                "copy_max": max(nulls)}
    out = record(name, real, base_s, nulls, note)
    print(f"   {by_level(real, base_s)}", flush=True)
    return out


def on_rows_keys() -> pl.DataFrame:
    b = load("bars")
    return b.filter((c("variant") == "ecr_iso_half") & c("y").is_not_null()).select(KEYS)


def plant_width(f: pl.DataFrame, col: str, a: float, mean: str = "mean", target: str = "y") -> pl.DataFrame:
    """A known width effect: the miss stretched by exp(a) per standard deviation of `col`."""
    x = c(col).cast(pl.Float64).fill_null(0).fill_nan(0)
    z = (x - x.mean().over("position")) / (x.std().over("position") + 1e-9)
    return f.with_columns((c(mean) + (c(target) - c(mean)) * (a * z.clip(-3, 3)).exp()).alias(target))


def planted(label: str, f: pl.DataFrame, cols: Sequence[str], a: float = 0.15, **kw) -> None:
    """W37: a known width effect planted on the first of `cols` must be found, and beat the copies."""
    g = plant_width(f, cols[0], a, kw.get("mean", "mean"), kw.get("target", "y"))
    out = column_test(f"planted {label}", g, cols, verbose=False, **kw)
    print(f"planted width {a:+.2f} per sd on {label}: gain {fmt(out)}, beats "
          f"{out['beaten']}/{out['copies']} (largest copy {out['copy_max']:+.2f}%)", flush=True)
