# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""Filled-in pressure (I1549), by RULES_B.md. Modes: build, match, plant, open.

Run from pcf/: python projects/more-data/fill.py <mode>
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import brier_score_loss, roc_auc_score

c = pl.col
RAW = Path(os.environ["PCF_DATA_DIR"]) / "raw" / "nflverse"
OUT = Path("data/more-data")
EXPLORE = Path(__file__).parent / "explore"
EARLY, LATE = [2016, 2017, 2018, 2019], [2020, 2021, 2022, 2023, 2024]
INPUTS = [
    "qb_hit",
    "qb_scramble",
    "air_yards",
    "down",
    "ydstogo",
    "yardline_100",
    "qtr",
    "half_seconds_remaining",
    "score_differential",
    "shotgun",
    "no_huddle",
]
KEYS = ["season", "week", "game_id", "play_id", "posteam", "defteam"]
GROUPS = {"qb": "qb", "rush": "defteam"}


def dropbacks(season: int) -> pl.DataFrame:
    cols = (
        KEYS
        + INPUTS
        + ["sack", "qb_dropback", "season_type", "passer_player_id", "rusher_player_id"]
    )
    pbp = pl.read_parquet(next((RAW / "pbp" / f"season={season}").glob("*.parquet")), columns=cols)
    d = pbp.filter((c("qb_dropback") == 1) & (c("season_type") == "REG")).with_columns(
        qb=pl.coalesce("passer_player_id", "rusher_player_id")
    )
    part = RAW / "participation" / f"season={season}"
    if part.exists():
        flags = pl.read_parquet(
            next(part.glob("*.parquet")), columns=["nflverse_game_id", "play_id", "was_pressure"]
        )
        d = d.join(
            flags.select(
                game_id=c("nflverse_game_id"),
                play_id=c("play_id").cast(pl.Float64),
                flag=c("was_pressure").cast(pl.Float64),
            ),
            on=["game_id", "play_id"],
            how="left",
        )
    else:
        d = d.with_columns(flag=pl.lit(None, pl.Float64))
    # a sack is always pressure; otherwise the recorded flag (blank stays blank)
    return d.with_columns(truth=pl.when(c("sack") == 1).then(1.0).otherwise(c("flag")))


def model(train: pl.DataFrame) -> HistGradientBoostingClassifier:
    t = train.filter((c("sack") == 0) & c("truth").is_not_null())
    m = HistGradientBoostingClassifier(
        max_iter=200,
        learning_rate=0.05,
        max_leaf_nodes=15,
        min_samples_leaf=200,
        early_stopping=False,
        random_state=0,
    )
    return m.fit(t.select(INPUTS).to_numpy(), t["truth"].to_numpy())


def fill(m, d: pl.DataFrame) -> pl.DataFrame:
    p = m.predict_proba(d.select(INPUTS).to_numpy())[:, 1]
    return d.with_columns(filled=pl.when(c("sack") == 1).then(1.0).otherwise(pl.Series(p)))


def build() -> None:
    """Every 2016-2024 dropback with a fill from a model that did not train on its season."""
    late = {s: dropbacks(s) for s in LATE}
    main = model(pl.concat(list(late.values())))
    out = [fill(main, dropbacks(s)) for s in EARLY]
    for s in LATE:
        out.append(fill(model(pl.concat([v for k, v in late.items() if k != s])), late[s]))
    OUT.mkdir(parents=True, exist_ok=True)
    keep = KEYS + ["qb", "sack", "qb_hit", "truth", "filled"]
    pl.concat([d.select(keep) for d in out]).write_parquet(OUT / "pressure.parquet")


def scored() -> pl.DataFrame:
    """Plays with a truth, so truth, filled, hits and sacks are counted on the same plays."""
    return pl.read_parquet(OUT / "pressure.parquet").filter(c("truth").is_not_null())


RATES = [
    c("truth").mean(),
    c("filled").mean(),
    c("qb_hit").mean().alias("hit"),
    c("sack").mean(),
    pl.len().alias("n"),
]


def season_units(unit: str) -> pl.DataFrame:
    d = scored().group_by(unit, "season").agg(RATES).rename({unit: "unit"}).drop_nulls("unit")
    return d.filter(c("n") >= (150 if unit == "qb" else 1)).sort("unit", "season")


def pairs(unit: str) -> pl.DataFrame:
    """Test A: this season's rates beside next season's truth."""
    d = season_units(unit)
    nxt = d.select("unit", season=c("season") - 1, y=c("truth"), y_sack=c("sack"))
    return d.join(nxt, on=["unit", "season"]).with_columns(block=c("season"))


def games(unit: str) -> pl.DataFrame:
    """Test B: a game's truth beside the unit's trailing 8 games."""
    d = (
        scored()
        .group_by(unit, "season", "week")
        .agg(RATES)
        .rename({unit: "unit"})
        .drop_nulls("unit")
    )
    d = d.filter(c("n") >= 15).sort("unit", "season", "week")
    cols = ["filled", "hit", "sack"]
    # trailing windows stay inside 2016-2019 or 2020-2024, so fills from the two never mix
    d = d.with_columns(era=c("season") >= 2020)
    total = [
        (c(k) * c("n")).shift(1).rolling_sum(8, min_samples=4).over("unit", "era").alias(k)
        for k in cols
    ]
    weight = c("n").shift(1).rolling_sum(8, min_samples=4).over("unit", "era")
    d = d.with_columns(*total, w=weight, y=c("truth"), y_sack=c("sack"))
    d = d.with_columns([(c(k) / c("w")).alias(k) for k in cols])
    return d.drop_nulls(["filled", "y"]).with_columns(block=c("season") * 100 + c("week"))


TESTS = {"A": pairs, "B": games}
BASE, ALT = ["hit", "sack"], ["hit", "sack", "filled"]


def split(d: pl.DataFrame, target: str = "y"):
    """Within-season (A) or within-week (B) demeaned arrays: fit rows (2020-24) and scored rows (2016-19)."""
    d = d.with_columns([c(k) - c(k).mean().over("block") for k in ALT + [target]])
    last = d["season"]
    # test A pairs whose next season is 2020 are neither fitted nor scored
    fit = d.filter(last >= 2020)
    test = d.filter(last <= (2018 if "w" not in d.columns else 2019))
    take = lambda f, cols: f.select(cols).to_numpy()
    units = test["unit"].to_numpy()
    return (take(fit, BASE), take(fit, ALT), fit[target].to_numpy()), (
        take(test, BASE),
        take(test, ALT),
        test[target].to_numpy(),
        units,
    )


def ols(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(x, y, rcond=None)[0]


def errors(fit, test, y_fit, y_test):
    base = (y_test - test[0] @ ols(fit[0], y_fit)) ** 2
    alt = (y_test - test[1] @ ols(fit[1], y_fit)) ** 2
    return base, alt


def draws(units: np.ndarray, b: int, seed: int) -> np.ndarray:
    """b resamples of units, as a (b, units) count matrix."""
    n = len(np.unique(units))
    return np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=b)


def interval(base, alt, units, counts) -> tuple[float, float, float]:
    idx = np.unique(units, return_inverse=True)[1]
    sb, sa = np.bincount(idx, base), np.bincount(idx, alt)
    g = 100 * (1 - (counts @ sa) / (counts @ sb))
    return 100 * (1 - alt.sum() / base.sum()), *np.quantile(g, [0.05, 0.95])


def plant(test: str, group: str, sizes=(0.3, 1.0, 3.0, 10.0), sims: int = 100) -> dict:
    """Share of fake targets in which a planted gain of each size is found. Real targets are only used
    to set the noise level and the baseline's weights on the fit rows, never to compare the two sides."""
    fit, scoring = split(TESTS[test](GROUPS[group]))
    xb_f, xa_f, y_f = fit
    xb, xa, y, units = scoring
    z_f = xa_f[:, 2] - xb_f @ ols(xb_f, xa_f[:, 2])
    proj = ols(xb_f, xa_f[:, 2])
    z = xa[:, 2] - xb @ proj
    weights = ols(xb_f, y_f)
    res_f, res = y_f - xb_f @ weights, y - xb @ weights
    counts = draws(units, 400, 1)
    rng = np.random.default_rng(2)
    out = {"n": int(len(y)), "units": int(len(np.unique(units))), "fit_n": int(len(y_f))}
    for size in (0.0, *sizes):
        share = size / 100
        g = np.sqrt(share / (1 - share) * np.mean(res**2) / np.mean(z**2))
        found = 0
        for _ in range(sims):
            y_fake = xb @ weights + g * z + rng.permutation(res)
            y_fit_fake = xb_f @ weights + g * z_f + rng.permutation(res_f)
            base, alt = errors((xb_f, xa_f), (xb, xa), y_fit_fake, y_fake)
            found += interval(base, alt, units, counts)[1] > 0
        out[str(size)] = found / sims
    return out


def match() -> dict:
    d = scored()
    early = d.filter(c("season").is_in(EARLY) & (c("sack") == 0))
    late = d.filter(c("season").is_in(LATE) & (c("sack") == 0))
    by_hit = dict(late.group_by("qb_hit").agg(c("truth").mean()).iter_rows())
    y = early["truth"].to_numpy()
    hit_only = early["qb_hit"].replace_strict(by_hit, return_dtype=pl.Float64).to_numpy()
    out = {"plays": {"n": early.height}}
    for name, p in (("filled", early["filled"].to_numpy()), ("hit_only", hit_only)):
        out["plays"][name] = {"auc": roc_auc_score(y, p), "brier": brier_score_loss(y, p)}
    for group, unit in GROUPS.items():
        s = season_units(unit).with_columns(hitsack=c("hit") + c("sack"))
        dm = s.with_columns(
            [c(k) - c(k).mean().over("season") for k in ("truth", "filled", "hitsack", "sack")]
        )
        e = dm.filter(c("season").is_in(EARLY))
        row = {"n": e.height}
        row["link_with_truth"] = {
            k: float(np.corrcoef(e[k], e["truth"])[0, 1]) for k in ("filled", "hitsack")
        }
        nxt = dm.select(
            "unit",
            season=c("season") - 1,
            **{f"n_{k}": c(k) for k in ("truth", "filled", "hitsack", "sack")},
        )
        for label, seasons in (("2016_19", EARLY[:-1]), ("2020_24", LATE[:-1])):
            j = dm.filter(c("season").is_in(seasons)).join(nxt, on=["unit", "season"])
            row[f"repeat_{label}"] = {"n": j.height} | {
                k: float(np.corrcoef(j[k], j[f"n_{k}"])[0, 1])
                for k in ("truth", "filled", "hitsack", "sack")
            }
        out[group] = row
    return out


def open_tests(which: list[str]) -> dict:
    out = {}
    for key in which:
        test, group = key[0], key[2:]
        d = TESTS[test](GROUPS[group])
        row = {}
        for target in ("y", "y_sack"):
            fit, (xb, xa, y, units) = split(d, target)
            base, alt = errors(fit[:2], (xb, xa), fit[2], y)
            est, lo, hi = interval(base, alt, units, draws(units, 2000, 3))
            row[target] = {
                "gain": est,
                "lo": lo,
                "hi": hi,
                "n": len(y),
                "units": len(np.unique(units)),
            }
        out[key] = row
    return out


def main() -> None:
    mode = sys.argv[1]
    if mode == "build":
        build()
        return
    if mode == "match":
        out = match()
    elif mode == "plant":
        out = {f"{t}:{g}": plant(t, g) for t in TESTS for g in GROUPS}
    else:
        out = open_tests(sys.argv[2:])
    EXPLORE.mkdir(exist_ok=True)
    (EXPLORE / f"fill_{mode}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
