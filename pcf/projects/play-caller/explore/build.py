"""play-caller exploration, step 1: call plays with a walk-forward chance for each call measure.

Every situation model is fit on earlier seasons only (W27). Saves one parquet of scored plays to
`<data>/interim/play_caller/plays.parquet` (and `plays_seed1.parquet` for the fitting noise).

    PCF_DATA_DIR=... uv run python projects/play-caller/explore/build.py
"""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from pcf.config import get_config
from pcf.data.gateway import Gateway, TableSource
from pcf.experts.coaching_choices import data as CD
from pcf.experts.coaching_choices import situation as S

c = pl.col
AT = datetime(2025, 3, 1, tzinfo=UTC)  # after 2024, before 2025 (the vault stays closed)
FIRST, LAST = 1999, 2024
SIT = CD.SITUATION
COLS = [*SIT, "game_id", "play_id", "season", "week", "season_type", "game_date", "posteam",
        "defteam", "home_team", "home_coach", "away_coach", "play_type", "pass", "rush",
        "qb_kneel", "qb_spike", "two_point_attempt", "shotgun", "no_huddle",
        "defenders_in_box", "number_of_pass_rushers"]  # fmt: skip
OUT = get_config().zone("interim") / "play_caller"


def load() -> pl.DataFrame:
    view = Gateway(TableSource(seasons=list(range(FIRST, LAST + 1)))).view(
        AT, "retrospective", CD.INPUTS
    )
    parts = []
    for s in range(FIRST, LAST + 1):
        p = view.table("play", seasons=[s]).filter(c("season_type") == "REG")
        parts.append(p.select([x for x in COLS if x in p.columns]))
    p = pl.concat(parts, how="diagonal_relaxed")
    home = c("posteam") == c("home_team")
    return (
        p.with_columns(c("down").fill_null(0))
        .with_columns(c(SIT).cast(pl.Float64))
        .filter(c("wp").is_not_null() & c("wp").is_not_nan())
        .filter(c("two_point_attempt").fill_null(0) == 0)
        .with_columns(
            team=c("posteam").replace(CD.FRANCHISE),
            dteam=c("defteam").replace(CD.FRANCHISE),
            hc_off=pl.when(home).then("home_coach").otherwise("away_coach"),
            hc_def=pl.when(home).then("away_coach").otherwise("home_coach"),
        )
        .with_columns(
            c("hc_off", "hc_def").map_elements(CD.person, return_dtype=pl.String),
        )
        .sort("season", "game_id", "play_id")
    )


def walk(df: pl.DataFrame, y: str, first: int, reg: bool = False, seed: int = 0) -> pl.DataFrame:
    """(game_id, play_id, p) for seasons with an earlier season to fit on (up to 4)."""
    d = df.filter((c("season") >= first) & c(y).is_not_null())
    have = sorted(d["season"].unique().to_list())
    out = []
    for s in have:
        train = [t for t in have if t < s][-S.MAX_PRIOR :]
        if not train:
            continue
        t, v = d.filter(c("season").is_in(train)), d.filter(c("season") == s)
        cls = HistGradientBoostingRegressor if reg else HistGradientBoostingClassifier
        kw = dict(S.TREES, random_state=seed)
        if seed:  # a different row order and subsample: the fitting noise
            t = t.sample(fraction=0.9, seed=seed, shuffle=True)
        m = cls(**kw).fit(t.select(SIT).to_numpy(), t[y].to_numpy())
        x = v.select(SIT).to_numpy()
        p = m.predict(x) if reg else np.clip(m.predict_proba(x)[:, 1], 1e-4, 1 - 1e-4)
        out.append(v.select("game_id", "play_id").with_columns(pl.Series("p", p)))
    return pl.concat(out)


def measure_frames(p: pl.DataFrame) -> dict[str, tuple[pl.DataFrame, str, int, bool]]:
    """measure -> (plays, outcome column, first season, is it a count)."""
    scrim = p.filter(
        c("down").is_between(1, 3)
        & c("play_type").is_in(["pass", "run"])
        & ((c("pass") == 1) | (c("rush") == 1))
        & (c("qb_kneel").fill_null(0) == 0)
        & (c("qb_spike").fill_null(0) == 0)
    )
    neutral = scrim.filter(
        c("wp").is_between(0.2, 0.8) & (c("half_seconds_remaining") > 120)
    )
    f4 = p.filter((c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"]))
    drop = neutral.filter((c("pass") == 1) & c("number_of_pass_rushers").is_not_null())
    box = neutral.filter(c("defenders_in_box").is_not_null() & (c("defenders_in_box") > 0))
    return {
        "proe": (neutral.with_columns(y=(c("pass") == 1).cast(pl.Float64)), "y", 1999, False),
        "shotgun": (neutral.with_columns(y=c("shotgun").cast(pl.Float64)), "y", 2006, False),
        "nohuddle": (neutral.with_columns(y=c("no_huddle").cast(pl.Float64)), "y", 2006, False),
        "goe": (
            f4.with_columns(y=c("play_type").is_in(["pass", "run"]).cast(pl.Float64)),
            "y",
            1999,
            False,
        ),
        "blitz": (
            drop.with_columns(y=(c("number_of_pass_rushers") >= 5).cast(pl.Float64)),
            "y",
            2016,
            False,
        ),
        "box": (box.with_columns(y=c("defenders_in_box").cast(pl.Float64)), "y", 2016, True),
    }


def build(seed: int = 0) -> pl.DataFrame:
    """Long frame: one row per play per measure, with `y`, `p` and who coached."""
    p = load()
    out = []
    for name, (df, y, first, reg) in measure_frames(p).items():
        scored = walk(df, y, first, reg, seed)
        d = df.join(scored, on=["game_id", "play_id"], how="inner")
        out.append(
            d.select(
                "game_id", "season", "week", "game_date", "team", "dteam", "hc_off", "hc_def",
                "y", "p",
            ).with_columns(measure=pl.lit(name))
        )  # fmt: skip
        print(name, d.height, sorted(d["season"].unique().to_list())[:2])
    return pl.concat(out)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    build().write_parquet(OUT / "plays.parquet")
    build(seed=1).write_parquet(OUT / "plays_seed1.parquet")
