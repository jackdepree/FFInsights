# ruff: noqa: E501
"""The run-only plus-minus (METHOD.md): the run plays, expected success, the fit and the choice
of shrinkage and horizon. Importing this reads no data."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402

from pcf.experts.war import ratings as R  # noqa: E402

c = pl.col
FIRST, LAST = 2016, 2024
SEASONS = tuple(range(FIRST, LAST + 1))
LAMS = (250, 500, 1000, 2000, 4000, 8000, 16000, 32000)
HORIZONS = (1, 3)
DEF_GROUPS = ("DL", "LB", "DB")
SIDE = {"offense": "o", "defense": "d"}


def data_dir() -> Path:
    return Path(os.environ["PCF_DATA_DIR"])


def out_dir() -> Path:
    p = data_dir() / "interim" / "war_run_value"
    p.mkdir(parents=True, exist_ok=True)
    return p


def success(yards: pl.Expr, down: pl.Expr, togo: pl.Expr) -> pl.Expr:
    """40% of the yards to go on first down, half on second, all on third and fourth."""
    share = pl.when(down == 1).then(0.4).when(down == 2).then(0.5).otherwise(1.0)
    return (yards >= share * togo - 1e-9).cast(pl.Float64)


def expected_success(p: pl.DataFrame) -> pl.DataFrame:
    """Adds `x_succ` (fit on seasons before the play's; 2016 on itself) and `succ_oe`."""
    cols = ["down", "ydstogo", "yardline_100"]
    parts = []
    for s in sorted(p["season"].unique().to_list()):
        train = p.filter(c("season") < s) if s > FIRST else p.filter(c("season") == s)
        test = p.filter(c("season") == s)
        m = HistGradientBoostingClassifier(
            max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=200, random_state=0
        ).fit(train.select(cols).to_numpy().astype(float), train["succ"].to_numpy())
        x = m.predict_proba(test.select(cols).to_numpy().astype(float))[:, 1]
        parts.append(test.with_columns(x_succ=pl.Series(x)))
    return pl.concat(parts).with_columns(succ_oe=c("succ") - c("x_succ"))


def run_plays(outcomes: pl.DataFrame) -> pl.DataFrame:
    """VOE's run plays (`pass == 0`) with success, expected success and EPA."""
    p = outcomes.filter((c("pass") == 0) & c("season").is_between(FIRST, LAST)).drop_nulls(
        ["down", "ydstogo", "yardline_100", "yards_gained", "epa"]
    )
    p = p.with_columns(succ=success(c("yards_gained"), c("down"), c("ydstogo")))
    return expected_success(p)


def lineups(on_field: pl.DataFrame, plays: pl.DataFrame) -> pl.DataFrame:
    """All 22 on each run play, in war's shape: pid, season, side (o/d), team, grp."""
    keys = plays.select("game_id", "play_id", "season", "week", "posteam", "defteam")
    x = on_field.join(keys, on=["game_id", "play_id"]).drop_nulls(["gsis_id", "side"])
    return x.select(
        "game_id",
        "play_id",
        "season",
        "week",
        pid="gsis_id",
        side=c("side").replace_strict(SIDE, default=None),
        grp="group",
        team=pl.when(c("side") == "offense").then(c("posteam")).otherwise(c("defteam")),
    )


def load() -> tuple[pl.DataFrame, pl.DataFrame]:
    """(run plays, lineups on them), from VOE's cached tables."""
    d = data_dir() / "interim" / "voe"
    plays = run_plays(pl.read_parquet(d / "outcomes.parquet").filter(c("season") <= LAST))
    on = lineups(pl.read_parquet(d / "on_field.parquet"), plays)
    return plays, on


def meta(on: pl.DataFrame) -> pl.DataFrame:
    """Per player, season and side: run snaps, group, main team."""
    return on.group_by("pid", "season", "side").agg(
        n=pl.len(), grp=c("grp").drop_nulls().mode().sort().first(), team=c("team").mode().sort().first()
    )


def fit(plays: pl.DataFrame, on: pl.DataFrame, seasons, y: str, lam: float) -> pl.DataFrame:
    """war's ridge plus-minus on these run plays: (pid, side, value, plays). Higher is better for
    the player's own side (`y` is the offense's)."""
    return R.plus_minus(R.with_field(plays, on), on, list(seasons), y=y, lam=lam)


def predict_sse(fitted: pl.DataFrame, train: pl.DataFrame, test: pl.DataFrame, on: pl.DataFrame, y: str) -> float:
    """Squared error on `test`'s plays from a fit: intercept (from `train`) + the coefficients of
    the players on the play (0 for players with no fit)."""
    coef = fitted.select("pid", "side", b=pl.when(c("side") == "o").then(c("value")).otherwise(-c("value")))

    def play_sum(p):
        o = on.join(p.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")
        s = o.join(coef, on=["pid", "side"], how="left").group_by("game_id", "play_id").agg(xb=c("b").fill_null(0).sum())
        return p.select("game_id", "play_id", y).join(s, on=["game_id", "play_id"])

    tr, te = play_sum(train), play_sum(test)
    a = float((tr[y] - tr["xb"]).mean())
    return float(((te[y] - a - te["xb"]) ** 2).sum())


def window(t: int, h: int) -> list[int]:
    return [s for s in range(t - h + 1, t + 1) if s >= FIRST]


def grid(plays: pl.DataFrame, on: pl.DataFrame, y: str) -> pl.DataFrame:
    """(h, lam, t, sse): fit on the h seasons ending in t, predict t+1. `t = 2016` with `h = 0` is
    the within-2016 odd/even check that sets 2016's own penalty."""
    rows = []
    for t in range(FIRST, LAST):
        test = plays.filter(c("season") == t + 1)
        for h in HORIZONS:
            train = plays.filter(c("season").is_in(window(t, h)))
            for lam in LAMS:
                f = fit(train, on, window(t, h), y, lam)
                rows.append({"h": h, "lam": lam, "t": t, "sse": predict_sse(f, train, test, on, y)})
    first = plays.filter(c("season") == FIRST)
    halves = [first.filter(c("week") % 2 == k) for k in (0, 1)]
    for lam in LAMS:
        sse = sum(predict_sse(fit(a, on, [FIRST], y, lam), a, b, on, y) for a, b in (halves, halves[::-1]))
        rows.append({"h": 0, "lam": lam, "t": FIRST, "sse": sse})
    return pl.DataFrame(rows)


def choose(g: pl.DataFrame, s: int, horizons=HORIZONS) -> tuple[int, int]:
    """(h, lam) for the value of season s: least error over pairs with t+1 <= s. A tie goes to the
    shorter horizon."""
    past = g.filter((c("h").is_in(list(horizons))) & (c("t") + 1 <= s))
    if past.height == 0:
        lam = g.filter(c("h") == 0).sort("sse", "lam")["lam"][0]
        return 1, int(lam)
    tot = past.group_by("h", "lam").agg(sse=c("sse").sum().round(6)).sort("sse", "h", "lam")
    return int(tot["h"][0]), int(tot["lam"][0])


def values(plays: pl.DataFrame, on: pl.DataFrame, g: pl.DataFrame, y: str) -> pl.DataFrame:
    """(pid, season, side, reader, h, lam, raw, value): readers `one`, `three` and `chosen`;
    `value` is centred by season and group."""
    m = meta(on)
    cache: dict[tuple[int, int, int], pl.DataFrame] = {}
    out = []
    for s in SEASONS:
        for reader, hz in (("one", (1,)), ("three", (3,)), ("chosen", HORIZONS)):
            h, lam = choose(g, s, hz)
            if reader == "three":
                h = 3  # 2016 has no earlier pair: the window is what exists
            if (s, h, lam) not in cache:
                w = window(s, h)
                cache[(s, h, lam)] = fit(plays.filter(c("season").is_in(w)), on, w, y, lam)
            x = cache[(s, h, lam)].with_columns(season=pl.lit(s, plays.schema["season"]))
            x = x.join(m, on=["pid", "season", "side"]).with_columns(
                reader=pl.lit(reader), h=pl.lit(h), lam=pl.lit(lam), raw=c("value")
            )
            out.append(x)
    x = pl.concat(out, how="vertical_relaxed")
    x = x.with_columns(value=c("raw") - c("raw").mean().over("reader", "season", "side", "grp"))
    return x.select("pid", "season", "side", "grp", "team", "n", "reader", "h", "lam", "raw", "value")


def pick(vals: pl.DataFrame, y: str, reader: str = "chosen", groups=DEF_GROUPS) -> pl.DataFrame:
    """Defenders' values for one outcome and reader."""
    return vals.filter((c("y") == y) & (c("reader") == reader) & (c("side") == "d") & c("grp").is_in(list(groups)))


def r_of(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.corrcoef(x, y)[0, 1])
