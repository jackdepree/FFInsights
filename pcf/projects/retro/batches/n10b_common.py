# ruff: noqa: E501
"""Night batch N10 (the rest): the shared scorer and its control (N10b_bets.md).

An input is a `Grid`: a value per (unit, season, week), made only from games before that week. A
board row takes its unit's value; a copy relabels the units within a season (the same relabelling
all season), so a copy keeps a trait's persistence and loses whose it is.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import polars as pl

from pcf.baselines.crude import yardstick as Y

c = pl.col
FIRST, LAST = 2012, 2024
WEEKS = 18
COPIES = 19
SEED = 20261206
TARGETS = ("passing", "rushing", "receiving", "qb_rushing", "team")
HORIZONS = ("next", "rest")


@dataclass
class Grid:
    """`table`: unit, season, week, v (null where unknown). `row`: how a board row finds its unit
    ("team", "opponent" or "player"). `group`: units are relabelled within (season, group)."""

    name: str
    row: str
    table: pl.DataFrame
    positions: tuple[str, ...] | None = None
    groups: pl.DataFrame | None = None  # unit, season, group


def rolled(games: pl.DataFrame, window: int = 16, least: int = 4) -> pl.DataFrame:
    """`games`: unit, season, week, num, den (one row per unit-game). For every unit of a season and
    every week 1..18: sum(num)/sum(den) over its previous `window` games before that week."""
    g = games.filter(c("den").is_not_null() & (c("den") > 0) & c("num").is_not_null() & c("num").is_finite())
    g = g.with_columns(t=c("season").cast(pl.Int64) * 100 + c("week")).sort("unit", "t")
    seasons: dict = {}
    for u, s in games.select("unit", "season").unique().sort("unit", "season").iter_rows():
        seasons.setdefault(u, []).append(s)
    parts = {k[0]: v for k, v in g.partition_by("unit", as_dict=True, maintain_order=True).items()}
    units, ss, ws, vs = [], [], [], []
    weeks = np.arange(1, WEEKS + 1)
    for u, their in seasons.items():
        part = parts.get(u)
        if part is None:
            continue
        t = part["t"].to_numpy()
        num = np.concatenate([[0.0], np.cumsum(part["num"].to_numpy().astype(float))])
        den = np.concatenate([[0.0], np.cumsum(part["den"].to_numpy().astype(float))])
        for s in their:
            hi = np.searchsorted(t, s * 100 + weeks, side="left")
            lo = np.maximum(hi - window, 0)
            with np.errstate(invalid="ignore", divide="ignore"):
                v = (num[hi] - num[lo]) / (den[hi] - den[lo])
            v[hi - lo < least] = np.nan
            units += [u] * WEEKS
            ss += [s] * WEEKS
            ws += weeks.tolist()
            vs += v.tolist()
    out = pl.DataFrame({"unit": units, "season": ss, "week": ws, "v": vs}, strict=False)
    return out.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("v").fill_nan(None))


def last_season(values: pl.DataFrame) -> pl.DataFrame:
    """`values`: unit, season, v. Each unit's value from the season before, at every week."""
    v = values.with_columns(season=c("season").cast(pl.Int32) + 1, v=c("v").cast(pl.Float64).fill_nan(None))
    return v.filter(c("season") <= LAST).join(pl.DataFrame({"week": pl.arange(1, WEEKS + 1, eager=True).cast(pl.Int32)}), how="cross").select("unit", "season", "week", "v")


def board_rows(board: Y.Board, schedule: pl.DataFrame) -> pl.DataFrame:
    """The board's keys with season, week, team, opponent and position."""
    f = board.features
    cols = [x for x in ("gsis_id", "game_id", "team", "season", "week", "position") if x in f.columns]
    rows = f.select(cols)
    sched = schedule.select("game_id", "team", "opponent", "week", "season")
    drop = [x for x in ("week", "season") if x in rows.columns]
    rows = rows.drop(drop).join(sched, on=["game_id", "team"], how="left")
    return rows.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def _unit_col(grid: Grid) -> str:
    return {"team": "team", "opponent": "opponent", "player": "gsis_id"}[grid.row]


def relabel(grid: Grid, rng: np.random.Generator) -> pl.DataFrame:
    """unit, season, donor: units permuted within (season, group), among those with a value."""
    have = grid.table.filter(c("v").is_not_null()).select("unit", "season").unique()
    if grid.groups is not None:
        have = have.join(grid.groups, on=["unit", "season"], how="left")
    else:
        have = have.with_columns(group=pl.lit("all"))
    have = have.sort("season", "group", "unit").with_columns(r=pl.Series(rng.random(have.height)))
    have = have.with_columns(donor=c("unit").sort_by("r").over("season", "group"))
    return have.select("unit", "season", "donor")


def frame_for(grid: Grid, rows: pl.DataFrame, keys: list[str], rng: np.random.Generator | None = None) -> pl.DataFrame:
    """The input lined up to the board's rows; a relabelled copy when `rng` is given (rows missing
    in the real input stay missing)."""
    unit = _unit_col(grid)
    t = grid.table.rename({"unit": unit})
    out = rows.join(t, on=[unit, "season", "week"], how="left", maintain_order="left")
    if rng is not None:
        m = relabel(grid, rng).rename({"unit": unit})
        c2 = out.select(*dict.fromkeys([*keys, unit, "season", "week"]), real=c("v")).join(m, on=[unit, "season"], how="left", maintain_order="left")
        c2 = c2.join(grid.table.rename({"unit": "donor", "v": "dv"}), on=["donor", "season", "week"], how="left", maintain_order="left")
        out = c2.with_columns(v=pl.when(c("real").is_not_null()).then(c("dv")))
    if grid.positions is not None and "position" in rows.columns:
        pos = out if "position" in out.columns else out.join(rows.select(*keys, "position"), on=keys, how="left", maintain_order="left")
        out = pos.with_columns(v=pl.when(c("position").is_in(list(grid.positions))).then(c("v")))
    return out.select(*keys, c("v").alias(grid.name))


def stat(new: pl.DataFrame, base: pl.DataFrame, keys: list[str]) -> tuple[float, float]:
    """(share of squared error removed, z of the weekly drop)."""
    w = Y._weekly(new, base, keys, None)
    d = (w["se_b"] - w["se_a"]).to_numpy()
    sd = float(np.sqrt(((d - d.mean()) ** 2).sum()))
    share = float(d.sum() / w["se_b"].sum())
    return share, float(d.sum() / sd) if sd > 1e-9 else 0.0


def feats_with(board: Y.Board, frames: list[pl.DataFrame], fills: dict[str, float]) -> pl.DataFrame:
    f = board.features
    for fr in frames:
        f = f.join(fr, on=board.keys, how="left", maintain_order="left")
    return f.with_columns(c(k).fill_null(v).fill_nan(v) for k, v in fills.items())


def score(board: Y.Board, rows: pl.DataFrame, grid: Grid, beside: tuple[str, ...] = (), copies: int = COPIES, extra_frames: list[pl.DataFrame] | None = None) -> dict | None:
    """One test: gain, 90% interval, z, and the copies' gains and z. `extra_frames` are in both
    forecasts. None when the input has under 5% of the rows."""
    keys = board.keys
    extra_frames = extra_frames or []
    real = frame_for(grid, rows, keys)
    cover = 1 - real[grid.name].null_count() / real.height
    if cover < 0.05:
        return None
    fill = float(real[grid.name].median())
    others = [x for fr in extra_frames for x in fr.columns if x not in keys]
    fills = {x: float(fr[x].median()) for fr in extra_frames for x in fr.columns if x not in keys}
    if others:
        base = board.forecast(beside, extra=others, feats=feats_with(board, extra_frames, fills))
    else:
        base = board.forecast(beside)

    def run(fr: pl.DataFrame) -> pl.DataFrame:
        f = feats_with(board, [*extra_frames, fr], {**fills, grid.name: fill})
        return board.forecast(beside, extra=[*others, grid.name], feats=f)

    new = run(real)
    g = Y.gain(new, base, keys)
    share, z = stat(new, base, keys)
    rng = np.random.default_rng(SEED)
    null = [stat(run(frame_for(grid, rows, keys, rng)), base, keys) for _ in range(copies)]
    w = Y._weekly(new, base, keys, None).group_by("season").agg(a=c("se_a").sum(), b=c("se_b").sum()).sort("season")
    seasons = {int(s): float(1 - a / b) for s, a, b in w.iter_rows()}
    return {
        "gain": g.share, "lo": g.lo, "hi": g.hi, "range_gain": g.range_share, "range_lo": g.range_lo, "range_hi": g.range_hi,
        "z": z, "coverage": cover, "rows": g.rows,
        "copies_max": max((s for s, _ in null), default=float("nan")),
        "null_z": [x for _, x in null], "seasons": seasons,
    }  # fmt: skip


def control(tests: list[dict], level: float = 0.10) -> pl.DataFrame:
    """Pooled-copy p-values (by horizon and unit kind), Benjamini-Hochberg across every test, and
    the discovery rule."""
    pools: dict = {}
    for t in tests:
        pools.setdefault((t["horizon"], t["kind"]), []).extend(t["null_z"])
    pools = {k: np.sort(v) for k, v in pools.items()}
    for t in tests:
        pool = pools[(t["horizon"], t["kind"])]
        t["p"] = (1 + len(pool) - np.searchsorted(pool, t["z"], side="left")) / (1 + len(pool))
    out = pl.DataFrame([{k: v for k, v in t.items() if k not in ("null_z", "seasons")} for t in tests]).sort("p")
    m = out.height
    ok = np.flatnonzero(out["p"].to_numpy() <= level * np.arange(1, m + 1) / m)
    k = int(ok.max()) + 1 if len(ok) else 0
    out = out.with_columns(bh=pl.int_range(0, m) < k)
    return out.with_columns(discovery=c("bh") & (c("lo") > 0) & (c("gain") > c("copies_max")))
