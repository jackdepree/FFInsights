"""The build's frame: fantasy-projections' pinned walk-forward histories with each listed player's
outcome, depth volume, chance of playing and ECR rank. All reads go through the gateway.

Run each script from `pcf/`. Data: PCF_DATA_DIR (default: the main checkout's, read only).
Outputs go to this worktree's `data/`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PCF = HERE.parents[2]
MAIN = os.environ.get("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")
import numpy as np
import polars as pl

from pcf.composites.outcome_distributions import ranges
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource, stored_outputs
from pcf.validation.compare import block_interval
from pcf.validation.splits import steps

for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8")

c = pl.col
KEYS = ["gsis_id", "game_id"]
SEASONS = list(range(2019, 2025))  # 2025 is the vault: never read
OUT = PCF / "data" / "outputs" / "outcome-distributions"
INTERIM = PCF / "data" / "interim" / "od_build"
OUT.mkdir(parents=True, exist_ok=True)
INTERIM.mkdir(parents=True, exist_ok=True)

PINS = {
    "fantasy-projections/lasso": 1,
    "fantasy-projections/ecr_blend": 1,
    "fantasy-projections/r1": 1,
    "player-opportunity": 3,
    "participation/trees_week": 1,
    "participation/active": 1,
}
INPUTS = {
    "player_game": ("roster", "stats", "ecr"),
    "team_game": ("schedule", "pregame"),
    **PINS,
}
POSITIONS = ("QB", "RB", "WR", "TE")


def gateway(last: int = 2024, runs: dict[str, str] | None = None) -> Gateway:
    """`last` above 2024 opens the vault: only `vault.py --open` passes it."""
    root = Path(MAIN)

    def outputs(project_id: str, version: int) -> pl.DataFrame:
        run = (runs or {}).get(project_id)
        return stored_outputs(project_id, version, root=root / "outputs", run_id=run, last=last)

    tables = TableSource(root / "tables", seasons=range(SEASONS[0], last + 1))
    return Gateway(tables, outputs=outputs)


def build(
    last: int = 2024,
    means: dict[str, pl.DataFrame] | None = None,
    runs: dict[str, str] | None = None,
) -> pl.DataFrame:
    """One row per listed player-game of the lasso history, with each forecast's mean in its own
    column (`lasso`, `ecr_blend`, `r1`). `means` replaces a forecast's saved history (the vault's)."""
    seasons = list(range(SEASONS[0], last + 1))
    view = gateway(last, runs).view(END_OF_TIME, "in_season", INPUTS)
    half = "fantasy_points_half"
    f = None
    for name in ("lasso", "r1", "ecr_blend"):
        if means and name in means:
            h = means[name]
        else:
            h = view.output(f"fantasy-projections/{name}")
        if "quantity" in h.columns:
            h = h.filter(c("quantity") == half)
        made = c("as_of") if "as_of" in h.columns else pl.lit(None, pl.Datetime("us", "UTC"))
        h = h.select(*KEYS, c("mean").alias(name), made.alias(f"as_of_{name}"))
        f = h if f is None else f.join(h, on=KEYS, how="full", coalesce=True)
    r1 = view.output("fantasy-projections/r1")
    parts = r1.filter(c("quantity").is_in(["td", "pass_td", half])).pivot(
        "quantity", index=KEYS, values="mean"
    )
    parts = parts.select(
        *KEYS,
        tdshare=pl.when(c(half) > 1)
        .then(((6 * c("td").fill_null(0) + 4 * c("pass_td").fill_null(0)) / c(half)).clip(0, 1))
        .otherwise(0.0),
    )
    f = f.join(parts, on=KEYS, how="left")

    pg = view.table("player_game", seasons=seasons)
    st = pg.filter(c("stats_known_at").is_not_null() & c("fantasy_points").is_not_null())
    st = st.select(*KEYS, y=((c("fantasy_points") + c("fantasy_points_ppr")) / 2))
    roster = pg.select(*KEYS, "team", "position", "full_name")
    tg = view.table("team_game", seasons=seasons)
    sched = tg.select("game_id", "team", "opponent", "season", "week", "kickoff", "game_type")
    f = f.join(roster, on=KEYS, how="left").join(sched, on=["game_id", "team"], how="left")
    f = f.filter((c("game_type") == "REG") & c("position").is_in(POSITIONS))
    f = f.join(st, on=KEYS, how="left").with_columns(week_id=c("season") * 100 + c("week"))

    ecr = pg.filter(c("ecr_known_at").is_not_null()).select(*KEYS, "ecr_rank", "ecr_known_at")
    f = f.join(ecr, on=KEYS, how="left")
    gw = gateway(last, runs)
    every = steps(gw.calendar, "in_season", seasons, "saturday", None)
    at = pl.concat([x.games.select("game_id", "moment") for x in every])
    f = f.join(at, on="game_id", how="left")
    assert f["moment"].null_count() == 0, "games without a prediction moment"
    for name in ("lasso", "r1", "ecr_blend"):
        late = f.filter(c(f"as_of_{name}") > c("moment")).height
        assert late == 0, f"{name}: {late} rows made after their game's prediction moment"
    day = c("kickoff").dt.convert_time_zone("America/New_York").dt.weekday()
    f = f.with_columns(
        scoring=(
            c("ecr_rank").is_not_null() & (c("ecr_known_at") <= c("moment")) & day.is_in([7, 1])
        ).fill_null(False)
    ).drop("ecr_known_at", "as_of_lasso", "as_of_r1", "as_of_ecr_blend")

    po = view.output("player-opportunity").filter(
        c("quantity").is_in(["targets_if_plays", "carries_if_plays"])
    )
    po = po.pivot("quantity", index=KEYS, values="mean")
    part = view.output("participation/trees_week").select(*KEYS, share="if_nonzero_mean")
    act = view.output("participation/active").select(*KEYS, p_play="mean")
    f = f.join(po, on=KEYS, how="left").join(part, on=KEYS, how="left")
    f = f.join(act, on=KEYS, how="left")
    f = f.with_columns(
        volume=pl.when(c("position") == "QB")
        .then(c("share").fill_null(0) * c("p_play").fill_null(0))
        .when(c("position") == "RB")
        .then(c("carries_if_plays").fill_null(0) + c("targets_if_plays").fill_null(0))
        .otherwise(c("targets_if_plays").fill_null(0)),
        y0=c("y").fill_null(0.0),
    ).drop("share", "targets_if_plays", "carries_if_plays", "game_type")
    assert f.select(KEYS).is_duplicated().sum() == 0
    return f.sort("week_id", *KEYS)


def frame() -> pl.DataFrame:
    path = INTERIM / "frame.parquet"
    if not path.exists():
        build().write_parquet(path)
    return pl.read_parquet(path)


def prep(f: pl.DataFrame, model: str, target: str = "y", extra=()) -> pl.DataFrame:
    """`ranges.prepared` rows for one forecast; rows without that forecast are left out."""
    pred = f.filter(c(model).is_not_null()).select(*KEYS, mean=c(model))
    return ranges.prepared(pred, f, target, extra)


def scoring_keys(f: pl.DataFrame) -> pl.DataFrame:
    return f.filter(c("scoring") & c("y").is_not_null()).select(KEYS)


def gain(a: pl.DataFrame, b: pl.DataFrame, value: str = "loss") -> dict:
    """a against b on the rows both have (% of b's score a removes), resampling whole weeks,
    with each season's gain."""
    j = (
        a.select(*KEYS, "week_id", "season", value)
        .join(b.select(*KEYS, other=value), on=KEYS, how="inner")
        .drop_nulls([value, "other"])
    )
    per = (
        j.group_by("week_id")
        .agg(d=(c("other") - c(value)).sum(), n=pl.len(), base=c("other").sum())
        .sort("week_id")
    )
    d, n = per["d"].to_numpy(), per["n"].to_numpy().astype(float)
    lo, hi = block_interval(d, n, seed=0)
    base = per["base"].sum() / n.sum()
    season = {
        int(s): round(100 * (g["other"].sum() - g[value].sum()) / g["other"].sum(), 2)
        for (s,), g in j.sort("season").partition_by("season", as_dict=True).items()
    }
    return {
        "rows": int(n.sum()),
        "gain": 100 * (d.sum() / n.sum()) / base,
        "lo": 100 * lo / base,
        "hi": 100 * hi / base,
        "seasons": season,
    }


SHOWN: list[str] = []


def show(name: str, g: dict, extra: str = "") -> str:
    line = (
        f"{name}: {g['gain']:+.2f}% ({g['lo']:+.2f} to {g['hi']:+.2f}), rows {g['rows']}, "
        f"by season {g['seasons']}{extra}"
    )
    print(line, flush=True)
    SHOWN.append(line)
    return line


def cover(d: pl.DataFrame) -> float:
    y = d["y"].to_numpy().astype(float)
    return float(np.mean((y >= d["q10"].to_numpy()) & (y <= d["q90"].to_numpy())))
