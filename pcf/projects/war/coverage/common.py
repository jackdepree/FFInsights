"""Shared loaders and tests for the coverage work (RULES.md). Needs PCF_DATA_DIR."""

import glob
import os
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
D = os.environ["PCF_DATA_DIR"]
HERE = Path(__file__).resolve().parent
OUT = Path(D) / "interim" / "coverage"
OUT.mkdir(parents=True, exist_ok=True)
YEARS = range(2018, 2025)
NAMES = (
    ["pass_defense_1_player_id", "pass_defense_2_player_id", "interception_player_id"],
    [
        "solo_tackle_1_player_id",
        "solo_tackle_2_player_id",
        "tackle_with_assist_1_player_id",
        "tackle_with_assist_2_player_id",
    ],
    [f"assist_tackle_{i}_player_id" for i in range(1, 5)],
)
GROUP = {
    "CB": "CB",
    "FS": "S",
    "SS": "S",
    "ILB": "LB",
    "MLB": "LB",
    "OLB": "LB",
    "DE": "DL",
    "DT": "DL",
    "NT": "DL",
}


def one(kind, y):
    assert y <= 2024, "the vault"
    return glob.glob(f"{D}/raw/nflverse/{kind}/season={y}/*.parquet")[0]


def dropbacks(years):
    """Regular-season dropbacks (no two-point tries, no nullified plays)."""
    cols = [
        "season",
        "season_type",
        "week",
        "game_id",
        "play_id",
        "posteam",
        "defteam",
        "play_type",
        "qb_dropback",
        "two_point_attempt",
        "pass_attempt",
        "sack",
        "complete_pass",
        "interception",
        "passing_yards",
        "pass_touchdown",
        "air_yards",
        "pass_location",
        "passer_player_id",
        "receiver_player_id",
        "cp",
        "epa",
        "down",
        "ydstogo",
        "xpass",
        "qtr",
        "time",
        "number_of_pass_rushers",
        "sack_player_id",
        "half_sack_1_player_id",
        "half_sack_2_player_id",
        "qb_hit_1_player_id",
        "qb_hit_2_player_id",
        *NAMES[0],
        *NAMES[1],
        *NAMES[2],
    ]
    out = []
    for y in years:
        f = one("pbp", y)
        have = pl.scan_parquet(f).collect_schema().names()
        p = pl.read_parquet(f, columns=[x for x in cols if x in have])
        p = p.filter(
            (c("season_type") == "REG")
            & (c("qb_dropback") == 1)
            & (c("two_point_attempt").fill_null(0) == 0)
            & c("play_type").is_in(["pass", "run"])
        ).with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int64))
        part = pl.read_parquet(
            f"{D}/tables/play/participation/season={y}/data.parquet",
            columns=[
                "game_id",
                "play_id",
                "number_of_pass_rushers",
                "time_to_throw",
                "was_pressure",
                "defense_man_zone_type",
                "defense_coverage_type",
            ],
        ).with_columns(c("play_id").cast(pl.Int64))
        p = p.drop("number_of_pass_rushers", strict=False).join(
            part, on=["game_id", "play_id"], how="left"
        )
        out.append(p)
    return pl.concat(out, how="diagonal_relaxed")


def defense_on(years):
    """A row per defender on the field per play: game_id, play_id, season, team, pid, pos, label."""
    out = []
    for y in years:
        assert y <= 2024, "the vault"
        o = pl.read_parquet(f"{D}/tables/player_play/on_field/season={y}/data.parquet")
        out.append(
            o.filter(c("side") == "defense").select(
                "game_id",
                c("play_id").cast(pl.Int64),
                c("season").cast(pl.Int64),
                "team",
                pid="gsis_id",
                pos="position",
                label="position_label",
            )
        )
    return pl.concat(out)


def main_position(on):
    """Each man's most common on-field position and team that season, over the plays given."""
    return (
        on.group_by("pid", "season")
        .agg(
            pos=c("pos").drop_nulls().mode().sort().first(),
            team=c("team").mode().sort().first(),
            snaps=pl.len(),
        )
        .with_columns(grp=c("pos").replace_strict(GROUP, default=None))
    )


def pfr_def(years):
    """PFR's defender game lines, regular season, with nflverse ids."""
    ids = pl.concat(
        [
            pl.read_parquet(one("weekly_rosters", y), columns=["gsis_id", "pfr_id"])
            for y in range(2016, 2025)
        ]
    )
    ids = (
        ids.drop_nulls()
        .unique()
        .sort("pfr_id", "gsis_id")
        .unique("pfr_id", keep="first", maintain_order=True)
    )
    w = pl.concat(
        [pl.read_parquet(one("pfr_week_def", y)) for y in years], how="diagonal_relaxed"
    ).filter(c("game_type") == "REG")
    w = w.join(ids, left_on="pfr_player_id", right_on="pfr_id", how="left").drop_nulls("gsis_id")
    n = [
        "def_targets",
        "def_completions_allowed",
        "def_yards_allowed",
        "def_receiving_td_allowed",
        "def_pressures",
    ]
    return (
        w.group_by("game_id", pid="gsis_id")
        .agg([c(x).sum() for x in n] + [c("season").first().cast(pl.Int64)])
        .rename(
            {
                "def_targets": "tgt",
                "def_completions_allowed": "cmp",
                "def_yards_allowed": "yds",
                "def_receiving_td_allowed": "td",
                "def_pressures": "prs",
            }
        )
    )


# ---- tests


def boot(n_units, stat, unit, draws=2000, seed=0):
    """`stat(index)` over resamples of whole units; returns draws."""
    rng = np.random.default_rng(seed)
    u, inv = np.unique(unit, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    starts = np.r_[0, np.cumsum(np.bincount(inv))]
    groups = [order[starts[i] : starts[i + 1]] for i in range(len(u))]
    out = np.empty(draws)
    for d in range(draws):
        pick = rng.integers(0, len(u), len(u))
        out[d] = stat(np.concatenate([groups[i] for i in pick]))
    return out


def ranges(x):
    return {
        "r95": (float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))),
        "r80": (float(np.quantile(x, 0.1)), float(np.quantile(x, 0.9))),
    }


def verdict(r, size):
    if r["r95"][0] > 0:
        return "held"
    return "failed" if r["r80"][1] < size / 2 else "unclear"


def fit(x, y):
    return np.linalg.lstsq(x, y, rcond=None)[0]


def walk(cols, y, season, test):
    """Least squares on earlier pairs only; nan outside `test`."""
    x = np.column_stack([np.ones(len(y)), *cols])
    pred = np.full(len(y), np.nan)
    for s in test:
        pred[season == s] = x[season == s] @ fit(x[season < s], y[season < s])
    return pred


def gain(y, ref, new, unit, draws=2000, seed=0):
    """Share of squared error removed, with resampled units."""
    a, b = (y - ref) ** 2, (y - new) ** 2
    g = 1 - b.sum() / a.sum()
    d = boot(len(y), lambda i: 1 - b[i].sum() / a[i].sum(), unit, draws, seed)
    return float(g), ranges(d)


def see_gain(y, ref, new, unit, size, plants=200):
    """How often the held rule finds a new forecast that really removes `size` of ref's error."""
    rng = np.random.default_rng(1)
    step, miss = new - ref, y - ref
    dd = step @ step
    miss = miss - step * (miss @ step) / dd
    # truth = ref + w*step + signed miss: gain of new over ref is (2w-1)*dd / (w^2*dd + |miss|^2)
    m2 = miss @ miss
    a, b, k = size * dd, -2 * dd, dd + size * m2
    w = (-b - np.sqrt(b * b - 4 * a * k)) / (2 * a) if size else 0.5
    u, inv = np.unique(unit, return_inverse=True)
    found = null = 0
    for i in range(plants):
        sign = rng.choice([-1.0, 1.0], len(u))[inv]
        for ww, which in ((w, "found"), (0.5, "null")):
            truth = ref + ww * step + miss * sign
            _, r = gain(truth, ref, new, unit, draws=200, seed=i)
            if r["r95"][0] > 0:
                if which == "found":
                    found += 1
                else:
                    null += 1
    return found / plants, null / plants
